/* A small text console on the service port. */
#include <stdarg.h>
#include <string.h>

#include "board.h"
#include "sn_node.h"

extern sn_node_t node;
void port_selftest(void);
uint32_t port_flash_next(void);
bool port_radar_overload(void);

#define LINE 80u
static char line[LINE + 1u];
static uint8_t n_line;
static uint32_t dump_at, dump_left;
static bool listening;
static bool siren_test;
static uint32_t siren_ms;
static settings_t edit;
static bool editing;

/* ---- output ---- */

void out(const char *f, ...)
{
    char text[200];
    size_t n = 0;
    va_list a;
    va_start(a, f);
    for (; *f != 0 && n < sizeof text - 12u; f++) {
        if (*f != '%') {
            text[n++] = *f;
            continue;
        }
        f++;
        const char pad = *f == '0' ? '0' : ' ';
        unsigned width = 0;
        while (*f >= '0' && *f <= '9') {
            width = width * 10u + (unsigned)(*f++ - '0');
        }
        width = width > 11u ? 11u : width;
        if (*f == 's') {
            for (const char *s = va_arg(a, const char *); *s != 0 && n < sizeof text - 1u; s++) {
                text[n++] = *s;
            }
            continue;
        }
        if (*f == 'c') {
            text[n++] = (char)va_arg(a, int);
            continue;
        }
        uint32_t v = va_arg(a, uint32_t);
        const uint32_t base = *f == 'x' ? 16u : 10u;
        if (*f == 'd' && (int32_t)v < 0) {
            text[n++] = '-';
            v = 0u - v;
        }
        char digit[12];
        unsigned k = 0;
        do {
            digit[k++] = "0123456789abcdef"[v % base];
            v /= base;
        } while (v != 0);
        while (k < width) {
            digit[k++] = pad;
        }
        while (k > 0) {
            text[n++] = digit[--k];
        }
    }
    va_end(a);
    console_put(text, n);
}

static void hex(const uint8_t *p, size_t n)
{
    char t[64];
    while (n > 0) {
        size_t k = 0;
        for (; k < sizeof t && n > 0; n--, p++) {
            t[k++] = "0123456789abcdef"[*p >> 4];
            t[k++] = "0123456789abcdef"[*p & 15u];
        }
        console_put(t, k);
    }
}

/* ---- status ---- */

static void reset_reason(void)
{
    static const struct { uint32_t bit; const char *text; } why[] = {
        { RCC_CSR_IWDGRSTF, "watchdog" }, { RCC_CSR_WWDGRSTF, "window watchdog" },
        { RCC_CSR_LPWRRSTF, "low-power fault" }, { RCC_CSR_SFTRSTF, "software" },
        { RCC_CSR_BORRSTF, "power" }, { RCC_CSR_OBLRSTF, "option bytes" }, { RCC_CSR_PINRSTF, "reset pin" }
    };
    const uint32_t f = sys_reset_flags();
    const char *text = "unknown";
    for (size_t i = 0; i < sizeof why / sizeof why[0]; i++) {
        if ((f & why[i].bit) != 0) {
            text = why[i].text;
            break;
        }
    }
    out("last reset: %s", text);
    const crash_note_t *c = sys_crash();
    if (c->magic != 0) {
        static const char *const crash[] = { "-", "processor fault", "unexpected interrupt", "main ended",
                                             "program flash damaged", "by command" };
        out(", %s at %08x, cfsr %08x", c->why < 6u ? crash[c->why] : "?", c->pc, c->cfsr);
    }
    out("\r\n");
}

static void notices(void)
{
    if (settings_key_is_example(&settings)) {
        out("*** WARNING: this unit uses the PUBLIC EXAMPLE KEY. Anybody can forge its messages. ***\r\n"
            "*** Set your own: key <32 hex digits>, then save. ***\r\n");
    }
    if (settings.set == 0) {
        out("*** No settings stored: unit 1 of network 1 is only a guess. ***\r\n");
    }
    if (!sys_has_crystal()) {
        out("*** The 32 kHz crystal does not run: times may be wrong by several per cent. ***\r\n");
    }
}

