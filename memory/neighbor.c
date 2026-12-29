// FAULTY on purpose: copies a word without asking whether it fits.
#include <stdio.h>

struct entry {
    char word[16];
    int count;
};

int main(int argc, char *argv[]) {
    struct entry entry;
    entry.count = 3;

    int i = 0;
    while (argv[1][i] != '\0') {
        entry.word[i] = argv[1][i];
        i++;
    }
    entry.word[i] = '\0';
    printf("%s: %d times\n", entry.word, entry.count);
}
