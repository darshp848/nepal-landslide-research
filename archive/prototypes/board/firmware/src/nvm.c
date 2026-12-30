/* Small records in the last four 2 KB pages of the processor's own flash.
 *
 * Every record is written new, 64 bytes, never over an old one. The check sum is written last,
 * so after a power failure either the new record is whole or the old one still counts. A double
 * word that was being written when the power went may give an ECC error, which the processor
 * reports as an NMI: the handler only notes it, and the record is passed over.
 *
 * Erasing a page stops the processor for 22 to 25 ms (data sheet, table 66: code runs from the
 * same flash). So the page ahead is erased at start-up, before sampling begins. That is room for
 * 32 to 64 records; the unit writes one at each start and one when a neighbour has restarted.
 * Only if that is used up without any restart is a page erased while sampling: up to 4 samples lost. */
#include <string.h>

#include "board.h"

#define PAGES 4u
#define PAGE_BYTES 2048u
#define SLOT 64u
#define SLOTS (PAGE_BYTES / SLOT)
#define TOTAL (PAGES * SLOTS)
#define MAGIC 0x4E56u
#define IDS 3u

typedef struct {
    uint16_t magic;
    uint8_t id, len;
    uint32_t seq;
    uint8_t data[NVM_MAX];
    uint32_t crc, crc_inverted;
} slot_t;
_Static_assert(sizeof(slot_t) == SLOT, "slot");

static volatile bool ecc_bad, probing;
static uint32_t top_seq;
static uint32_t next_slot;           /* first place to try */
static int32_t newest[IDS];          /* slot of the valid record of each kind, or -1 */

#ifdef HOST_TEST
extern uint8_t nvm_mem[];            /* test/test_nvm.c plays the flash controller */
bool nvm_hw_erase(uint32_t page);
bool nvm_hw_write8(uint32_t at, const uint8_t *p);
bool nvm_hw_ecc(uint32_t at, uint32_t n);
#define BASE nvm_mem
#else
extern uint8_t _nvm_start[];
#define BASE _nvm_start

void nvm_nmi_isr(void)
{
    /* Judge by what was going on, not by the address in ECCR: that field has 17 bits, too few to
     * tell the store at the end of 256 KB from the program (RM0461, 3.8). */
    const uint32_t e = FLASH_ECCR;
    if ((e & FLASH_ECCR_ECCD) == 0 || !probing) {
        sys_restart(CRASH_FLASH_ECC); /* the program itself is damaged */
    }
    FLASH_ECCR = e; /* writing 1 clears */
    ecc_bad = true;
}

static bool flash_do(uint32_t cr)
{
    FLASH_KEYR = 0x45670123u;
    FLASH_KEYR = 0xCDEF89ABu;
    while ((FLASH_SR & (FLASH_SR_BSY | FLASH_SR_PESD)) != 0) {
    }
    FLASH_SR = FLASH_SR_ERRORS | FLASH_SR_EOP;
    FLASH_CR = cr;
    return (FLASH_CR & FLASH_CR_LOCK) == 0;
}

static bool flash_done(void)
{
    while ((FLASH_SR & FLASH_SR_BSY) != 0) {
    }
    const bool ok = (FLASH_SR & FLASH_SR_ERRORS) == 0;
    FLASH_CR = 0;
    FLASH_CR = FLASH_CR_LOCK;
    FLASH_ACR &= ~FLASH_ACR_DCEN; /* old contents may sit in the data cache */
    FLASH_ACR |= FLASH_ACR_DCRST;
    FLASH_ACR &= ~FLASH_ACR_DCRST;
    FLASH_ACR |= FLASH_ACR_DCEN;
    return ok;
}

static bool nvm_hw_erase(uint32_t page)
{
    const uint32_t pnb = ((uint32_t)(uintptr_t)_nvm_start - 0x08000000u) / PAGE_BYTES + page;
    const bool open = flash_do(FLASH_CR_PER | FLASH_CR_PNB(pnb));
    FLASH_CR |= open ? FLASH_CR_STRT : 0;
    return flash_done() && open;
}

static bool nvm_hw_write8(uint32_t at, const uint8_t *p)
{
    uint32_t w[2];
    memcpy(w, p, 8);
    const bool open = flash_do(FLASH_CR_PG);
    if (open) {
        volatile uint32_t *to = (volatile uint32_t *)(uintptr_t)(_nvm_start + at);
        const uint32_t lock = irq_lock(); /* the two halves belong together */
        to[0] = w[0];
        to[1] = w[1];
        irq_unlock(lock);
    }
    return flash_done() && open;
}

static bool nvm_hw_ecc(uint32_t at, uint32_t n)
{
    ecc_bad = false;
    probing = true;
    __asm volatile("dsb");
    for (uint32_t i = 0; i < n; i += 8u) {
        (void)*(volatile uint32_t *)(uintptr_t)(_nvm_start + at + i);
    }
    __asm volatile("dsb");
    probing = false;
    return ecc_bad;
}
#endif