void console_banner(void)
{
    out("\r\nriver unit %u.%u, network %u, unit %u, start no. %u\r\n", (uint32_t)SN_FW_MAJOR, (uint32_t)SN_FW_MINOR,
        (uint32_t)settings.net, (uint32_t)settings.unit, (uint32_t)node.link.nvm.boot);
    reset_reason();
    notices();
    out("type help\r\n");
}

static void status(void)
{
    static const struct { uint8_t bit; const char *text; } fault[] = {
        { SN_FAULT_ADC, " converter" }, { SN_FAULT_GEO_OPEN, " geophone-open" }, { SN_FAULT_GEO_SHORT, " geophone-short" },
        { SN_FAULT_GEO_STUCK, " geophone-stuck" }, { SN_FAULT_GEO_NOISY, " geophone-noisy" },
        { SN_FAULT_RADAR_SILENT, " radar-silent" }, { SN_FAULT_RADAR_ECHO, " radar-no-echo" }, { SN_FAULT_FLASH, " flash" }
    };
    const xf_stat_t *x = xf_stat();
    const radio_stat_t *r = radio_stat();
    out("unit %u net %u start %u up %u s\r\n", (uint32_t)settings.unit, (uint32_t)settings.net,
        (uint32_t)node.link.nvm.boot, sys_millis() / 1000u);
    reset_reason();
    out("faults:");
    for (size_t i = 0; i < sizeof fault / sizeof fault[0]; i++) {
        if ((node.faults & fault[i].bit) != 0) {
            out("%s", fault[i].text);
        }
    }
    out(node.faults == 0 ? " none\r\n" : "\r\n");
    out("samples %u lost %u, shaking %u nm/s, background %u nm/s\r\n", node.samples, bus_samples_lost(),
        node.seis.rms_nm, sn_seis_background_nm(&node.seis));
    out("coil %u ohm, swing %u.%u mV\r\n", (uint32_t)node.coil_ohm, (uint32_t)node.ring_dmv / 10u,
        (uint32_t)node.ring_dmv % 10u);
    out("radar %s, distance %d mm%s\r\n", node.radar_on ? "on" : "off", node.level.distance_mm,
        port_radar_overload() ? ", SUPPLY OVERLOAD" : "");
    out("battery %u mV, supply %u mV, processor %d C\r\n", (uint32_t)analog_battery_mv(),
        (uint32_t)analog_supply_mv(), (int32_t)analog_temp_c());
    out("charger %s%s\r\n", pin_read(PIN_CHG_STAT1) ? "ok" : "FAULT",
        pin_read(PIN_CHG_OFF) ? ", switched off" : "");
    out("radio: %u Hz, %d dBm, sent %u, received %u, bad %u, searches %u, woken %u, restarts %u, errors %x\r\n",
        settings.freq_hz, (int32_t)settings.power_dbm, r->sent, r->received, r->bad_crc, r->sniffs, r->wakes,
        r->restarts, (uint32_t)r->errors);
    out("flash: %s, next page %u, written %u, bad %u, dropped %u%s\r\n", x->present ? "ok" : "MISSING",
        port_flash_next(), x->written, x->failed, x->dropped, x->erasing_all ? ", erasing" : "");
    out("state %u, siren %s, stack free %u, core %u Hz\r\n", (uint32_t)node.net.state,
        pin_read(PIN_SIREN_ON) ? "ON" : "off", sys_stack_free(), sys_core_hz());
    notices();
}

static void show(const settings_t *s)
{
    out("net %u unit %u radar %s freq %u power %d units %u pos", (uint32_t)s->net, (uint32_t)s->unit,
        s->radar == SN_RADAR_LD2413 ? "ld2413" : "sen0676", s->freq_hz, (int32_t)s->power_dbm, (uint32_t)s->n_units);
    for (uint32_t i = 0; i < s->n_units; i++) {
        out(" %u", (uint32_t)s->pos_m[i]);
    }
    out(" key %s\r\n", settings_key_is_example(s) ? "EXAMPLE" : "own (not shown)");
}

/* ---- input ---- */

static const char *word(char **p) /* cuts the next word off */
{
    while (**p == ' ') {
        (*p)++;
    }
    const char *w = *p;
    while (**p != 0 && **p != ' ') {
        (*p)++;
    }
    if (**p != 0) {
        *(*p)++ = 0;
    }
    return w;
}

