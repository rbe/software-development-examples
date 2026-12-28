// FAULTY on purpose: keeps a pointer into a list that moves when it grows.
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    int *prices = malloc(2 * sizeof(int));
    prices[0] = 35;
    prices[1] = 240;

    int *first = &prices[0];
    prices = realloc(prices, 1000 * sizeof(int));
    printf("First price: %d\n", *first);
    free(prices);
}
