// FAULTY on purpose: which of the three mistakes is it?
#include <stdio.h>

int main(void) {
    int prices[3] = {35, 240, 19};
    int sum = 0;
    for (int i = 0; i <= 3; i++) {
        sum = sum + prices[i];
    }
    printf("Sum: %d\n", sum);
}
