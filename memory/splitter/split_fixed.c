// The repaired splitter: the memory for a word grows with the word.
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
            // One place must stay free for the zero at the end.
            if (length == size - 1) {
                size = size * 2;
                word = resize(word, size);
            }
            word[length] = tolower(c);
            length++;
        } else if (length > 0) {
            word[length] = '\0';
            puts(word);
            length = 0;
        }
    }
    free(word);
    return 0;
}