static bool number(const char *w, uint32_t lo, uint32_t hi, uint32_t *v)
{
    uint32_t x = 0;
    if (*w == 0) {
        return false;
    }
    for (; *w != 0; w++) {
        if (*w < '0' || *w > '9' || x > 429496728u) {
            return false;
        }
        x = x * 10u + (uint32_t)(*w - '0');
    }
    *v = x;
    return x >= lo && x <= hi;
}

static int nibble(char c)
{
    return c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : c >= 'A' && c <= 'F' ? c - 'A' + 10 : -1;
}

static bool key_from(const char *w, uint8_t key[16])
{
    if (strlen(w) != 32u) {
        return false;
    }
    for (int i = 0; i < 16; i++) {
        const int a = nibble(w[2 * i]), b = nibble(w[2 * i + 1]);
        if (a < 0 || b < 0) {
            return false;
        }
        key[i] = (uint8_t)(a << 4 | b);
    }
    return true;
}

static bool change(const char *cmd, char *rest) /* true: cmd is a setting and its value is good */
{
    uint32_t v;
    settings_t s = edit;
    const char *w = word(&rest);
    if (strcmp(cmd, "unit") == 0 && number(w, 1, 8, &v)) {
        s.unit = (uint8_t)v;
    } else if (strcmp(cmd, "net") == 0 && number(w, 0, 255, &v)) {
        s.net = (uint8_t)v;
    } else if (strcmp(cmd, "freq") == 0 && number(w, 865100000u, 867900000u, &v)) { /* the whole signal inside the band */
        s.freq_hz = v;
    } else if (strcmp(cmd, "power") == 0 && number(w, 0, 22, &v)) {
        s.power_dbm = (int8_t)v;
    } else if (strcmp(cmd, "key") == 0 && key_from(w, s.key)) {
    } else if (strcmp(cmd, "radar") == 0 && (strcmp(w, "ld2413") == 0 || strcmp(w, "sen0676") == 0)) {
        s.radar = w[0] == 'l' ? SN_RADAR_LD2413 : SN_RADAR_SEN0676;
    } else if (strcmp(cmd, "pos") == 0) {
        uint8_t n = 0;
        for (; *w != 0; w = word(&rest)) {
            if (n >= 8u || !number(w, 0, 65535, &v) || (n > 0 && v <= s.pos_m[n - 1u])) {
                return false;
            }
            s.pos_m[n++] = (uint16_t)v;
        }
        if (n < 1u) {
            return false;
        }
        s.n_units = n;
    } else {
        return false;
    }
    edit = s;
    return true;
}

