# 51 单片机开发板项目

清翔电子 STC89C52RC 开发板的学习与实验项目。目标是让任何人（包括 AI Agent）拿到这块板子后，能在几分钟内接手并继续实验。

**状态**：2026-12-21，流水灯、节奏音乐灯、比特币价格显示器（串口 + 数码管动态扫描）均已端到端验证通过。

## 目录结构

```
51-dev-board/                   # 已初始化 Git 仓库
├── README.md                 # 本文件：总览与快速开始
├── Makefile                  # 统一入口：build / flash / clean
├── .gitignore                # 排除编译产物，只跟踪源码与文档
├── docs/
│   ├── ROADMAP.md            # 实验路线图：接下来玩什么（从这里开始）
│   ├── HARDWARE.md           # 硬件环境关键信息（换电脑必读）
│   ├── SOFTWARE.md           # 软件清单 + 安装/卸载步骤
│   └── FLASHING.md           # 烧录流程 + 排查手册
├── firmware/                 # 源码目录（固件由 make build 现场生成）
│   ├── led_blink.c           # 流水灯源码（已验证）
│   ├── led_music.c           # 节奏音乐灯（鼓点/音阶/蹦迪三模式）
│   └── btc_price.c           # 比特币价格显示（串口收 + 数码管扫描）
└── host/                     # 电脑端脚本（在 Mac 上运行，非烧录固件）
    └── btc_price.py          # 抓 BTC 价格 → 串口发给板子
```

> `firmware/` 里只保留 `.c` 源码。`.ihx` 固件和 SDCC 中间文件都属于编译产物，
> 被 `.gitignore` 排除、不入库；需要时用 `make build` 重新生成，`make clean` 一键清理。

## 快速开始（换电脑接手 5 步）

1. 插上 USB 线，执行 `ls /dev/cu.*`，记下 `cu.usbserial-*` 节点名。
2. 按 `docs/SOFTWARE.md` 安装 SDCC、pyserial、stcgal。
3. 执行 `make flash PORT=/dev/cu.xxxx`（端口用第 1 步查到的名字）；它会自动编译再烧录。
4. 观察板子左侧的 8 位流水灯是否依次点亮。
5. 灯跑起来后，打开 `docs/ROADMAP.md`，按里面的顺序一个个往下玩。

## 接下来玩什么

见 **`docs/ROADMAP.md`**：从流水灯变体、蜂鸣器、按键，到数码管、液晶、串口，再到时钟/温度/I2C 传感器和综合项目，共 16 个实验（+ 1 个加餐），按难度分五个阶段，每个都标注了难度、知识点、前置实验和待确认的引脚。

**比特币价格显示器**（实验 16，已做）用法：
```bash
make flash TARGET=btc_price            # 先烧固件到板子
bash host/btc.sh                       # 电脑端抓价并持续刷新
bash host/btc.sh --once                # 只发一次
bash host/btc.sh --price 68421         # 网络不通时手动指定
bash host/btc.sh --test 12345678       # 固定串测硬件
bash host/btc.sh --diagnose            # 抓不到价时，测试国内行情源连通性
bash host/btc.sh --proxy               # 仅当网络必须走代理时才加
```

> `btc.sh` 是启动器：它自动找到装了 `pyserial` 的 Python 再运行脚本，不用管终端里 `python3` 指向谁。
> 本项目里 `pyserial` 装在 WorkBuddy 自带的 Python 中，直接敲 `python3 host/btc_price.py` 会报
> `No module named serial`。详见 `docs/SOFTWARE.md`。

## 一句话速查

```bash
make build                               # 编译：源码 → .ihx
make flash PORT=/dev/cu.usbserial-21120  # 编译并烧录（默认串口就是它，可省略 PORT）
make clean                               # 一键清理全部编译产物，只留源码
make help                                # 查看所有命令
```

## Git 版本管理

项目根目录已初始化 Git 仓库，只跟踪源码与文档，编译产物自动排除：

