/*
 * 比特币价格显示器 —— 51 单片机端固件
 *
 * 硬件：清翔电子 QX-MCS51 V2.0 / STC89C52RC / 11.088MHz / 12T
 *   P0       数码管段码数据（经两片 74HC573 锁存）
 *   P2.6 DU  段选锁存端
 *   P2.7 WE  位选锁存端
 *   P3.0/P3.1 UART，9600-8-N-1
 *
 * 协议：电脑经串口发 ASCII 字符串，以 \n 或 \r 结束
 *   数字 0-9 → 段码；'.' 合并到前一位的小数点；'-' 显示横杠；其它字符熄灭
 *   最多 8 个显示位，按收到顺序从左到右填
 *   例：发 "68421.35\n" → 数码管显示 68421.35
 *
 * 注意：本项目所有延时循环变量必须用 volatile，否则被 SDCC 优化掉（血泪教训）
 */
#include <8051.h>
#include <stdint.h>

/* P2.6/P2.7 的位地址（P2 的 SFR 地址为 0xA0） */
__sbit __at (0xA6) DU;
__sbit __at (0xA7) WE;

/* 共阴数码管段码：bit0=a ... bit6=g, bit7=dp(小数点) */
static const uint8_t seg_table[10] = {
    0x3F, /* 0 */
    0x06, /* 1 */
    0x5B, /* 2 */
    0x4F, /* 3 */
    0x66, /* 4 */
    0x6D, /* 5 */
    0x7D, /* 6 */
    0x07, /* 7 */
    0x7F, /* 8 */
    0x6F  /* 9 */
};

/* 位选：共阴低电平选中，从左数第 1~8 位 */
static const uint8_t wei_table[8] = {
    0xFE, 0xFD, 0xFB, 0xF7, 0xEF, 0xDF, 0xBF, 0x7F
};

/* 显示缓冲，存段码；上电先显示 88888888 自检，确认极性与硬件正常 */
volatile uint8_t disp[8] = {0x7F, 0x7F, 0x7F, 0x7F, 0x7F, 0x7F, 0x7F, 0x7F};
volatile uint8_t rx_buf[16];                          /* 串口接收缓冲 */
volatile uint8_t rx_len = 0;
volatile uint8_t rx_done = 0;

/* 扫描一位后的短延时；volatile 防止被优化 */
static void delay_scan(void)
{
    volatile unsigned int i = 120;
    while (i--);
}

/* UART 中断：收 ASCII 到换行结束 */
void uart_isr(void) __interrupt(4)
{
    if (RI) {
        uint8_t c;
        RI = 0;
        c = SBUF;
        if (c == '\n' || c == '\r') {
            if (rx_len > 0) rx_done = 1;
        } else if (rx_len < 15) {
            rx_buf[rx_len++] = c;
        }
    }
}

/* 解析接收字符串到显示缓冲
 * '.' 不单独占位，合并到前一位的 dp 位
 */
static void parse_rx(void)
{
    uint8_t i, pos = 0;
    uint8_t tmp[8] = {0, 0, 0, 0, 0, 0, 0, 0};

    for (i = 0; i < rx_len && pos < 8; i++) {
        uint8_t c = rx_buf[i];
        if (c >= '0' && c <= '9') {
            tmp[pos++] = seg_table[c - '0'];
        } else if (c == '.') {
            if (pos > 0) tmp[pos - 1] |= 0x80; /* 共阴 dp 在最高位 */
        } else if (c == '-') {
            tmp[pos++] = 0x40;
        } else {
            tmp[pos++] = 0x00; /* 空格等 → 熄灭 */
        }
    }
    for (i = 0; i < 8; i++) disp[i] = tmp[i];
}

/* 动态扫描：8 位轮流点亮，靠视觉暂留形成同时显示 */
static void scan(void)
{
    uint8_t i;
    for (i = 0; i < 8; i++) {
        DU = 0;
        WE = 1;
        P0 = wei_table[i]; /* 位选 */
        WE = 0;            /* 锁存位选 */

        DU = 1;
        P0 = disp[i];      /* 段码 */
        DU = 0;            /* 锁存段码 */

        delay_scan();
    }
}

void main(void)
{
    /* 9600 @ 11.088MHz 12T: 256 - 11088000/(12*32*9600) ≈ 253 = 0xFD */
    TMOD = 0x20; /* T1 模式 2，8 位自动重装 */
    TH1  = 0xFD;
    TL1  = 0xFD;
    TR1  = 1;
    SCON = 0x50; /* 模式 1，8 位 UART，允许接收 */
    ES   = 1;
    EA   = 1;

    while (1) {
        scan();
        if (rx_done) {
            ES = 0;        /* 解析期间关串口中断，避免缓冲竞争 */
            rx_done = 0;
            parse_rx();
            rx_len = 0;
            ES = 1;
        }
    }
}
