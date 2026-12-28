// FAULTY on purpose: n + 1 may not fit into an int.
#include <stdio.h>
#include <stdlib.h>

int main(int argc, char *argv[]) {
    int n = atoi(argv[1]);
    int next = n + 1;
    if (next > n) {
        printf("%d is greater than %d\n", next, n);
    } else {
        printf("%d is NOT greater than %d\n", next, n);
    }
}
