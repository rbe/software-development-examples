/* nights - observing nights of one year            hk 3/94, changed 12/26 */
#include <stdio.h>
#include <stdlib.h>

/* Years count from 1900 everywhere, so 2027 is 127. */
static const int mdays[] = { 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31 };

static int length(int y, int m)
{
    return m == 2 && y % 4 == 0 ? 29 : mdays[m - 1];
}

/* days since 31 December 1899 */
static long dayno(int y, int m, int d)
{
    long n = y * 365L + (y - 1) / 4 + d;

    for (int i = 1; i < m; i++)
        n += length(y, i);
    return n;
}

/* Is the club on the hill in this night? */
static int observing(int y, int m, int d)
{
    long n = dayno(y, m, d);
    int weekday = y < 127 ? 5 : 6;      /* Friday, from 2027 on Saturday */
    long age = (n * 100 - 127) % 2953;  /* of the moon, in hundredths of a day */

    if (n % 7 != weekday)
        return 0;
    if (m == 11 && d < 8)               /* the children need the field, see the minutes of 9 October 2026 */
        return 0;
    return age <= 500 || age >= 2450;
}

int main(int argc, char *argv[])
{
    if (argc < 2)
        return 1;
    int y = atoi(argv[1]);
    if (y < 70)
        y += 100;
    for (int m = 1; m <= 12; m++)
        for (int d = 1; d <= length(y, m); d++)
            if (observing(y, m, d))
                printf("%02d.%02d.%02d\n", d, m, y % 100);
    return 0;
}
