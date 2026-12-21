# 烧录操作流程

本项目所有程序都保存在 `firmware/` 目录下。烧录 = 编译（.c → .ihx）+ 写入（.ihx → 芯片 Flash）。

## 1. 标准流程（推荐用 Makefile）

假设当前在项目根目录 `/Users/zyn/Documents/test/51-dev-board/`：

### 一条命令编译并烧录

```bash
make flash                               # 默认串口 /dev/cu.usbserial-21120
make flash PORT=/dev/cu.xxxx             # 换电脑时指定实际串口
```

`make flash` 会先执行 `make build`（用 SDCC 把 `firmware/<TARGET>.c` 编译成 `firmware/<TARGET>.ihx`），
再调用 `stcgal` 写入芯片。换别的实验程序时加 `TARGET=名字`，例如 `make flash TARGET=buzzer_test`。

### 只编译、不烧录

```bash
make build                               # 生成 firmware/led_blink.ihx
```

产出 `firmware/led_blink.ihx`（Intel HEX 格式固件）。SDCC 还会生成 `.asm`、`.lst`、`.map`
等中间文件——这些和 `.ihx` 都属于编译产物，被 `.gitignore` 排除、不入库。

### 底层等价命令（排错时才需要手写）

```bash
cd firmware && sdcc led_blink.c && cd ..
stcgal -P stc89a -p /dev/cu.usbserial-21120 -l 2400 -b 9600 firmware/led_blink.ihx
```

**换电脑后**：把 `PORT=` 或 `-p` 后面的路径换成实际的串口节点（用 `ls /dev/cu.*` 查）。

成功输出的关键行类似：

```
Target model: STC89C52 / Magic F051 / Code flash 8.0 KB
Target frequency: 11.088 MHz
Target BSL version: 7.2.5C
Loading flash: 192 bytes (Intel HEX)
Writing flash: 100% ...
done
Disconnected!
```

## 2. 参数逐项说明

| 参数 | 值 | 为什么 |
| --- | --- | --- |
| `-P stc89a` | stc89a 协议 | 芯片 BSL 是 7.2.5C，老 `stc89` 协议握手失败；这是关键参数 |
| `-p` | `/dev/cu.usbserial-21120` | 串口节点，换电脑需改 |
| `-l 2400` | 握手波特率 2400 | STC ISP 探测阶段的标准低速 |
| `-b 9600` | 传输波特率 9600 | 实测稳定；再高容易失败 |
| `-D` | 可选，调试输出 | 排错时才加，会打印完整数据包 |
| `-a` | **不要用** | stcgal 1.10 + stc89a 下有参数数量 bug |

板上的「自动下载模块」会在打开串口时自动复位芯片，**一般不需要手动断电**。
若卡在 `Waiting for MCU, please cycle power`，拨动「系统电源开关」关→开一次即可。

## 3. 常见程序改动示例

编辑 `firmware/led_blink.c` 后，直接执行 `make flash` 即可（会自动重新编译）。

| 想实现的效果 | 改动位置 |
| --- | --- |
| 流速加倍 | `delay()` 里 `i = 200` 改成 `100` |
| 流速减半 | `i = 200` 改成 `400` |
| 反向流动 | `led = (led << 1) \| (led >> 7);` 改成 `led = (led >> 1) \| (led << 7);` |
| 两盏交替跳 | 初始值 `0xFE` 改成 `0xAA` |

> **写延时函数的铁律**：循环变量必须加 `volatile`（如 `volatile unsigned char i, j;`）。
> 否则 SDCC 会把空循环 `for(...);` 判定为「无副作用」并把 `delay()` 调用整个优化掉，
> 结果是灯翻转快到肉眼看不清，看起来像「8 个灯全亮」。这个项目已经踩过一次坑，
> 修法见提交 `c155c27`。

## 4. 常见问题排查

| 现象 | 原因 / 处理 |
| --- | --- |
| `ls /dev/cu.*` 看不到串口 | 换数据线；确认 CH340 被识别（VID 0x1A86 / PID 0x7523） |
| 提示串口被占用 | 关掉网页串口工具（Chrome 曾占用该设备）或其他串口助手 |
| `Waiting for MCU, please cycle power` 后失败 | 拨动系统电源开关关→开一次，或按复位键 S1 |
| 握手失败但能读到型号 | 检查是否用了 `-P stc89a`；不要用老工具 stcflash |
| 烧录成功但灯不亮 | 确认程序写的是 P1 口且低电平有效；调一下「液晶对比度调节」不影响 LED |
| 烧录成功但 8 个灯全亮（看不出流动） | 延时循环被 SDCC 优化掉了：`delay()` 里的 `i/j` 必须声明为 `volatile`，然后重新 `make flash` |
| 编译报找不到 `8051.h` | SDCC 未装好，执行 `brew install sdcc` |

## 5. 程序归档约定

- 每个实验一个 `.c` 源文件放 `firmware/`，文件名用英文、下划线，例如 `key_control.c`、`buzzer_test.c`。
- 对应的 `.ihx` 固件由 `make build` 生成，**不入库**（`.gitignore` 已排除）；提交仓库时只提交 `.c` 源码和文档。
- `make clean` 会删除 `firmware/` 下所有 `.ihx` 与 SDCC 中间文件，保留全部 `.c` 源码。
- 新程序先 `make build` 编译通过再 `make flash`；烧录成功后在 README 的「实验记录」里追加一行。
- 不要删除 `firmware/led_blink.c`——它是已验证可用的最小参照程序。
