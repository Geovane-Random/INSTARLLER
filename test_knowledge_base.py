import unittest
import os
import io
import json
import struct
import tarfile
import tempfile
import shutil
from pathlib import Path

from knowledge_base import KnowledgeBase, ElectronProfile, AsarArchive
from installer_engine import InstallerEngine


class TestKnowledgeBase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.engine = InstallerEngine()

    def tearDown(self):
        shutil.rmtree(self.temp_dir)

    def _create_dummy_asar(self, product_json_data=None, include_icon=True):
        """Creates binary bytes of a valid Electron app.asar archive."""
        files_dict = {}
        payload = bytearray()

        if product_json_data:
            content = json.dumps(product_json_data).encode('utf-8')
            files_dict['product.json'] = {'size': len(content), 'offset': str(len(payload))}
            payload.extend(content)

        if include_icon:
            # 8-byte dummy PNG
            icon_data = b'\x89PNG\r\n\x1a\n'
            files_dict['icon.png'] = {'size': len(icon_data), 'offset': str(len(payload))}
            payload.extend(icon_data)

        header = {'files': files_dict}
        header_bytes = json.dumps(header).encode('utf-8')
        json_len = len(header_bytes)
        # Pickle format header
        asar_header = struct.pack('<IIII', 4, json_len + 8, json_len + 4, json_len) + header_bytes
        return bytes(asar_header + payload)

    def test_electron_antigravity_ide_detection(self):
        """
        Tests full recognition of an archive with the exact Antigravity IDE structure:
        - Helper executables (chrome-sandbox, chrome_crashpad_handler) are filtered out.
        - Primary executable is identified as antigravity-ide.
        - CLI tool bin/antigravity is detected.
        - Metadata (name, wm_class, category) and icon are extracted from app.asar.
        """
        asar_bytes = self._create_dummy_asar(
            product_json_data={
                'nameLong': 'Antigravity IDE',
                'nameShort': 'antigravity',
                'applicationName': 'antigravity-ide',
                'linuxIconName': 'antigravity-ide'
            },
            include_icon=True
        )

        tar_path = os.path.join(self.temp_dir, "antigravity-ide.tar.gz")
        with tarfile.open(tar_path, "w:gz") as tar:
            files = [
                ('Antigravity IDE/antigravity-ide', b'ELF_BIN', 0o755),
                ('Antigravity IDE/chrome-sandbox', b'ELF_SANDBOX', 0o755),
                ('Antigravity IDE/chrome_crashpad_handler', b'ELF_CRASH', 0o755),
                ('Antigravity IDE/bin/antigravity', b'#!/bin/sh\nexec antigravity-ide "$@"\n', 0o755),
                ('Antigravity IDE/libffmpeg.so', b'LIB', 0o644),
                ('Antigravity IDE/resources.pak', b'PAK', 0o644),
                ('Antigravity IDE/icudtl.dat', b'DAT', 0o644),
                ('Antigravity IDE/v8_context_snapshot.bin', b'V8', 0o644),
                ('Antigravity IDE/resources/app.asar', asar_bytes, 0o644),
                ('Antigravity IDE/resources/nested_dependency/Makefile', b'all:\n\techo ok', 0o644),
            ]
            for name, content, mode in files:
                ti = tarfile.TarInfo(name=name)
                ti.size = len(content)
                ti.mode = mode
                tar.addfile(ti, io.BytesIO(content))

        # Analyze tarball with engine
        analysis = self.engine.analyze_tarball(tar_path)
        self.assertTrue(analysis['is_valid'])
        self.assertEqual(analysis['type'], 'binary')  # Must be binary, NOT source!
        self.assertEqual(analysis.get('ecosystem'), 'electron')
        self.assertEqual(analysis.get('suggested_name'), 'Antigravity IDE')
        self.assertEqual(analysis.get('suggested_category'), 'Development')
        self.assertEqual(analysis.get('wm_class'), 'antigravity-ide')

        # Primary executable must be antigravity-ide, not sandbox or crashpad!
        self.assertIn('Antigravity IDE/antigravity-ide', analysis['executables'])
        self.assertEqual(analysis['executables'][0], 'Antigravity IDE/antigravity-ide')
        self.assertNotIn('Antigravity IDE/chrome-sandbox', analysis['executables'])
        self.assertNotIn('Antigravity IDE/chrome_crashpad_handler', analysis['executables'])

        # CLI scripts must contain bin/antigravity
        self.assertIn('Antigravity IDE/bin/antigravity', analysis.get('cli_scripts', []))

        # Icon must be extracted from app.asar even though there were no PNGs in tar root
        self.assertTrue(len(analysis['icons']) > 0)
        self.assertTrue(os.path.exists(analysis['icons'][0]))

    def test_electron_post_install(self):
        """Tests that post_install configures chrome-sandbox and links CLI commands."""
        install_dir = Path(self.temp_dir) / "app"
        bin_dir = Path(self.temp_dir) / "bin"
        install_dir.mkdir()
        bin_dir.mkdir()

        # Create dummy chrome-sandbox and bin/antigravity
        sandbox = install_dir / "chrome-sandbox"
        sandbox.write_bytes(b'ELF_SANDBOX')
        sandbox.chmod(0o644)

        bin_sub = install_dir / "bin"
        bin_sub.mkdir()
        cli_tool = bin_sub / "antigravity"
        cli_tool.write_text("#!/bin/sh\necho ok")

        profile = ElectronProfile()
        profile.post_install(install_dir, bin_dir, install_type='user', main_executable="antigravity-ide")

        # In user mode, sandbox must be executable
        self.assertTrue(os.access(str(sandbox), os.X_OK))

        # CLI script must be linked into bin_dir
        expected_cli_link = bin_dir / "antigravity"
        self.assertTrue(expected_cli_link.exists() or expected_cli_link.is_symlink())

    def test_jetbrains_profile_detection(self):
        """Tests recognition of JetBrains IDEs."""
        files = [
            'idea-IU-2024.1/bin/idea.sh',
            'idea-IU-2024.1/bin/idea.svg',
            'idea-IU-2024.1/lib/app.jar',
            'idea-IU-2024.1/jbr/bin/java',
            'idea-IU-2024.1/product-info.json'
        ]
        profile = KnowledgeBase.identify(files)
        self.assertIsNotNone(profile)
        self.assertEqual(profile.id, 'jetbrains')

    def test_game_engine_detection(self):
        """Tests recognition of Linux games (Godot / Unity)."""
        files = [
            'game_linux/game.x86_64',
            'game_linux/game.pck'
        ]
        profile = KnowledgeBase.identify(files)
        self.assertIsNotNone(profile)
        self.assertEqual(profile.id, 'game')

    def test_pyinstaller_detection(self):
        """Tests recognition of PyInstaller applications."""
        files = [
            'myapp/myapp',
            'myapp/_internal/base_library.zip',
            'myapp/_internal/libpython3.11.so'
        ]
        profile = KnowledgeBase.identify(files)
        self.assertIsNotNone(profile)
        self.assertEqual(profile.id, 'pyinstaller')


if __name__ == '__main__':
    unittest.main()