static uint32_t crc32(const uint8_t *p, size_t n)
{
    uint32_t c = 0xFFFFFFFFu;
    while (n-- > 0) {
        c ^= *p++;
        for (int i = 0; i < 8; i++) {
            c = (c >> 1) ^ (0xEDB88320u & (0u - (c & 1u)));
        }
    }
    return ~c;
}

static bool read_slot(uint32_t i, slot_t *s)
{
    if (nvm_hw_ecc(i * SLOT, SLOT)) {
        return false;
    }
    memcpy(s, BASE + i * SLOT, sizeof *s);
    return s->magic == MAGIC && s->id < IDS && s->len <= NVM_MAX &&
           s->crc == crc32((const uint8_t *)s, offsetof(slot_t, crc)) && s->crc_inverted == ~s->crc;
}

static bool blank(uint32_t i, uint32_t n)
{
    if (nvm_hw_ecc(i * SLOT, n * SLOT)) {
        return false;
    }
    for (uint32_t k = 0; k < n * SLOT; k++) {
        if (BASE[i * SLOT + k] != 0xFFu) {
            return false;
        }
    }
    return true;
}

static bool put_at(uint32_t i, uint8_t id, const void *buf, size_t n)
{
    slot_t s = { .magic = MAGIC, .id = id, .len = (uint8_t)n, .seq = top_seq + 1u }, back;
    memcpy(s.data, buf, n);
    s.crc = crc32((const uint8_t *)&s, offsetof(slot_t, crc));
    s.crc_inverted = ~s.crc;
    for (uint32_t k = 0; k < SLOT; k += 8u) {
        if (!nvm_hw_write8(i * SLOT + k, (const uint8_t *)&s + k)) {
            return false;
        }
    }
    if (!read_slot(i, &back) || back.seq != s.seq) {
        return false;
    }
    top_seq = s.seq;
    newest[id] = (int32_t)i;
    return true;
}

/* A free slot at or after next_slot; the page after the current one is blank by rule. */
static bool append(uint8_t id, const void *buf, size_t n)
{
    for (uint32_t k = 0; k < 2u * SLOTS; k++) {
        const uint32_t i = next_slot;
        next_slot = (next_slot + 1u) % TOTAL;
        if (blank(i, 1) && put_at(i, id, buf, n)) {
            return true;
        }
    }
    return false;
}

/* Keep the rule: nothing worth keeping, and nothing else, in the page after the current one. */
static void clear_ahead(void)
{
    for (int turn = 0; turn < 2; turn++) { /* moving records may enter the next page */
        const uint32_t ahead = (next_slot / SLOTS + 1u) % PAGES;
        if (blank(ahead * SLOTS, SLOTS)) {
            return;
        }
        for (uint8_t id = 0; id < IDS; id++) {
            slot_t s;
            if (newest[id] >= 0 && (uint32_t)newest[id] / SLOTS == ahead &&
                read_slot((uint32_t)newest[id], &s) && !append(id, s.data, s.len)) {
                return; /* better a full store than a lost record */
            }
        }
        (void)nvm_hw_erase(ahead);
    }
}

void nvm_init(void)
{
    bool any = false;
    top_seq = 0;
    next_slot = 0;
    for (uint32_t id = 0; id < IDS; id++) {
        newest[id] = -1;
    }
    uint32_t seq_of[IDS] = { 0 };
    for (uint32_t i = 0; i < TOTAL; i++) {
        slot_t s;
        if (!read_slot(i, &s)) {
            continue;
        }
        if (newest[s.id] < 0 || s.seq > seq_of[s.id]) {
            newest[s.id] = (int32_t)i;
            seq_of[s.id] = s.seq;
        }
        if (!any || s.seq > top_seq) {
            any = true;
            top_seq = s.seq;
            next_slot = (i + 1u) % TOTAL;
        }
    }
    if (!any && !blank(0, SLOTS)) {
        (void)nvm_hw_erase(0);
    }
    clear_ahead();
}

bool nvm_get(uint8_t id, void *buf, size_t n)
{
    slot_t s;
    if (id >= IDS || newest[id] < 0 || !read_slot((uint32_t)newest[id], &s) || s.len != n) {
        return false;
    }
    memcpy(buf, s.data, n);
    return true;
}

bool nvm_put(uint8_t id, const void *buf, size_t n)
{
    slot_t s;
    if (id >= IDS || n > NVM_MAX) {
        return false;
    }
    if (nvm_get(id, s.data, n) && memcmp(s.data, buf, n) == 0) {
        return true; /* nothing new */
    }
    const uint32_t page = next_slot / SLOTS;
    const bool ok = append(id, buf, n);
    if (next_slot / SLOTS != page) {
        clear_ahead();
    }
    return ok;
}
