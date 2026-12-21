#!/usr/bin/env python3
"""
抓比特币价格 → 通过 USB 串口发给 51 开发板的数码管显示

用法（用 btc.sh 启动器，自动找装了 pyserial 的 Python）：
    # 抓实时价格并持续刷新（每 5 秒一次）
    bash host/btc.sh

    # 只抓一次
    bash host/btc.sh --once

    # 指定串口 / 刷新间隔 / 币种法币
    bash host/btc.sh --port /dev/cu.usbserial-21120 --interval 3 --currency cny

    # 手动指定价格（网络不通时用，发一次）
    bash host/btc.sh --price 68421.35

    # 发固定测试串（验证数码管硬件，不抓价格）
    bash host/btc.sh --test 12345678

注意：不要直接 `python3 host/btc_price.py`。本项目 pyserial 装在 WorkBuddy 自带的 Python 里，
      系统 python3 没有，直接跑会报 No module named serial。用 btc.sh 启动器即可，它会自动
      定位带 pyserial 的解释器（版本目录用通配符，Python 升级后仍有效）。

依赖：pyserial（装到实际使用的那个 Python；本项目已装在 WorkBuddy Python 3.13.12）
数据源：多个公开 API 依次尝试，任一成功即用。火币/MEXC 境内通常可达，排在前面。
        网络不通时用 `bash host/btc.sh --diagnose` 逐个测试源，或 --price 手动指定。
"""

import argparse
import json
import sys
import time
import urllib.request

DEFAULT_PORT = "/dev/cu.usbserial-21120"

# 数据源：(名称, URL, 从响应 JSON 里取价格的函数, 支持的法币)
# 顺序按境内可达性排：火币/MEXC 通常能直连，放前面；CoinGecko 唯一支持 CNY。
def _px_coingecko(d, cur):
    return float(d["bitcoin"][cur])


def _px_huobi(d, cur):
    return float(d["tick"]["close"])


def _px_price(d, cur):
    return float(d["price"])


def _px_coinbase(d, cur):
    return float(d["data"]["amount"])


def _px_okx(d, cur):
    return float(d["data"][0]["last"])


SOURCES = [
    ("huobi",     "https://api.huobi.pro/market/detail/merged?symbol=btcusdt",            _px_huobi,     ("usd",)),
    ("mexc",      "https://api.mexc.com/api/v3/ticker/price?symbol=BTCUSDT",              _px_price,     ("usd",)),
    ("binance",   "https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT",           _px_price,     ("usd",)),
    ("coinbase",  "https://api.coinbase.com/v2/prices/BTC-USD/spot",                      _px_coinbase,  ("usd",)),
    ("okx",       "https://www.okx.com/api/v5/market/ticker?instId=BTC-USDT",             _px_okx,       ("usd",)),
    ("coingecko", "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd,cny", _px_coingecko, ("usd", "cny")),
]


def _try_source(entry, currency, timeout):
    """尝试单个源，返回 (价格float 或 None, 状态说明字符串)"""
    name, url, parse, supported = entry
    cur = currency.lower()
    if cur not in supported:
        return None, f"{name}: 不支持 {currency}（跳过）"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8"))
        return float(parse(data, cur)), f"{name}: OK"
    except Exception as e:
        return None, f"{name}: {type(e).__name__}: {str(e)[:70]}"


def fetch_price(currency="usd", timeout=8, verbose=False):
    """依次尝试各数据源，返回 (价格, 来源名, 诊断记录列表)；全失败价格返回 None"""
    log = []
    for entry in SOURCES:
        price, status = _try_source(entry, currency, timeout)
        log.append(status)
        if verbose:
            print(f"  {status}", file=sys.stderr)
        if price is not None:
            return price, entry[0], log
    return None, None, log


def diagnose():
    """逐个测试所有源的网络连通性，打印结果，不发串口"""
    print("逐个测试行情源网络连通性（USD）：")
    ok = 0
    for entry in SOURCES:
        price, status = _try_source(entry, "usd", timeout=8)
        if price is not None:
            ok += 1
            print(f"  [OK]   {status}  → ${price:,.2f}")
        else:
            print(f"  [FAIL] {status}")
    print(f"\n{ok}/{len(SOURCES)} 个源可用。")
    if ok == 0:
        print("全部不通：检查网络/代理，或用 --price 手动指定。")
    return ok


def format_for_display(price):
    """价格 → 数码管可显示的 ASCII 串（最多 8 位，含小数点）
    BTC 价格通常是 5 位数，例如 68421.35 正好 8 字符，完美匹配 8 位数码管
    """
    s = f"{price:.2f}"
    if len(s) > 8:
        s = f"{price:.1f}"
    if len(s) > 8:
        s = f"{price:.0f}"
    return s[:8]


def send(port, text):
    import serial  # 延迟导入：--test 之外的模式才需要
    with serial.Serial(port, 9600, timeout=1) as ser:
        # 板子的自动下载电路会在串口 DTR 变化时复位芯片；
        # 打开后等芯片重新跑起来再发，否则第一帧会丢失
        ser.dtr = False
        ser.rts = False
        time.sleep(0.4)
        ser.reset_input_buffer()
        ser.write((text + "\n").encode("ascii"))


def main():
    ap = argparse.ArgumentParser(description="抓 BTC 价格发串口给 51 数码管")
    ap.add_argument("--port", default=DEFAULT_PORT, help=f"串口节点（默认 {DEFAULT_PORT}）")
    ap.add_argument("--interval", type=float, default=5.0, help="刷新间隔秒数（默认 5）")
    ap.add_argument("--currency", default="usd", choices=["usd", "cny"], help="法币（默认 usd）")
    ap.add_argument("--once", action="store_true", help="只发一次就退出")
    ap.add_argument("--price", type=float, help="手动指定价格，跳过网络")
    ap.add_argument("--test", metavar="TEXT", help="发送固定字符串测试硬件，如 12345678")
    ap.add_argument("--diagnose", action="store_true", help="逐个测试行情源网络连通性（不发串口）")
    ap.add_argument("--verbose", action="store_true", help="打印每个源的尝试结果")
    args = ap.parse_args()

    # 网络诊断模式
    if args.diagnose:
        diagnose()
        return 0

    # 硬件测试模式
    if args.test:
        try:
            send(args.port, args.test)
            print(f"已发送测试串: {args.test}")
            return 0
        except Exception as e:
            print(f"串口发送失败: {e}", file=sys.stderr)
            return 1

    # 手动价格模式
    if args.price is not None:
        text = format_for_display(args.price)
        try:
            send(args.port, text)
            print(f"已发送手动价格: {text}")
            return 0
        except Exception as e:
            print(f"串口发送失败: {e}", file=sys.stderr)
            return 1

    # 实时抓取模式
    symbol = "¥" if args.currency == "cny" else "$"
    try:
        while True:
            price, src, log = fetch_price(args.currency, verbose=args.verbose)
            if price is None:
                print("所有数据源均不可用，各源结果：", file=sys.stderr)
                for line in log:
                    print(f"  - {line}", file=sys.stderr)
                print("网络诊断: bash host/btc.sh --diagnose ；或用 --price 手动指定", file=sys.stderr)
                return 1
            text = format_for_display(price)
            try:
                send(args.port, text)
                print(f"[{time.strftime('%H:%M:%S')}] {symbol}{price:,.2f}  →  数码管: {text}  (源: {src})")
            except Exception as e:
                print(f"串口发送失败: {e}", file=sys.stderr)
                return 1
            if args.once:
                return 0
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\n已停止")
        return 0


if __name__ == "__main__":
    sys.exit(main())
