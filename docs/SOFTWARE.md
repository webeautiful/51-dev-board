# 软件环境与安装/卸载

> 记录时间：2026-12-21。所有软件都在 macOS（Apple Silicon）上实际安装并验证过。  
> 本项目的运行只需要下面 6 项；Chrome 网页串口工具不是必需，但占用串口时需关闭。

## 1. 软件清单

| # | 软件                | 版本              | 用途                      | 是否必需        |
| - | ----------------- | --------------- | ----------------------- | ----------- |
| 1 | macOS 内置 CH340 驱动 | `AppleUSBCHCOM` | 让系统识别 USB 串口            | 必需，系统自带     |
| 2 | Homebrew          | 已安装             | 安装 SDCC 的包管理器           | 仅装 SDCC 时需要 |
| 3 | SDCC              | 4.6.0           | 8051 C 编译器（.c → .ihx）   | 写 C 程序时必需   |
| 4 | pyserial          | 3.5             | Python 串口库：stcgal 底层依赖 + `host/btc_price.py` 发价格到板子 | 必需 |
| 5 | stcgal            | 1.10            | STC 单片机 ISP 烧录工具        | 必需          |
| 6 | Xcode Command Line Tools | 随系统安装 | 提供 `make`（统一构建/清理）与 `git`（版本管理） | 必需        |

验证命令（一键自检）：

```
ls /dev/cu.usbserial-*          # 应列出串口节点
sdcc --version                  # 应显示 SDCC 4.6.0
stcgal --version                # 应显示 stcgal 1.10
make --version                  # 应显示 GNU Make 3.81
git --version                   # 应显示 git 2.x
```

> **重要：一律用 `stcgal` 命令，不要用 `python3 -m stcgal`。**  
> macOS 上可能同时存在多个 `python3`（系统 CommandLineTools 的、本项目使用的 Python 3.13 等）。  
> `pip install --user` 会把包装进「执行安装命令的那个 Python」的用户目录，并生成一个 `stcgal`  
> 启动脚本，其 shebang 已写死指向那个 Python。因此直接敲 `stcgal` 永远能找到正确的解释器；  
> 而 `python3 -m stcgal` 取决于你当前终端里 `python3` 指向谁，若不是安装时的那个就会报  
> `No module named stcgal`。如需确认，执行 `head -1 "$(which stcgal)"` 可看到它绑定的解释器路径。  
> 同理，单独验证 pyserial 时也要用安装时的那个解释器；一般不必单独验证，`stcgal --version` 能跑  
> 就说明依赖齐全。
>
> **抓价脚本也踩同一个坑**：`host/btc_price.py` 依赖 pyserial，而本机 pyserial 装在 **WorkBuddy 自带的
> Python**（`~/.workbuddy/binaries/python/versions/3.13.12/bin/python3`）里，系统 python3 没有。  
> 所以不要直接敲 `python3 host/btc_price.py`（会报 `No module named serial`），一律用启动器：
>
> ```
> bash host/btc.sh --price 68421     # 启动器自动找带 pyserial 的解释器
> ```
>
> `host/btc.sh` 依次尝试 `~/.workbuddy/binaries/python/versions/*/bin/python3`（通配符，Python 升级后仍有效）
> 和当前 `python3`，选中第一个能 `import serial` 的来执行。换电脑后若两边都没有 pyserial，先按 2.5 装。
>
> **网络/代理坑**：抓价首选百度财经 JSON 接口、失败切币搜网兜底（海外交易所 API 国内不可达，已移除）。
> 脚本默认**绕过系统代理**——因为某些环境（如本沙箱）有失效的代理变量 `HTTP_PROXY=127.0.0.1:xxxx`，
> urllib 默认读取后所有请求都会超时。判断是否代理问题：`curl --noproxy '*' https://www.baidu.com`
> 秒通、但脚本超时，基本就是代理的锅。若你的网络确实需要代理才能出网，加 `--proxy` 开启。
> 偶发的 `Connection refused` / 超时属网络抖动，脚本会保留数码管当前显示并自动重试，不会退出。
> `--diagnose` 可逐个测试国内行情源连通性。

