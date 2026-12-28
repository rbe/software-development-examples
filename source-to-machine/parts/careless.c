// Faulty on purpose: the announcement of minutes is wrong.
#include <stdio.h>

int minutes(int hours);

int main(void) {
    printf("%d minutes\n", minutes(2));
    return 0;
}
