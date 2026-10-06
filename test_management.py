import unittest
import os
import tempfile
import shutil
from pathlib import Path
from unittest.mock import patch

from installer_engine import InstallerEngine

class TestManagement(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.engine = InstallerEngine()
        
    def tearDown(self):
        shutil.rmtree(self.temp_dir)
        
    def test_scan_folder_for_icons(self):
        # Create a mock directory tree
        dir1 = os.path.join(self.temp_dir, "assets")
        dir2 = os.path.join(self.temp_dir, "icons", "hicolor")
        os.makedirs(dir1)
        os.makedirs(dir2)
        
        # Place some dummy files
        icon1 = os.path.join(self.temp_dir, "logo.png")
        icon2 = os.path.join(dir1, "app_icon.svg")
        icon3 = os.path.join(dir2, "some_image.png")
        other_file = os.path.join(self.temp_dir, "notes.txt")
        
        for path in [icon1, icon2, icon3, other_file]:
            with open(path, "w") as f:
                f.write("dummy")
                
        found_icons = self.engine.scan_folder_for_icons(self.temp_dir)
        
        # Verify only png/svg are found
        self.assertEqual(len(found_icons), 3)
        self.assertIn(icon1, found_icons)
        self.assertIn(icon2, found_icons)
        self.assertIn(icon3, found_icons)
        self.assertNotIn(other_file, found_icons)
        
        # Verify sorting priority (logo/icon should be prioritized)
        # icon1 (logo.png) has priority score +5
        # icon2 (app_icon.svg) has priority score +12 (+10 for icon, +2 for svg)
        # So icon2 should be first
        self.assertEqual(os.path.basename(found_icons[0]), "app_icon.svg")
        
    def test_update_app_icon(self):
        # Create a mock desktop file
        desktop_file = os.path.join(self.temp_dir, "test-app.desktop")
        desktop_content = """[Desktop Entry]
Name=Test App
Exec=/usr/bin/test-app
Icon=old-icon
Type=Application
Comment=Instalado via Instarller
"""
        with open(desktop_file, "w") as f:
            f.write(desktop_content)
            
        success, err = self.engine.update_app_icon(desktop_file, "/path/to/new-icon.png")
        self.assertTrue(success)
        self.assertIsNone(err)
        
        # Read back and verify
        with open(desktop_file, "r") as f:
            lines = f.readlines()
            
        icon_line = [line.strip() for line in lines if line.startswith("Icon=")]
        self.assertEqual(len(icon_line), 1)
        self.assertEqual(icon_line[0], "Icon=/path/to/new-icon.png")
        
    def test_resolve_install_dir_absolute(self):
        # Create a dummy folder with binary inside
        app_dir = os.path.join(self.temp_dir, "my-app")
        os.makedirs(app_dir)
        exec_path = os.path.join(app_dir, "my-binary")
        with open(exec_path, "w") as f:
            f.write("")
            
        # Resolve dir of this absolute path
        resolved = self.engine.resolve_install_dir(exec_path)
        self.assertEqual(resolved, app_dir)

    @patch('os.readlink')
    @patch('pathlib.Path.is_symlink')
    @patch('pathlib.Path.exists')
    def test_resolve_install_dir_symlink(self, mock_exists, mock_is_symlink, mock_readlink):
        mock_exists.return_value = True
        mock_is_symlink.return_value = True
        # Link points to /opt/my-app/binary
        mock_readlink.return_value = "/opt/my-app/binary"
        
        resolved = self.engine.resolve_install_dir("/usr/local/bin/my-app")
        self.assertEqual(resolved, "/opt/my-app")

    def test_uninstall_app(self):
        # Create a mock installation directory inside our temp_dir
        app_dir = os.path.join(self.temp_dir, "test-app-install")
        os.makedirs(app_dir)
        
        # Create a dummy file inside it
        dummy_file = os.path.join(app_dir, "some_file.txt")
        with open(dummy_file, "w") as f:
            f.write("dummy content")
            
        # Create a dummy executable wrapper symlink
        bin_dir = os.path.join(self.temp_dir, "bin")
        os.makedirs(bin_dir)
        symlink_path = os.path.join(bin_dir, "test-app")
        
        # Point symlink to the fake executable inside app_dir
        fake_exec = os.path.join(app_dir, "bin-exec")
        with open(fake_exec, "w") as f:
            f.write("")
        os.chmod(fake_exec, 0o755)
        os.symlink(fake_exec, symlink_path)
        
        # Create desktop file referencing the symlink
        desktop_file = os.path.join(self.temp_dir, "test-app.desktop")
        desktop_content = f"""[Desktop Entry]
Name=Test App
Exec={symlink_path}
Icon=test-icon
Type=Application
Comment=Instalado via Instarller
"""
        with open(desktop_file, "w") as f:
            f.write(desktop_content)
            
        # Run uninstall
        success, err = self.engine.uninstall_app(desktop_file)
        self.assertTrue(success)
        self.assertIsNone(err)
        
        # Check files are gone
        self.assertFalse(os.path.exists(app_dir))
        self.assertFalse(os.path.exists(symlink_path))
        self.assertFalse(os.path.exists(desktop_file))

    def test_install_via_script(self):
        # Create a dummy tarball with an install script
        tar_dir = os.path.join(self.temp_dir, "tarball_src")
        os.makedirs(tar_dir)
        
        # Create install script that writes a success file
        script_path = os.path.join(tar_dir, "install.sh")
        success_file_path = os.path.join(self.temp_dir, "install_success.txt")
        with open(script_path, "w") as f:
            f.write(f"#!/bin/bash\necho 'success' > {success_file_path}\n")
        os.chmod(script_path, 0o755)
        
        # Create a mock main executable inside the tarball
        exec_path = os.path.join(tar_dir, "my_exec")
        with open(exec_path, "w") as f:
            f.write("binary contents")
            
        # Compress it to tarball
        import tarfile
        tar_file_path = os.path.join(self.temp_dir, "test-app.tar.gz")
        with tarfile.open(tar_file_path, "w:gz") as tar:
            tar.add(script_path, arcname="install.sh")
            tar.add(exec_path, arcname="my_exec")
            
        # Clean source folders to avoid confusion
        shutil.rmtree(tar_dir)
        
        # Patched paths inside temp directory
        app_id = "test-script-app"
        mock_install_dir = Path(self.temp_dir) / ".local" / "share" / app_id
        mock_bin_dir = Path(self.temp_dir) / ".local" / "bin"
        mock_desktop_dir = Path(self.temp_dir) / ".local" / "share" / "applications"
        
        # Patch pathlib.Path.home to return Path(self.temp_dir)
        with patch('pathlib.Path.home') as mock_home:
            mock_home.return_value = Path(self.temp_dir)
            
            # Run installation
            success, err = self.engine.install_via_script(
                tar_path=tar_file_path,
                app_name="Test Script App",
                app_id=app_id,
                script_command="./install.sh",
                main_executable="my_exec",
                icon_path_in_tar=None,
                install_type='user'
            )
            
            self.assertTrue(success)
            self.assertIsNone(err)
            
            # Check script was run
            self.assertTrue(os.path.exists(success_file_path))
            with open(success_file_path, "r") as f:
                self.assertEqual(f.read().strip(), "success")
                
            # Check application was extracted and installed
            self.assertTrue(mock_install_dir.exists())
            self.assertTrue((mock_install_dir / "my_exec").exists())
            
            # Check symlink was created
            symlink_p = mock_bin_dir / app_id
            self.assertTrue(symlink_p.exists() or symlink_p.is_symlink())
            
            # Check desktop entry was created
            desktop_p = mock_desktop_dir / f"{app_id}.desktop"
            self.assertTrue(desktop_p.exists())

if __name__ == '__main__':
    unittest.main()
