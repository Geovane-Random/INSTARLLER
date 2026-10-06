import unittest
import os
from unittest.mock import patch, mock_open

from detector import get_distro_info, get_de_info, get_install_command

class TestDetector(unittest.TestCase):
    
    def test_distro_info_keys(self):
        info = get_distro_info()
        self.assertIn('id', info)
        self.assertIn('name', info)
        self.assertIn('family', info)
        self.assertIn('package_manager', info)
        
    @patch('os.path.exists')
    @patch('builtins.open', new_callable=mock_open, read_data='ID=ubuntu\nNAME="Ubuntu"\nID_LIKE="debian"')
    def test_distro_info_debian_mock(self, mock_file, mock_exists):
        mock_exists.return_ok = True
        # For simplicity, we patch os.path.exists to return True specifically for os-release
        def side_effect(path):
            return path == '/etc/os-release'
        mock_exists.side_effect = side_effect
        
        info = get_distro_info()
        self.assertEqual(info['id'], 'ubuntu')
        self.assertEqual(info['name'], 'Ubuntu')
        self.assertEqual(info['family'], 'debian')
        self.assertEqual(info['package_manager'], 'apt-get')

    @patch('os.path.exists')
    @patch('builtins.open', new_callable=mock_open, read_data='ID=fedora\nNAME="Fedora Linux"\nID_LIKE="rhel"')
    def test_distro_info_fedora_mock(self, mock_file, mock_exists):
        def side_effect(path):
            return path == '/etc/os-release'
        mock_exists.side_effect = side_effect
        
        info = get_distro_info()
        self.assertEqual(info['id'], 'fedora')
        self.assertEqual(info['name'], 'Fedora Linux')
        self.assertEqual(info['family'], 'fedora')
        self.assertEqual(info['package_manager'], 'dnf')

    @patch.dict(os.environ, {'XDG_CURRENT_DESKTOP': 'GNOME'})
    def test_de_info_gnome(self):
        info = get_de_info()
        self.assertEqual(info['name'], 'GNOME')
        
    @patch.dict(os.environ, {'XDG_CURRENT_DESKTOP': 'KDE'})
    @patch('detector.shutil_which')
    def test_de_info_kde(self, mock_which):
        # Mock that kbuildsycoca6 is available
        mock_which.side_effect = lambda x: x == 'kbuildsycoca6'
        info = get_de_info()
        self.assertEqual(info['name'], 'KDE')
        self.assertEqual(info['menu_refresh_cmd'], ['kbuildsycoca6'])

    def test_get_install_command_apt(self):
        cmd = get_install_command(['git', 'curl'], 'apt-get')
        self.assertEqual(cmd, ['apt-get', 'install', '-y', 'git', 'curl'])
        
    def test_get_install_command_dnf(self):
        cmd = get_install_command(['git', 'curl'], 'dnf')
        self.assertEqual(cmd, ['dnf', 'install', '-y', 'git', 'curl'])
        
    def test_get_install_command_pacman(self):
        cmd = get_install_command(['git', 'curl'], 'pacman')
        self.assertEqual(cmd, ['pacman', '-S', '--noconfirm', 'git', 'curl'])

if __name__ == '__main__':
    unittest.main()
