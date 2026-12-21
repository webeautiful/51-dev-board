/*
 * 数码管硬件自测（不依赖串口）
 * 上电直接扫描显示 88888888；若公平分两阶段交替测试极性：
 *   阶段 A：按共阴驱动（段码高有效、位选低有效），P1.0 亮作指示
 *   阶段 B：按共阳驱动（段码低有效、位选高有效），P1.7 亮作指示
 * 每阶段约 3 秒，循环。看哪个阶段数码管亮，即可确定极性。
 */
#include <8051.h>
#include <stdint.h>

__sbit __at (0xA6) DU;   /* P2.6 段选锁存 */
__sbit __at (0xA7) WE;   /* P2.7 位选锁存 */

static const uint8_t wei_low[8]  = {0xFE, 0xFD, 0xFB, 0xF7, 0xEF, 0xDF, 0xBF, 0x7F};
static const uint8_t wei_high[8] = {0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80};

/* 长延时，volatile 防优化 */
static void delay_long(volatile unsigned long n)
{
    while (n--);
}

/* 共阴扫描：段码 0x7F 点亮 8，位选低有效 */
static void scan_cathode(void)
{
    uint8_t i;
    P1 = 0xFE; /* P1.0 亮，指示当前为共阴阶段 */
    for (i = 0; i < 8; i++) {
        DU = 0; WE = 1; P0 = wei_low[i];  WE = 0;
        DU = 1; P0 = 0x7F;                 DU = 0;
        delay_long(60);
    }
}

/* 共阳扫描：段码取反 0x80 点亮 8，位选高有效 */
static void scan_anode(void)
{
    uint8_t i;
    P1 = 0x7F; /* P1.7 亮，指示当前为共阳阶段 */
    for (i = 0; i < 8; i++) {
        DU = 0; WE = 1; P0 = wei_high[i]; WE = 0;
        DU = 1; P0 = 0x80;                 DU = 0;
        delay_long(60);
    }
}

void main(void)
{
    while (1) {
        scan_cathode();
        scan_anode();
    }
}
