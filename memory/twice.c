// FAULTY on purpose: gives the same memory back twice.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void show(char *title) {
    printf("Title: %s\n", title);
    free(title);
}

int main(void) {
    char *title = malloc(16);
    strcpy(title, "Terrace boards");
    show(title);
    free(title);
}
