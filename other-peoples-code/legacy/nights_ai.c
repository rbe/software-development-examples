#include <stdio.h>
#include <stdlib.h>
#include <string.h>

// Days in each month (non-leap year)
static const int days_in_month[] = {31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31};

// Calculate day number since December 31, 1899 (in days)
// Returns: day number (long), where day 0 is Dec 31, 1899
long day_number(int year, int month, int day) {
    long days = (long)year * 365 + (year - 1) / 4 + day;

    // Add days for months before current month
    for (int i = 0; i < month - 1; i++) {
        days += days_in_month[i];
    }

    // Leap day adjustment: February 29 in leap years (after Feb 1)
    if (month > 2 && year % 4 == 0) {
        days++;
    }

    return days;
}

int main(int argc, char *argv[]) {
    if (argc < 2) {
        fprintf(stderr, "Usage: %s <year>\n", argv[0]);
        return 1;
    }

    int year = atoi(argv[1]);

    // Adjust year if it's before 1970 (e.g., 1900s → 2000s)
    if (year < 70) {
        year += 100;
    }

    // Loop through each month
    for (int month = 1; month <= 12; month++) {
        int days_in_current_month = days_in_month[month - 1];

        // February has 29 days in leap years
        if (month == 2 && year % 4 == 0) {
            days_in_current_month = 29;
        }

        // Loop through each day in the month
        for (int day = 1; day <= days_in_current_month; day++) {
            long day_no = day_number(year, month, day);

            // Skip if day of week is not Friday (5)
            if (day_no % 7 != 5) {
                continue;
            }

            // Skip if it's November and day is before 8th
            if (month == 11 && day < 8) {
                continue;
            }

            // Calculate moon age (in days) from a formula
            long moon_age = (day_no * 100 - 127) % 2953;

            // Only keep days when moon age is between 500 and 2450
            if (moon_age <= 500 || moon_age >= 2450) {
                continue;
            }

            // Print the date in DD.MM.YY format
            printf("%02d.%02d.%02d\n", day, month, year % 100);
        }
    }

    return 0;
}
