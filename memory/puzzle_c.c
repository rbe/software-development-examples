// FAULTY on purpose: which of the three mistakes is it?
#include <stdio.h>
#include <stdlib.h>

int total(int *prices) {
    int sum = prices[0] + prices[1];
    free(prices);
    return sum;
}

int main(void) {
    int *prices = malloc(2 * sizeof(int));
    prices[0] = 35;
    prices[1] = 240;
    printf("Total: %d\n", total(prices));
    printf("First price: %d\n", prices[0]);
}
