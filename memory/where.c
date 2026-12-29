// Where do the values live? Prints addresses on the stack and on the heap.
#include <stdio.h>
#include <stdlib.h>

void inner(void) {
    int number = 2;
    printf("number in inner  %p\n", (void *)&number);
}

int main(void) {
    int number = 1;
    char *title = malloc(12);
    printf("number in main   %p\n", (void *)&number);
    inner();
    printf("title in main    %p\n", (void *)&title);
    printf("title points to  %p\n", (void *)title);
    free(title);
}
