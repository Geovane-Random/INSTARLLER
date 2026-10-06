import os
import subprocess

def get_distro_info():
    """
    Detects the Linux distribution and returns a dictionary with:
    - 'id': the distribution ID (e.g., 'ubuntu', 'fedora')
    - 'name': the user-friendly name (e.g., 'Ubuntu', 'Fedora Linux')
    - 'family': the family of the distro ('debian', 'fedora', 'arch', 'unknown')
    - 'package_manager': the primary package manager command ('apt-get', 'dnf', 'pacman', None)
    """
    info = {
        'id': 'unknown',
        'name': 'Linux Generic',
        'family': 'unknown',
        'package_manager': None
    }
    
    # Read /etc/os-release
    if os.path.exists('/etc/os-release'):
        os_release = {}
        try:
            with open('/etc/os-release', 'r') as f:
                for line in f:
                    if '=' in line:
                        key, val = line.strip().split('=', 1)
                        # Strip quotes
                        val = val.strip('"\'')
                        os_release[key] = val
        except Exception:
            pass
            
        info['id'] = os_release.get('ID', 'unknown').lower()
        info['name'] = os_release.get('NAME', 'Linux Generic')
        
        # Determine family and package manager
        id_like = os_release.get('ID_LIKE', '').lower().split()
        all_ids = [info['id']] + id_like
        
        if any(x in all_ids for x in ['ubuntu', 'debian', 'mint', 'pop', 'elementary']):
            info['family'] = 'debian'
            info['package_manager'] = 'apt-get'
        elif any(x in all_ids for x in ['fedora', 'rhel', 'centos', 'rocky', 'almalinux']):
            info['family'] = 'fedora'
            info['package_manager'] = 'dnf'
        elif any(x in all_ids for x in ['arch', 'manjaro', 'endeavouros']):
            info['family'] = 'arch'
            info['package_manager'] = 'pacman'
            
    return info

def get_de_info():
    """
    Detects the current Desktop Environment and returns a dictionary with:
    - 'name': the DE name (e.g., 'GNOME', 'KDE', 'XFCE')
    - 'menu_refresh_cmd': command to run to refresh application menus (if any)
    """
    de = os.environ.get('XDG_CURRENT_DESKTOP', '').upper()
    if not de:
        de = os.environ.get('DESKTOP_SESSION', '').upper()
    if not de:
        de = os.environ.get('GDMSESSION', '').upper()
        
    # Standardize names
    if 'GNOME' in de:
        de_name = 'GNOME'
    elif 'KDE' in de or 'PLASMA' in de:
        de_name = 'KDE'
    elif 'XFCE' in de:
        de_name = 'XFCE'
    elif 'MATE' in de:
        de_name = 'MATE'
    elif 'CINNAMON' in de:
        de_name = 'Cinnamon'
    elif 'LXQT' in de:
        de_name = 'LXQt'
    elif 'LXDE' in de:
        de_name = 'LXDE'
    else:
        de_name = de if de else 'Unknown'
        
    # Menu refresh command mapping
    # Note: update-desktop-database is standard for XDG.
    # KDE has kbuildsycoca5/6 which is very effective.
    refresh_cmd = []
    
    if de_name == 'KDE':
        # Check if kbuildsycoca6 or kbuildsycoca5 is available
        if shutil_which('kbuildsycoca6'):
            refresh_cmd = ['kbuildsycoca6']
        elif shutil_which('kbuildsycoca5'):
            refresh_cmd = ['kbuildsycoca5']
            
    if not refresh_cmd:
        # Fallback to standard desktop database update if tool is available
        if shutil_which('update-desktop-database'):
            # Run for both user and system dirs (we can specify the user dir explicitly or let it refresh defaults)
            user_apps_dir = os.path.expanduser('~/.local/share/applications')
            refresh_cmd = ['update-desktop-database', user_apps_dir]
            
    return {
        'name': de_name,
        'menu_refresh_cmd': refresh_cmd
    }

def shutil_which(cmd):
    """Simple wrapper for shutil.which or checking path"""
    import shutil
    return shutil.which(cmd) is not None

def get_install_command(packages, pm_type):
    """
    Returns the command list to install package list based on package manager type.
    Must be run with pkexec/sudo for root.
    """
    if not packages:
        return []
    if pm_type == 'apt-get':
        return ['apt-get', 'install', '-y'] + packages
    elif pm_type == 'dnf':
        return ['dnf', 'install', '-y'] + packages
    elif pm_type == 'pacman':
        return ['pacman', '-S', '--noconfirm'] + packages
    return []

if __name__ == '__main__':
    distro = get_distro_info()
    de = get_de_info()
    print("Detected Distro Info:", distro)
    print("Detected DE Info:", de)
