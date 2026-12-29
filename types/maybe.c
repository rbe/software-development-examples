// A name that warns, in a language whose types do not: cc maybe.c -o maybe
#include <stdio.h>

// The latest note, or NULL if there is none.
const char *maybe_latest(const char *notes[], int count) {
    if (count == 0) {
        return NULL;
    }
    return notes[count - 1];
}

int main(void) {
    const char *notes[] = {"Bins", "Ladder"};
    for (int count = 2; count >= 0; count -= 2) {
        const char *maybe_note = maybe_latest(notes, count);
        if (maybe_note != NULL) {
            printf("%s\n", maybe_note);
        } else {
            printf("no note yet\n");
        }
    }
}
