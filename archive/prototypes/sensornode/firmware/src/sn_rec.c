#include "sn_rec.h"

#include <string.h>

_Static_assert(sizeof(sn_rec_page_t) == 256, "a record must fill one flash page");

void sn_rec_init(sn_rec_t *r, const sn_hal_t *hal, uint8_t unit, uint16_t boot)
{
    memset(r, 0, sizeof *r);
    r->hal = hal;
    r->unit = unit;
    r->boot = boot;
    r->next_page = hal->flash_pages > 0 ? hal->flash_start % hal->flash_pages : 0;
}

static void write_oldest(sn_rec_t *r)
{
    sn_rec_page_t *p = &r->ring[(r->head + SN_REC_PAGES - r->count) % SN_REC_PAGES];
    p->event = r->event;
    p->index = r->index++;
    if (!r->hal->flash_write_page(r->hal->ctx, r->next_page, (const uint8_t *)p)) {
        r->failed = true;
    }
    r->next_page = (r->next_page + 1) % r->hal->flash_pages;
    r->count--;
}

void sn_rec_push(sn_rec_t *r, int32_t code, uint32_t now_ms)
{
    if (r->n == 0) {
        r->raw_ms = now_ms;
    }
    r->raw[r->n++] = code;
    if (r->n < SN_REC_SAMPLES) {
        return;
    }
    r->n = 0;
    uint32_t top = 0;
    for (int i = 0; i < SN_REC_SAMPLES; i++) {
        top |= (uint32_t)(r->raw[i] < 0 ? -r->raw[i] : r->raw[i]);
    }
    uint8_t shift = 0;
    while ((top >> shift) > 32767u) {
        shift++;
    }
    sn_rec_page_t *p = &r->ring[r->head];
    p->magic = SN_REC_MAGIC;
    p->unit = r->unit;
    p->boot = r->boot;
    p->shift = shift;
    p->ms = r->raw_ms;
    for (int i = 0; i < SN_REC_SAMPLES; i++) {
        p->v[i] = (int16_t)(r->raw[i] / (1 << shift));
    }
    r->head = (uint16_t)((r->head + 1) % SN_REC_PAGES);
    r->count = (uint16_t)(r->count < SN_REC_PAGES ? r->count + 1 : SN_REC_PAGES);

    /* Two pages for each new one: the old ring drains while the new data arrives. */
    for (int k = 0; r->on && k < 2 && r->count > 0; k++) {
        write_oldest(r);
    }
    if (r->on && r->left-- <= 1) {
        while (r->count > 0) {
            write_oldest(r);
        }
        r->on = false;
        r->event++;
    }
}

void sn_rec_trigger(sn_rec_t *r, uint32_t seconds)
{
    uint32_t pages = seconds * 175u / SN_REC_SAMPLES + 1u;
    if (!r->on) {
        r->on = true;
        r->index = 0;
        r->left = pages;
    } else if (pages > r->left) {
        r->left = pages;
    }
}
