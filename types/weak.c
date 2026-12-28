// C converts without asking. Faulty on purpose.
#include <stdio.h>

int main(void) {
    int price = 35.9;
    printf("%d\n", price);
    puts("35" + 1);
}
