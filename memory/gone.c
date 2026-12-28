// FAULTY on purpose: returns the address of a variable that ends with the function.
#include <stdio.h>

int *best_price(void) {
    int best = 19;
    int *where = &best;
    return where;
}

int main(void) {
    int *price = best_price();
    printf("Best price: %d\n", *price);
}
