// A variable, its address, and a pointer that leads to it.
#include <stdio.h>

void double_it(int *price) {
    *price = *price * 2;
}

int main(void) {
    int price = 35;
    int *where = &price;
    printf("%d is stored at %p\n", *where, (void *)where);
    double_it(&price);
    printf("Now it is %d\n", price);
}
