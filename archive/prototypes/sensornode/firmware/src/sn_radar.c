#include "sn_radar.h"

#include <string.h>

static uint16_t modbus_crc(const uint8_t *p, size_t n)
{
    uint16_t c = 0xffff;
    while (n-- > 0) {
        c ^= *p++;
        for (int i = 0; i < 8; i++) {
            c = (uint16_t)((c & 1u) ? (c >> 1) ^ 0xA001u : c >> 1);
        }
    }
    return c;
}

/* IEEE 754 single, little endian, to a whole number. -1 if negative, NaN or huge. */
static int32_t float_to_int(const uint8_t b[4])
{
    uint32_t v = (uint32_t)b[0] | ((uint32_t)b[1] << 8) | ((uint32_t)b[2] << 16) | ((uint32_t)b[3] << 24);
    int exp = (int)((v >> 23) & 0xffu) - 127;
    uint32_t man = (v & 0x7fffffu) | 0x800000u;
    if (v == 0) {
        return 0;
    }
    if ((v >> 31) != 0 || exp > 22) {
        return -1;
    }
    return exp < 0 ? 0 : (int32_t)(man >> (23 - exp));
}

void sn_radar_init(sn_radar_parser_t *p, sn_radar_kind_t kind)
{
    memset(p, 0, sizeof *p);
    p->kind = kind;
}

static void drop_first(sn_radar_parser_t *p)
{
    memmove(p->buf, p->buf + 1, (size_t)--p->n);
}

/* F4 F3 F2 F1 | 04 00 | float32 mm | F8 F7 F6 F5   (HLK-LD2413 user manual, table 5-5) */
static bool ld2413(sn_radar_parser_t *p, int32_t *mm)
{
    static const uint8_t head[6] = { 0xF4, 0xF3, 0xF2, 0xF1, 0x04, 0x00 };
    static const uint8_t tail[4] = { 0xF8, 0xF7, 0xF6, 0xF5 };
    while (p->n > 0 && memcmp(p->buf, head, p->n < 6 ? p->n : 6) != 0) {
        drop_first(p);
    }
    if (p->n < 14) {
        return false;
    }
    bool ok = memcmp(p->buf + 10, tail, 4) == 0;
    if (!ok) {
        drop_first(p);
        return false;
    }
    *mm = float_to_int(p->buf + 6);
    p->n = 0;
    return *mm >= 0;
}

/* 01 03 02 | big endian mm | CRC   (reply to a read of register 1, "empty height") */
static bool sen0676(sn_radar_parser_t *p, int32_t *mm)
{
    static const uint8_t head[3] = { 0x01, 0x03, 0x02 };
    while (p->n > 0 && memcmp(p->buf, head, p->n < 3 ? p->n : 3) != 0) {
        drop_first(p);
    }
    if (p->n < 7) {
        return false;
    }
    uint16_t crc = modbus_crc(p->buf, 5);
    if (p->buf[5] != (crc & 0xffu) || p->buf[6] != (crc >> 8)) {
        drop_first(p);
        return false;
    }
    *mm = ((int32_t)p->buf[3] << 8) | p->buf[4];
    p->n = 0;
    return true;
}

bool sn_radar_push(sn_radar_parser_t *p, uint8_t byte, int32_t *mm)
{
    if (p->n >= sizeof p->buf) {
        drop_first(p);
    }
    p->buf[p->n++] = byte;
    return p->kind == SN_RADAR_LD2413 ? ld2413(p, mm) : sen0676(p, mm);
}

size_t sn_radar_request(sn_radar_kind_t kind, uint8_t out[8])
{
    if (kind == SN_RADAR_LD2413) {
        return 0;
    }
    const uint8_t q[6] = { 0x01, 0x03, 0x00, 0x01, 0x00, 0x01 };
    uint16_t crc = modbus_crc(q, 6);
    memcpy(out, q, 6);
    out[6] = (uint8_t)(crc & 0xffu);
    out[7] = (uint8_t)(crc >> 8);
    return 8;
}

int32_t sn_radar_max_mm(sn_radar_kind_t kind)
{
    return kind == SN_RADAR_LD2413 ? 10500 : 40000;
}
