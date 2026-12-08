#!/bin/bash
# Finder launches this file in Terminal; preserve paths containing spaces/Unicode.
cd -- "$(dirname -- "$0")" || exit 1
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
python_bin=""
for candidate in python3 /opt/homebrew/bin/python3 /usr/local/bin/python3; do
  if "$candidate" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
    python_bin="$candidate"
    break
  fi
done
if [ -z "$python_bin" ]; then
  echo '需要 Python 3.11 或以上。請安裝 python.org 的 macOS universal2 版本，再重新開啟。'
  echo 'Install Python 3.11+ from https://www.python.org/downloads/macos/ then reopen this launcher.'
  read -r -p '按 Enter 關閉 / Press Enter to close: ' unused
  exit 1
fi
"$python_bin" Dashboard/mac_launcher.py "$@"
result=$?
if [ "$result" -ne 0 ]; then
  read -r -p '按 Enter 關閉 / Press Enter to close: ' unused
fi
exit "$result"
