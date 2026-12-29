// FAULTY on purpose: which of the three mistakes is it?
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    int *prices = malloc(2 * sizeof(int));
    prices[0] = 35;
    prices[1] = 240;
    int *offer = prices;
    offer[1] = 200;
    printf("Second price: %d\n", prices[1]);
    free(offer);
    free(prices);
}
