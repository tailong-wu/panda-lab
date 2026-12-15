#!/bin/zsh
set -e
cd "${0:A:h}"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
if ! command -v uv >/dev/null; then
  echo '请安装 uv，或按 README.md 的 Python 方式启动。'
  exit 1
fi
port=8765
while curl --silent --max-time 1 --fail "http://127.0.0.1:$port/api/state" | grep -q '"joints"'; do
  open "http://127.0.0.1:$port/"
  exit 0
done
envdir="${XDG_CACHE_HOME:-$HOME/Library/Caches}/panda-lab/venv"
if [[ ! -x "$envdir/bin/python" ]]; then uv venv --python 3.12 "$envdir"; fi
uv pip install --python "$envdir/bin/python" -r requirements.txt
"$envdir/bin/python" server.py --port "$port" &
pid=$!
trap 'kill $pid 2>/dev/null || true' EXIT
until curl -fs "http://127.0.0.1:$port/api/state" >/dev/null; do kill -0 $pid; sleep .25; done
open "http://127.0.0.1:$port/"
echo '关闭此窗口可停止仿真。'
wait "$pid"