static void run(char *text)
{
    static const char *const names[] = { "unit", "net", "freq", "power", "key", "radar", "pos" };
    char *rest = text;
    const char *cmd = word(&rest);
    uint32_t a, b;
    if (!editing) {
        edit = settings;
    }
    if (*cmd == 0) {
        return;
    }
    if (strcmp(cmd, "status") == 0) {
        status();
    } else if (strcmp(cmd, "show") == 0) {
        show(&settings);
        if (editing) {
            out("not saved yet: ");
            show(&edit);
        }
    } else if (strcmp(cmd, "save") == 0) {
        edit.set = 1;
        if (nvm_put(NVM_ID_SETTINGS, &edit, sizeof edit)) {
            out("saved, restarting\r\n");
            sys_delay_us(5000);
            sys_restart(RESTART_USER);
        }
        out("could not save\r\n");
    } else if (strcmp(cmd, "counter") == 0) { /* a new board must not start below the old one's number */
        sn_nvm_t link = node.link.nvm;
        if (number(word(&rest), 1, 65000, &a)) {
            link.boot = (uint16_t)(a - 1u); /* the restart adds one */
            if (nvm_put(NVM_ID_LINK, &link, sizeof link)) {
                sys_restart(RESTART_USER);
            }
        }
        out("counter <1-65000>\r\n");
    } else if (strcmp(cmd, "restart") == 0) {
        sys_restart(RESTART_USER);
    } else if (strcmp(cmd, "test") == 0) {
        port_selftest();
        out("self test started, see status in 10 s\r\n");
    } else if (strcmp(cmd, "siren") == 0) {
        if (strcmp(word(&rest), "test") == 0) {
            siren_test = true;
            siren_ms = sys_millis();
            pin_write(PIN_SIREN_ON, true);
            out("siren contact closed for 2 s\r\n");
        } else {
            out("this sounds the siren for 2 s: siren test\r\n");
        }
    } else if (strcmp(cmd, "listen") == 0) {
        listening = strcmp(word(&rest), "off") != 0;
        radio_mode(listening ? SN_RX_CONTINUOUS : node.rx_mode);
        out(listening ? "printing every frame heard; listen off ends it\r\n" : "ok\r\n");
    } else if (strcmp(cmd, "dump") == 0) {
        const char *first = word(&rest), *count = word(&rest);
        if (strcmp(first, "stop") == 0) {
            dump_left = 0;
        } else if (number(first, 0, XF_PAGES - 1u, &a) && number(count, 1, XF_PAGES, &b)) {
            dump_at = a;
            dump_left = b;
        } else {
            out("dump <first page> <number of pages>, or dump stop\r\n");
        }
    } else if (strcmp(cmd, "erase") == 0) {
        if (strcmp(word(&rest), "all-recordings") == 0) {
            xf_erase_all();
            out("erasing, up to 200 s; nothing is recorded meanwhile\r\n");
        } else {
            out("to delete every recording type: erase all-recordings\r\n");
        }
    } else if (strcmp(cmd, "help") == 0) {
        out("status | show | test | restart | listen on/off | siren test\r\n"
            "dump <first page> <count> | dump stop | erase all-recordings\r\n"
            "settings: unit 1-8 | net 0-255 | key <32 hex> | pos <m> <m> ...\r\n");
        out("  freq <Hz> | power 0-22 (dBm) | radar ld2413/sen0676, then save\r\n"
            "counter <n>: next start number, for a new board in an old place\r\n");
    } else {
        for (size_t i = 0; i < sizeof names / sizeof names[0]; i++) {
            if (strcmp(cmd, names[i]) == 0) {
                if (change(cmd, rest)) {
                    editing = true;
                    out("ok, not saved yet\r\n");
                } else {
                    out("bad value\r\n");
                }
                return;
            }
        }
        out("unknown, type help\r\n");
    }
}

/* ---- dump: "P <page> <512 hex digits> <check sum>" ---- */

static uint16_t crc16(const uint8_t *p, size_t n) /* CCITT, start FFFF */
{
    uint16_t c = 0xFFFFu;
    while (n-- > 0) {
        c ^= (uint16_t)(*p++ << 8);
        for (int i = 0; i < 8; i++) {
            c = (uint16_t)((c & 0x8000u) != 0 ? ((uint32_t)c << 1) ^ 0x1021u : (uint32_t)c << 1);
        }
    }
    return c;
}

static void dump_step(void)
{
    uint8_t page[256];
    if (console_room() < 560u || !xf_ready()) {
        return;
    }
    xf_read(dump_at, page);
    out("P %05x ", dump_at);
    hex(page, sizeof page);
    out(" %04x\r\n", (uint32_t)crc16(page, sizeof page));
    dump_at = (dump_at + 1u) % XF_PAGES;
    if (--dump_left == 0) {
        out("END\r\n");
    }
}

void console_poll(void)
{
    uint8_t b;
    if (siren_test && sys_millis() - siren_ms >= 2000u) {
        siren_test = false;
        pin_write(PIN_SIREN_ON, node.told_state == SN_ALARM); /* a real alarm goes on */
    }
    while (console_byte(&b)) {
        if (b == '\r' || b == '\n') {
            line[n_line] = 0;
            if (n_line > 0) {
                out("\r\n");
                run(line);
                memset(line, 0, sizeof line); /* may have held a key */
            }
            n_line = 0;
            out("> ");
        } else if ((b == 8u || b == 127u) && n_line > 0) {
            n_line--;
        } else if (b >= 32u && b < 127u && n_line < LINE) {
            line[n_line++] = (char)b;
        }
    }
    if (dump_left > 0) {
        dump_step();
    }
}

bool console_busy(void) { return dump_left > 0; }
bool console_listening(void) { return listening; }

void console_frame(const radio_frame_t *f)
{
    if (listening) {
        out("RX %d dBm %d dB ", (int32_t)f->rssi_dbm, (int32_t)f->snr_db);
        hex(f->data, f->len);
        out("\r\n");
    }
}
