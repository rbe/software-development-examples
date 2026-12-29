// FAULTY on purpose: the result may not fit into an int.
#include <stdio.h>
#include <stdlib.h>

int main(int argc, char *argv[]) {
    int days = atoi(argv[1]);
    int milliseconds = days * 24 * 60 * 60 * 1000;
    printf("%d days = %d milliseconds\n", days, milliseconds);
}
