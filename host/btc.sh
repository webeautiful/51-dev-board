#!/bin/bash
# btc_price.py 启动器
#
# 作用：自动找到「装了 pyserial 的 Python」来执行抓价脚本，
#       这样不管你终端里的 python3 指向谁，命令都能跑通。
#
# 背景：本项目环境下 pyserial 装在 WorkBuddy 自带的 Python 里
#       （~/.workbuddy/binaries/python/versions/*/bin/python3），
#       而系统 python3 通常没装，直接 `python3 host/btc_price.py` 会报
#       No module named serial。版本目录用通配符匹配，Python 升级后依然有效。

set -e
HERE="$(cd "$(dirname "$0")" && pwd)"

# 候选解释器：WorkBuddy 的（通配符）优先，其次当前终端的 python3
for py in "$HOME"/.workbuddy/binaries/python/versions/*/bin/python3 python3; do
    if command -v "$py" >/dev/null 2>&1 \
       && "$py" -c 'import serial' >/dev/null 2>&1; then
        exec "$py" "$HERE/btc_price.py" "$@"
    fi
done

echo "错误：找不到装了 pyserial 的 Python。请先安装：" >&2
echo "    python3 -m pip install --user pyserial" >&2
exit 1
