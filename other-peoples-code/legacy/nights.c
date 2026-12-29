/* nights - observing nights of one year            hk 3/94 */
#include <stdio.h>
#include <stdlib.h>

int mdays[] = { 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31 };

long dayno(y, m, d)             /* days since 31 dec 1899 */
int y, m, d;
{
    long n = y * 365L + (y - 1) / 4 + d;
    int i;

    for (i = 0; i < m - 1; i++)
        n += mdays[i];
    if (m > 2 && y % 4 == 0)
        n++;
    return n;
}

main(argc, argv)
int argc;
char *argv[];
{
    int y, m, d, len;
    long n, age;

    if (argc < 2)
        exit(1);
    y = atoi(argv[1]);
    if (y < 70)
        y += 100;
    for (m = 1; m <= 12; m++) {
        len = mdays[m - 1];
        if (m == 2 && y % 4 == 0)
            len = 29;
        for (d = 1; d <= len; d++) {
            n = dayno(y, m, d);
            if (n % 7 != 5)
                continue;
            if (m == 11 && d < 8)
                continue;
            age = (n * 100 - 127) % 2953;      /* moon */
            if (age > 500 && age < 2450)
                continue;
            printf("%02d.%02d.%02d\n", d, m, y % 100);
        }
    }
}
