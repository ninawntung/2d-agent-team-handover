#!/bin/bash
# Finder launches with a limited PATH; include official Node and Homebrew locations.
export PATH="/usr/local/bin:/opt/homebrew/bin:$PATH"
cd -- "$(dirname -- "$0")" || exit 1
if ! command -v node >/dev/null 2>&1 || ! node -e 'process.exit(Number(process.versions.node.split(".")[0]) >= 22 ? 0 : 1)'; then
  /usr/bin/osascript -e 'display alert "Node.js required / 需要 Node.js" message "Install Node.js 22 or later (LTS) from nodejs.org, then open this launcher again. 請先安裝 Node.js 22 或以上 LTS 版本，再重新開啟。"'
  /usr/bin/open 'https://nodejs.org/en/download'
  exit 1
fi
mkdir -p .local
if ! node logo-cli.cjs open >.local/launcher.log 2>&1; then
  /usr/bin/osascript -e 'display alert "Logo Tool could not start / 無法啟動" message "Check Logo Agent/.local/launcher.log, or ask Logo Agent for help. 請查看記錄或向標誌排版代理求助。"'
  exit 1
fi