## 2. 安装步骤（新电脑按顺序执行）

### 2.1 确认串口驱动（无需安装）

插上 USB 线后执行：

```
ls /dev/cu.*
```

应看到 `cu.usbserial-*` 或 `cu.wchusbserial*`。若没有：换一根数据线，或检查系统是否识别 CH340（VID 0x1A86 / PID 0x7523）。

### 2.2 确认 git 与 make（Xcode Command Line Tools）

```bash
xcode-select --install
```

若 `make --version` 和 `git --version` 都能显示版本，说明已安装，可跳过这一步。

### 2.3 安装 Homebrew（若尚未安装）

```
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

安装脚本会提示把 brew 加入 PATH，按提示执行。

### 2.4 安装 SDCC

```
brew install sdcc
```

验证：`sdcc --version`

> 已知现象：在受限沙箱环境下 Homebrew 的 postinstall 步骤会报 `sandbox-exec: Operation not permitted`，但 `sdcc` 与 `sdobjcopy` 可正常使用，不影响本项目。

### 2.5 安装 Python 库

```
python3 -m pip install --user pyserial stcgal
```

验证：

```
stcgal --version    # 应显示 stcgal 1.10
```

> 用 `python3 -m pip install` 安装时，请留意你终端里 `python3` 指向哪个解释器（可用 `which python3` 查看）。  
> 安装后直接用 `stcgal` 命令调用即可，无需再关心解释器问题。若直接敲 `stcgal` 提示 command not found，  
> 把 `$(python3 -m site --user-base)/bin` 加入 PATH。

### 2.6 一条命令装齐（推荐）

上面 2.3 + 2.4 可合并为：

```
brew install sdcc
python3 -m pip install --user pyserial stcgal
```

## 3. 卸载步骤

### 卸载 Python 库

```
python3 -m pip uninstall pyserial stcgal
```

### 卸载 SDCC

```
brew uninstall sdcc
```

### 卸载 Homebrew（可选，会同时移除它管理的所有包）

```
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/uninstall.sh)"
```

### 卸载系统 CH340 驱动

无需卸载，随 macOS 系统提供。

## 4. 换电脑接手 checklist

- [ ] 插上 USB 线，`ls /dev/cu.*` 能看到串口节点
- [ ] 把 `FLASHING.md` 里命令中的串口路径改成新节点的实际路径
- [ ] `make --version` 与 `git --version` 可用
- [ ] `sdcc --version` 可用
- [ ] `stcgal --version` 可用
- [ ] 执行 `make flash`（默认串口或 `PORT=实际节点`），观察流水灯是否跑起来
- [ ] 若握手失败，拨动板子「系统电源开关」关→开一次再试

## 5. 版本兼容备注

- 芯片 BSL 版本 `7.2.5C` 较新，`stcgal` 必须用 `-P stc89a` 协议。
- 老工具 `stcflash`（laborer 版）只能读型号，握手会失败，不要再用。
- `stcgal 1.10` 的 `-a` 参数在 stc89a 下有 bug，避免使用；板子自带自动下载电路已足够。

## 6. Git 与编译产物

项目根目录已执行 `git init`，`.gitignore` 排除以下内容，不会进入仓库：

- `*.ihx`、`*.hex`、`*.bin`（可由源码重新编译的固件）
- `*.asm`、`*.lst`、`*.map`、`*.mem`、`*.rel`、`*.rst`、`*.sym` 等 SDCC 中间文件
- `.DS_Store` 等系统/编辑器杂项

因此 `git add .` 只会加入 `.c` 源码、文档、`Makefile` 与 `.gitignore`。

- `make build`：从源码重新生成固件
- `make clean`：一键删除所有编译产物，仓库始终保持干净
