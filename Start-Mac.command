#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
for py in python3.14 python3.13 python3.12 python3.11 python3; do
  if command -v "$py" >/dev/null && "$py" -c 'import sys; sys.exit(not (3,11) <= sys.version_info[:2] <= (3,14))'; then
    exec "$py" -X utf8 deploy/start_trial.py
  fi
done
echo '请安装 Python 3.11–3.14，再重新打开此文件。 https://www.python.org/downloads/'
exit 1
