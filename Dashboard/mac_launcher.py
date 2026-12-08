"""Finder entry point: project-local Python environment, no system pip changes."""
from pathlib import Path
import importlib.util
import os
import subprocess
import sys
import venv

TEAM = Path(__file__).resolve().parent.parent


def main():
    if sys.platform != 'darwin':
        print('This launcher is for macOS. Windows: Open Dashboard.cmd')
        return 1
    if TEAM.name.casefold() == 'handover package':
        print('請先把工作副本改名為 2D Agent Team。 / Rename the working copy to 2D Agent Team first.')
        return 1
    environment = TEAM / '.venv-mac'
    python = environment / 'bin' / 'python'
    if Path(sys.prefix).resolve() != environment.resolve():
        if not python.exists():
            print('正在建立本機 Python 環境 / Creating local Python environment…', flush=True)
            venv.EnvBuilder(with_pip=True).create(environment)
        return subprocess.call([str(python), str(Path(__file__).resolve()), *sys.argv[1:]], cwd=TEAM)
    if any(importlib.util.find_spec(name) is None for name in ('flask', 'psutil')):
        print('正在下載控制台套件 / Downloading dashboard dependencies…', flush=True)
        subprocess.run([sys.executable, '-m', 'pip', 'install', '-r', str(TEAM / 'Dashboard' / 'requirements.txt')], check=True)
    target = 'setup_check.py' if '--setup' in sys.argv else 'app.py'
    os.execv(sys.executable, [sys.executable, str(TEAM / 'Dashboard' / target)])


if __name__ == '__main__':
    raise SystemExit(main())
