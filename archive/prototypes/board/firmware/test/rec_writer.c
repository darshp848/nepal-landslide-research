/* Lets the real recorder (sn_rec.c) write a flash image, and notes what went in.
 * rec_writer image.bin truth.csv first_page boot [ring] */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "sn_rec.h"

static FILE *image;
static bool put(void *ctx, uint32_t page, const uint8_t *data)
{
    (void)ctx;
    fseek(image, (long)page * 256, SEEK_SET);
    return fwrite(data, 256, 1, image) == 1;
}

int main(int argc, char **argv)
{
    if (argc < 6) {
        return 2;
    }
    image = fopen(argv[1], "r+b");
    FILE *truth = fopen(argv[2], "a");
    const uint32_t boot = (uint32_t)atoi(argv[4]);
    static sn_rec_t r;
    const sn_hal_t hal = { .flash_write_page = put, .flash_pages = (uint32_t)atoi(argv[5]),
                           .flash_start = (uint32_t)atoi(argv[3]) };
    if (image == NULL || truth == NULL) {
        return 2;
    }
    sn_rec_init(&r, &hal, 2, (uint16_t)boot);
    srand(boot);
    /* 100 s, recordings at 30 s and 85 s, loud enough for shifts 0 to 8 */
    for (int k = 0; k < 173 * 100; k++) {
        const uint32_t ms = 1000u + (uint32_t)((double)k * 23664.0 / 4096.0);
        const int amp = k % 5000 < 2500 ? 20000 : 8388607;
        const int32_t code = (int32_t)(((double)rand() / RAND_MAX * 2 - 1) * amp);
        if (k % 173 == 0 && (k / 173 == 30 || k / 173 == 85)) {
            sn_rec_trigger(&r, 5);
        }
        fprintf(truth, "%u,%u,%d\n", boot, ms, code);
        sn_rec_push(&r, code, ms);
    }
    fclose(truth);
    fclose(image);
    printf("%u\n", r.next_page);
    return r.failed;
}
