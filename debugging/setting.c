/* Faulty on purpose: nobody checks whether the setting exists. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

size_t room(const char *folder) {
    return strlen(folder) + strlen("/notes.txt") + 1;
}

int main(void) {
    const char *folder = getenv("AIMEE_NOTES");
    printf("The path needs %zu bytes.\n", room(folder));
}
