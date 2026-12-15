#!/bin/zsh
set -e
cd "${0:A:h}"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
if ! command -v uv >/dev/null; then
  echo '请安装 uv，或按 README.md 的 Python 方式启动。'
  exit 1
fi
exec uv run --python 3.12 --with-requirements requirements.txt server.py --blind --port 8766 --open
