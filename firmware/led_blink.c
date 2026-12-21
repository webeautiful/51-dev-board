#include <8051.h>

/* 简单延时：在 11.088MHz、12T 模式下约 0.1 秒。
   必须用 volatile：否则 SDCC 会把空循环当成「无副作用」直接优化掉，
   导致 delay() 调用消失、流水灯快到看起来像全亮。 */
void delay(void)
{
    volatile unsigned char i, j;
    for (i = 200; i > 0; i--)
        for (j = 250; j > 0; j--)
            ;
}

void main(void)
{
    unsigned char led = 0xFE;   /* 1111 1110：第一盏灯亮 */

    while (1)
    {
        P1 = led;               /* 流水灯接在 P1 口，低电平点亮 */
        delay();
        led = (led << 1) | (led >> 7);  /* 循环左移，换下一盏灯 */
    }
}
