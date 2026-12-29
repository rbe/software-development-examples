/* The same two doors in C. Faulty on purpose: a data race. */
#include <pthread.h>
#include <stdio.h>

int rides = 0;

void *door(void *unused) {
    for (int i = 0; i < 1000000; i++)
        rides = rides + 1;
    return NULL;
}

int main(void) {
    pthread_t first, second;
    pthread_create(&first, NULL, door, NULL);
    pthread_create(&second, NULL, door, NULL);
    pthread_join(first, NULL);
    pthread_join(second, NULL);
    printf("%d of 2000000\n", rides);
}
