# 51 单片机开发板 —— 统一构建 / 烧录 / 清理入口
# 在项目根目录执行：
#   make build                    编译 firmware/led_blink.c
#   make flash                    编译并烧录（默认串口 /dev/cu.usbserial-21120）
#   make flash PORT=/dev/cu.xxx   换电脑时指定实际串口
#   make clean                    删除所有编译产物，保留源码
#   make help                     查看全部命令

TARGET ?= led_blink
PORT   ?= /dev/cu.usbserial-21120
FW_DIR := firmware

.PHONY: all build flash clean help

all: build

# 编译：在 firmware/ 内执行，产物不会散落到项目根目录
build:
	cd $(FW_DIR) && sdcc $(TARGET).c

# 烧录：先编译，再写入芯片；自动下载电路会复位，一般无需手动断电
flash: build
	stcgal -P stc89a -p $(PORT) -l 2400 -b 9600 $(FW_DIR)/$(TARGET).ihx

# 统一清理：删除固件与全部 SDCC 中间文件，只保留 .c 源码
clean:
	cd $(FW_DIR) && rm -f \
		*.ihx *.hex *.bin \
		*.asm *.adb *.cdb *.lk *.lst *.map *.mem *.rel *.rst *.sym *.omf

help:
	@echo "可用命令："
	@echo "  make build [TARGET=名字]                 编译源码生成 .ihx"
	@echo "  make flash [TARGET=名字] [PORT=串口节点]  编译并烧录到板子"
	@echo "  make clean                               清理全部编译产物（保留源码）"
	@echo "  make help                                显示本帮助"
