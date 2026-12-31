// Exercise, part D: still FAULTY. The memory comes from the heap, but it does not grow yet.
#include <ctype.h>
#include <stdio.h>
#include <stdlib.h>

char *resize(char *word, int size) {
    char *bigger = realloc(word, size);
    if (bigger == NULL) {
        fputs("No memory left.\n", stderr);
        exit(1);
    }
    return bigger;
}

int main(void) {
    int size = 16;
    char *word = resize(NULL, size);
    int length = 0;
    int c;
    while ((c = getchar()) != EOF) {
        if (!isspace(c)) {
            // Your lines: when is the word full, and what happens then?
            word[length] = tolower(c);
            length++;
        } else if (length > 0) {
            word[length] = '\0';
            puts(word);
            length = 0;
        }
    }
    // Your line: who gives the memory back?
    return 0;
}
