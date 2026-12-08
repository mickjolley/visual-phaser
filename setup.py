"""Build script for Visual Phaser executables with PyInstaller."""

import subprocess
import sys
from pathlib import Path
from tools.stage_release_config import stage_config

def build_executables():
    """Build both Visual_Phaser and VP_Config_GUI executables."""

    # Paths
    repo_root = Path(__file__).resolve().parent
    dist_dir = str(repo_root / 'dist')
    build_dir = str(repo_root / 'build')

    # Build arguments for both executables
    builds = [
        {
            'script': 'Visual_Phaser.V1.3.2.py',
            'name': 'Visual_Phaser',
            'console': True,
        },
        {
            'script': 'VP_Config_GUI.py',
            'name': 'VP_Config_GUI',
            'console': False,
        }
    ]

    for build in builds:
        print(f"\n{'='*60}")
        print(f"Building {build['name']}...")
        print(f"{'='*60}\n")

        cmd = [
            sys.executable,
            '-m',
            'PyInstaller',
            '--onedir',
            '--distpath', dist_dir,
            '--workpath', build_dir,
            '--name', build['name'],
        ]

        # Add console option
        if build['console']:
            cmd.append('--console')
        else:
            cmd.append('--windowed')

        # Add hidden imports
        hidden_imports = [
            'VP_Config_Resources',
            'pandas',
            'numpy',
            'openpyxl',
            'PIL',
            'wx',
        ]
        for imp in hidden_imports:
            cmd.extend(['--hidden-import', imp])

        # Add the script
        cmd.append(build['script'])

        # Run pyinstaller
        result = subprocess.run(cmd, cwd=repo_root)

        if result.returncode != 0:
            print(f"\nError building {build['name']}")
            return False
        else:
            stage_config([Path(dist_dir) / build['name']])
            print(f"\nSuccessfully built {build['name']}")

    print(f"\n{'='*60}")
    print("Build complete!")
    print(f"Executables are in: {dist_dir}")
    print(f"{'='*60}")

    return True

if __name__ == '__main__':
    success = build_executables()
    sys.exit(0 if success else 1)
