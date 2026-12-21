#include <8051.h>

/*
 * led_music.c — 有节奏的「音乐灯」
 *
 * 8 个 LED 接在 P1 口，低电平点亮（P1 = 0x00 全亮，0xFF 全灭）。
 * 颜色 LED1..LED8 = 红黄绿蓝红黄绿蓝（用户实测）。
 *
 * 三个模式自动轮播，用亮灯数量 + 时长模拟打击乐的律动：
 *   1) 鼓点「咚—次—哒—次」：全亮=重拍，单灯/分组=轻拍，全灭=休止
 *   2) 彩色音阶：8 个灯依次上行再下行，像手指划过琴键
 *   3) 蹦迪：两组灯快速交替 + 全闪三下收尾
 *
 * 注：LED 编号与 P1.x 位的严格对应尚未逐一验证，故用「分组」描述效果。
 */

/* 一个节奏单位 ≈ 0.1 秒（11.088MHz / 12T）。
   循环变量必须 volatile，否则 SDCC 会把空循环优化掉，
   灯会快到看起来「全亮」（见 FLASHING.md 的坑）。 */
static void beat(void)
{
    volatile unsigned char i, j;
    for (i = 180; i > 0; i--)
        for (j = 250; j > 0; j--)
            ;
}

/* 等待 n 个节奏单位（n 传 0 会下溢，调用时务必给正数） */
static void rest(unsigned char n)
{
    while (n--) beat();
}

/* 模式 1 · 鼓点：4 小节「咚 次 哒 次」 */
static void mode_drum(void)
{
    unsigned char bar;
    for (bar = 0; bar < 4; bar++) {
        P1 = 0x00; rest(2);   /* 咚：全亮，重且长 */
        P1 = 0xFF; rest(1);   /* 休止 */
        P1 = 0x7F; rest(1);   /* 次：单灯轻点 */
        P1 = 0xFF; rest(1);   /* 休止 */
        P1 = 0xAA; rest(1);   /* 哒：A 组（P1.0/2/4/6） */
        P1 = 0xFF; rest(1);   /* 休止 */
        P1 = 0x55; rest(1);   /* 次：B 组（P1.1/3/5/7） */
        P1 = 0xFF; rest(2);   /* 小节间停顿长一点 */
    }
}

/* 模式 2 · 彩色音阶：单灯依次上行 + 下行，弹两遍 */
static void mode_scale(void)
{
    unsigned char i, led, pass;
    for (pass = 0; pass < 2; pass++) {
        led = 0xFE;
        for (i = 0; i < 8; i++) {          /* 上行 */
            P1 = led;
            rest(1);
            led = (led << 1) | (led >> 7);
        }
        led = 0x7F;
        for (i = 0; i < 8; i++) {          /* 下行 */
            P1 = led;
            rest(1);
            led = (led >> 1) | (led << 7);
        }
    }
}

/* 模式 3 · 蹦迪：两组交替 8 次 + 全闪 3 下收尾 */
static void mode_disco(void)
{
    unsigned char i;
    for (i = 0; i < 8; i++) {
        P1 = 0xAA; rest(1);   /* A 组 */
        P1 = 0x55; rest(1);   /* B 组 */
    }
    for (i = 0; i < 3; i++) {
        P1 = 0x00; rest(1);   /* 全亮 */
        P1 = 0xFF; rest(1);   /* 全灭 */
    }
}

void main(void)
{
    while (1) {
        mode_drum();
        rest(4);              /* 模式间停顿，像曲目间隔 */
        mode_scale();
        rest(4);
        mode_disco();
        rest(4);
    }
}
