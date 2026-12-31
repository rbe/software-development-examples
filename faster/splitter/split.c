// FAULTY on purpose: trusts that no word is longer than 15 characters.
#include <ctype.h>
#include <stdio.h>

int main(void) {
    char word[16];
    int length = 0;
    int c;
    while ((c = getchar()) != EOF) {
        if (!isspace(c)) {
            word[length] = tolower(c);
            length++;
        } else if (length > 0) {
            word[length] = '\0';
            puts(word);
            length = 0;
        }
    }
    return 0;
}
