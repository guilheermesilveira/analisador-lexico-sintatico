int sum_until(int limit) {
    int total = 0;

    for (int i = 0; i < limit; i += 1) {
        if (i % 2 == 0) {
            total += i;
        } else {
            total += 1;
        }
    }

    while (total < 100 && limit > 0) {
        total += limit;
        limit -= 1;
    }

    return total;
}
