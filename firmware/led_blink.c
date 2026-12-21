#include <8051.h>

/* 简单延时：在 11.0592MHz、12T 模式下约 0.1 秒 */
void delay(void)
{
    unsigned char i, j;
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
