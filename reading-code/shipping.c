#include <stdbool.h>
#include <stdio.h>

int shipping(int total, bool express) {
    int cost = 5;
    if (total > 50) {
        cost = 0;
    }
    if (express) {
        cost = cost + 8;
    }
    return cost;
}

int main(void) {
    printf("%d\n", shipping(50, false));
}
