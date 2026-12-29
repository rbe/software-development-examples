int missing(int people, int chairs) {
    if (people > chairs) {
        return people - chairs;
    }
    return 0;
}
