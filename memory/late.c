// FAULTY on purpose: uses the memory after giving it back.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(void) {
    char *title = malloc(16);
    strcpy(title, "Terrace boards");
    free(title);

    char *code = malloc(16);
    strcpy(code, "bike lock 7391");
    printf("Title: %s\n", title);
    free(code);
}
