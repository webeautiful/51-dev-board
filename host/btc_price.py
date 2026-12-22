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
数据源：两个国内可直连的源，按序尝试——
        ① 百度财经 finance.pae.baidu.com 的 JSON 报价接口（首选，字段稳定，USD/CNY 都有）；
        ② 币搜网 fangyidian.com 网页源（备用，HTML 正则解析）。
        海外交易所 API 国内不可达，已移除。默认绕过系统代理（很多环境有失效代理
        变量会导致全部超时）；若你的网络必须走代理，加 --proxy。
        网络抖动导致单次抓价失败时，保留数码管当前显示并自动重试，不会退出程序。
        排查用 `bash host/btc.sh --diagnose`，或 --price 手动指定。
"""

import argparse
import json
import re
import sys
import time
import urllib.request

DEFAULT_PORT = "/dev/cu.usbserial-21120"

# 是否走系统代理：默认否。很多环境有失效的代理变量（如 127.0.0.1:xxxx），
# urllib 默认会读它导致所有请求超时；国内源直连即可，不需要代理。
USE_PROXY = False


def _opener():
    if USE_PROXY:
        return urllib.request.build_opener()
    return urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _get(url, timeout):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with _opener().open(req, timeout=timeout) as r:
        return r.read().decode("utf-8", "ignore")


# 数据源（只用国内可直连的）：
#   1) 百度财经：网页背后的 JSON 报价接口，字段稳定，首选。
#      code=BTCUSD / BTCCNY，取 Result.cur.price；接口参数从页面 JS 里扒出来的，
#      属非公开接口，百度若改版可能失效，故保留源 2 兜底。
#   2) 币搜网：HTML 页面正则抠价格，备用。
# 海外交易所 API 国内不可达，已移除。
BAIDU_QUOTE = ("https://finance.pae.baidu.com/vapi/v1/getquotation"
               "?srcid=5353&all=1&code={code}&query={code}&eprop=min"
               "&financeType=foreign&group=huilv_minute&need_reverse_real=1")
FANGYIDIAN = "https://www.fangyidian.com/bt/btc{cur}"
_PRICE_RE = r'class="latest-price"[^>]*>\s*[¥$]?\s*([\d,]+\.\d{2})'


def _try_baidu(cur, timeout, verbose):
    """百度财经 JSON 接口：Result.cur.price"""
    code = "BTCUSD" if cur == "usd" else "BTCCNY"
    url = BAIDU_QUOTE.format(code=code)
    if verbose:
        print(f"  请求 {url}", file=sys.stderr)
    raw = _get(url, timeout)
    d = json.loads(raw)
    if d.get("ResultCode") != 0:
        raise ValueError(f"接口 ResultCode={d.get('ResultCode')}")
    price = float(d["Result"]["cur"]["price"])
    if price <= 0:
        raise ValueError("接口返回空价格")
    return price, "baidu: OK"


def _try_fangyidian(cur, timeout, verbose):
    """币搜网 HTML 页面：<div class="latest-price">"""
    url = FANGYIDIAN.format(cur="" if cur == "usd" else f"-{cur}")
    if verbose:
        print(f"  请求 {url}", file=sys.stderr)
    html = _get(url, timeout)
    m = re.search(_PRICE_RE, html)
    if not m:
        raise ValueError("页面未找到 latest-price 价格")
    return float(m.group(1).replace(",", "")), "fangyidian: OK"


def fetch_price(currency="usd", timeout=8, verbose=False):
    """依次尝试国内源，返回 (价格float 或 None, 状态说明字符串)。

    不抛异常：网络抖动时由调用方决定重试还是退出。
    """
    cur = currency.lower()
    tried = []
    for name, fn in (("baidu", _try_baidu), ("fangyidian", _try_fangyidian)):
        try:
            price, status = fn(cur, timeout, verbose)
            return price, status
        except Exception as e:
            tried.append(f"{name}: {type(e).__name__}: {str(e)[:70]}")
    return None, " / ".join(tried)


def diagnose():
    """逐个测试国内源连通性，不发串口"""
    print("测试国内行情源连通性（USD，已绕过失效代理）：")
    ok = 0
    for name, fn in (("baidu", _try_baidu), ("fangyidian", _try_fangyidian)):
        try:
            price, status = fn("usd", timeout=8, verbose=False)
            ok += 1
            print(f"  [OK]   {status}  → ${price:,.2f}")
        except Exception as e:
            print(f"  [FAIL] {name}: {type(e).__name__}: {str(e)[:70]}")
    print(f"\n{ok}/2 个源可用。")
    if ok == 0:
        print("全不通：检查网络；若必须用代理，加 --proxy；或 --price 手动指定。")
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


def open_serial(port):
    """打开串口一次并等自动下载电路的复位完成。

    关键：这块板的自动下载电路在 DTR 变化时复位芯片。持续刷新时若每轮都
    重新 open()，芯片就会每轮重启一次，数码管闪回上电自检的 88888888。
    所以持续刷新模式下本函数只调用一次，之后各轮只往同一个连接里写数据。
    """
    import serial  # 延迟导入：只有真正要用串口的模式才需要
    ser = serial.Serial(port, 9600, timeout=1)
    ser.dtr = False
    ser.rts = False
    time.sleep(0.4)  # 等芯片被复位后重新跑起来，否则第一帧会丢
    ser.reset_input_buffer()
    return ser


def write_text(ser, text):
    """在已打开的串口上发一帧；不碰 DTR/RTS，所以不会复位芯片。"""
    ser.write((text + "\n").encode("ascii"))
    ser.flush()


def reopen_serial(ser, port, timeout=20):
    """USB 掉线后重新打开串口。

    macOS 上 USB 串口设备重枚举时，旧 fd 会失效，write 报
    [Errno 6] Device not configured。此时要关掉旧连接，等 /dev/cu.*
    节点重新出现（通常几秒）再开。注意 open_serial() 会触发一次
    DTR 复位，数码管会短暂闪一次 88888888，属正常现象。
    """
    try:
        ser.close()
    except Exception:
        pass
    deadline = time.monotonic() + timeout
    last_err = None
    while time.monotonic() < deadline:
        try:
            return open_serial(port)
        except Exception as e:
            last_err = e
            time.sleep(1.0)
    raise RuntimeError(f"串口 {port} 在 {timeout}s 内未恢复: {last_err}")


def send_once(port, text):
    """单次发送（--test / --price）：开 → 发 → 关。"""
    ser = open_serial(port)
    try:
        write_text(ser, text)
    finally:
        ser.close()


def main():
    ap = argparse.ArgumentParser(description="抓 BTC 价格发串口给 51 数码管")
    ap.add_argument("--port", default=DEFAULT_PORT, help=f"串口节点（默认 {DEFAULT_PORT}）")
    ap.add_argument("--interval", type=float, default=5.0, help="刷新间隔秒数（默认 5）")
    ap.add_argument("--currency", default="usd", choices=["usd", "cny"], help="法币（默认 usd）")
    ap.add_argument("--once", action="store_true", help="只发一次就退出")
    ap.add_argument("--price", type=float, help="手动指定价格，跳过网络")
    ap.add_argument("--test", metavar="TEXT", help="发送固定字符串测试硬件，如 12345678")
    ap.add_argument("--diagnose", action="store_true", help="测试国内行情源连通性（不发串口）")
    ap.add_argument("--verbose", action="store_true", help="打印每次请求的 URL")
    ap.add_argument("--proxy", action="store_true", help="使用系统代理（默认绕过；仅在需要代理的网络才加）")
    args = ap.parse_args()

    global USE_PROXY
    USE_PROXY = args.proxy

    # 网络诊断模式
    if args.diagnose:
        diagnose()
        return 0

    # 硬件测试模式
    if args.test:
        try:
            send_once(args.port, args.test)
            print(f"已发送测试串: {args.test}")
            return 0
        except Exception as e:
            print(f"串口发送失败: {e}", file=sys.stderr)
            return 1

    # 手动价格模式
    if args.price is not None:
        text = format_for_display(args.price)
        try:
            send_once(args.port, text)
            print(f"已发送手动价格: {text}")
            return 0
        except Exception as e:
            print(f"串口发送失败: {e}", file=sys.stderr)
            return 1

    # 实时抓取模式：串口只打开一次，刷新循环只往同一连接写数据
    symbol = "¥" if args.currency == "cny" else "$"
    try:
        ser = open_serial(args.port)
    except Exception as e:
        print(f"串口打开失败（{e}），等待设备枚举…", file=sys.stderr)
        try:
            ser = reopen_serial(None, args.port)
        except Exception as e2:
            print(f"串口打开失败: {e2}", file=sys.stderr)
            return 1

    try:
        while True:
            price, status = fetch_price(args.currency, verbose=args.verbose)
            if price is None:
                # 网络抖动是常态：保留数码管当前价格，下一周期自动重试，不退出程序
                print(f"[{time.strftime('%H:%M:%S')}] 抓价失败（{status}），保留当前显示，{args.interval:g}s 后重试", file=sys.stderr)
                if args.once:
                    return 1
                time.sleep(args.interval)
                continue
            text = format_for_display(price)
            try:
                write_text(ser, text)
                print(f"[{time.strftime('%H:%M:%S')}] {symbol}{price:,.2f}  →  数码管: {text}  ({status})")
            except Exception as e:
                # USB 掉线/重枚举会让旧 fd 失效（Errno 6 Device not configured）：
                # 等节点回来重开串口，再把这一帧补发，不退出程序
                print(f"[{time.strftime('%H:%M:%S')}] 串口写入失败（{e}），等待 USB 重新枚举…", file=sys.stderr)
                try:
                    ser = reopen_serial(ser, args.port)
                    write_text(ser, text)
                    print(f"[{time.strftime('%H:%M:%S')}] 串口已恢复，补发: {text}", file=sys.stderr)
                except Exception as e2:
                    print(f"串口重连失败: {e2}", file=sys.stderr)
                    return 1
            if args.once:
                return 0
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\n已停止")
        return 0
    finally:
        ser.close()


if __name__ == "__main__":
    sys.exit(main())