```bash
git status                       # 查看改动
git add . && git commit -m "说明"  # 提交（.ihx / 中间文件不会被加入）
make clean                       # 清理编译产物，保持仓库干净
```

> 若提交时报 `Author identity unknown`，执行
> `git config user.name "你的名字"` 和 `git config user.email "你的邮箱"`（加 `--local` 则只对本仓库生效）。

## 给 AI Agent 的结构化上下文

```yaml
board:
  vendor: "清翔电子 / Qing Xiang Electronics"
  mcu: "STC89C52RC"
  package: "DIP-40"
  flash_kb: 8
  eeprom_kb: 6
  frequency_mhz: 11.088
  bsl_version: "7.2.5C"
  mcu_id: "f05116537bcca"

usb_serial:
  bridge: "WCH CH340/CH341"
  vid_pid: "0x1A86 / 0x7523"
  port_2026_12_21: "/dev/cu.usbserial-21120"
  port_note: "后缀随电脑/USB口变化，每次用 ls /dev/cu.* 重新确认"
  macos_driver: "com.apple.DriverKit.AppleUSBCHCOM (built-in)"

toolchain:
  compiler: "sdcc 4.6.0 (brew install sdcc)"
  flasher: "stcgal 1.10 (pip install --user stcgal)"
  required_protocol: "-P stc89a"
  avoid: ["stcflash (握手失败)", "stcgal -a (参数 bug)"]

flashing:
  compile: "make build TARGET=<name>"
  burn: "make flash TARGET=<name> PORT=<PORT>"
  clean: "make clean"
  note: "Makefile 封装了 sdcc + stcgal，优先用它；换电脑后 PORT 必改"
  auto_reset: true
  manual_reset: "拨动系统电源开关 关→开，或按 S1"

repo:
  initialized: true
  tracked: ["*.md", "Makefile", ".gitignore", "firmware/*.c"]
  ignored: ["*.ihx", "*.hex", "*.bin", "SDCC 中间文件", ".DS_Store"]

onboard:
  leds: "P1, active-low (verified)"
  led_colors: "LED1-8 = 红黄绿蓝红黄绿蓝 (从左到右, user-confirmed)"
  led_color_note: "颜色硬件固定, 程序只控制亮灭; LED编号与P1口位对应未逐一验证"
  lcd1602: "data P0, control P2"
  lcd12864: "20P header below LCD1602 (revealed after removing LCD)"
  seg7: "8-digit common-cathode, data P0, DU=P2.6 (segment), WE=P2.7 (digit)"
  serial: "P3.0/P3.1 via CH340, 9600-8-N-1"
  keypad_4x4: "S6-S21 (need schematic for P3 mapping)"
  wireless_header: "4P near RTC module"
  rtc: "DS1302 + coin cell"
  eeprom: "24C02"
  ad_da: "PCF8591 (silk-screen confirmed)"
  buzzer: "BUZ1"
  ir_receiver: "top-right corner (silk IRLED)"
```

## 实验记录

| 日期 | 实验 | 状态 |
| --- | --- | --- |
| 2026-12-21 | P1 口 8 位流水灯（C 语言，`led_blink.c`） | 编译、烧录、目视验证通过 |
| 2026-12-21 | 实验 1 · 节奏音乐灯（`led_music.c`，鼓点/音阶/蹦迪） | 编译、烧录通过，用户目视确认正常 |
| 2026-12-21 | 实验 16 · 比特币价格显示器（`btc_price.c` + `host/btc_price.py`） | 端到端验证通过：上电自检 88888888，串口发价后数码管正确显示 |

完整实验顺序见 `docs/ROADMAP.md`。每完成一个实验，在这里追加一行记录。

## 安全须知

1. 初期只用 USB 供电，不接外部 DC 电源。
2. 不随意短接排针，尤其电源与 IO。
3. 烧录会覆盖 Flash 用户程序，但默认保留 EEPROM 数据。
4. 主控为 DIP 封装，可直接更换同型号芯片。
