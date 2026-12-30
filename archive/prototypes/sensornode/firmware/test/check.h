/* A very small test helper. */
#ifndef CHECK_H
#define CHECK_H

#include <stdio.h>

static int checks_run, checks_failed;

#define CHECK(cond)                                                            \
    do {                                                                       \
        checks_run++;                                                          \
        if (!(cond)) {                                                         \
            checks_failed++;                                                   \
            printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #cond);             \
        }                                                                      \
    } while (0)

#define CHECK_EQ(a, b)                                                         \
    do {                                                                       \
        long long a_ = (long long)(a), b_ = (long long)(b);                    \
        checks_run++;                                                          \
        if (a_ != b_) {                                                        \
            checks_failed++;                                                   \
            printf("FAIL %s:%d: %s is %lld, expected %lld\n", __FILE__, __LINE__, #a, a_, b_); \
        }                                                                      \
    } while (0)

#endif
