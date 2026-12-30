/* The gateway as a program on a PC: the same core as on the box, with simulated parts around it.
 *
 *   gateway SETTINGS FLASH_FILE BASE_PORT
 *
 * UDP on this computer only:
 *   BASE_PORT          radio frames come in (28 bytes)
 *   BASE_PORT + 1..4   links 1 to 4 come in; what goes out is sent to BASE_PORT + 11..14
 *   BASE_PORT + 9      frames that the box transmits go there
 * Flash memory is a file with the rules of NOR flash. Signals: SIGUSR1 is the button on the box. */
#define _GNU_SOURCE
#include <arpa/inet.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/random.h>
#include <time.h>
#include <unistd.h>

#include "gw_core.h"

#define SECTORS 128u
#define START_MS 1500u /* a pretend modem is ready so long after it is switched on */

static uint8_t *flash;
static int sock[1 + GW_LINKS], base_port;
static uint64_t on_at[GW_LINKS];
static bool on[GW_LINKS];
static volatile sig_atomic_t button, stop;
static gw_t gateway;

static uint64_t millis(void *c)
{
    struct timespec t;
    (void)c;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)t.tv_sec * 1000u + (uint64_t)t.tv_nsec / 1000000u;
}
static bool clock_get(void *c, uint32_t *t) { (void)c; *t = (uint32_t)time(NULL); return true; }
static void clock_set(void *c, uint32_t t) { (void)c; (void)t; }
static uint32_t random32(void *c) { uint32_t v = 1; (void)c; (void)!getrandom(&v, sizeof v, 0); return v; }
static uint16_t battery(void *c) { (void)c; return 13100; }
static int8_t temperature(void *c) { (void)c; return 20; }
static void siren(void *c, bool ring)
{
    static int was = -1;
    (void)c;
    if (was != ring) {
        printf("%ld SIREN %s\n", (long)time(NULL), ring ? "ON" : "off");
        fflush(stdout);
    }
    was = ring;
}
static bool f_read(void *c, uint32_t a, void *b, size_t n) { (void)c; memcpy(b, flash + a, n); return true; }
static bool f_program(void *c, uint32_t a, const void *b, size_t n)
{
    (void)c;
    for (size_t i = 0; i < n; i++) {
        flash[a + i] &= ((const uint8_t *)b)[i];
    }
    return true;
}
static bool f_erase(void *c, uint32_t s) { (void)c; memset(flash + s * GW_SECTOR, 0xFF, GW_SECTOR); return true; }

static void out(int port, const uint8_t *b, size_t n)
{
    struct sockaddr_in to = { .sin_family = AF_INET, .sin_port = htons((uint16_t)port), .sin_addr.s_addr = htonl(INADDR_LOOPBACK) };
    (void)!sendto(sock[0], b, n, 0, (struct sockaddr *)&to, sizeof to);
}
static uint32_t air(void *c, size_t n, bool w) { (void)c; (void)n; return w ? 1295 : 226; }
static bool busy(void *c) { (void)c; return false; }
static bool radio_send(void *c, const uint8_t *b, size_t n, bool w) { (void)c; (void)w; out(base_port + 9, b, n); return true; }
static void link_power(void *c, int l, bool v) { on[l] = v; on_at[l] = millis(c); }
static gw_link_state_t link_state(void *c, int l) { return !on[l] ? GW_LS_OFF : millis(c) - on_at[l] < START_MS ? GW_LS_STARTING : GW_LS_READY; }
static bool link_send(void *c, int l, const uint8_t *b, size_t n) { (void)c; out(base_port + 11 + l, b, n); return true; }

static void on_signal(int s) { if (s == SIGUSR1) { button = 1; } else { stop = 1; } }

static int listen_on(int port)
{
    const int s = socket(AF_INET, SOCK_DGRAM, 0);
    struct sockaddr_in me = { .sin_family = AF_INET, .sin_port = htons((uint16_t)port), .sin_addr.s_addr = htonl(INADDR_LOOPBACK) };
    if (s < 0 || bind(s, (struct sockaddr *)&me, sizeof me) != 0) {
        perror("socket");
        exit(1);
    }
    return s;
}

int main(int argc, char **argv)
{
    static char text[16384];
    gw_cfg_t cfg;
    if (argc != 4) {
        fprintf(stderr, "usage: gateway SETTINGS FLASH_FILE BASE_PORT\n");
        return 2;
    }
    FILE *f = fopen(argv[1], "r");
    const size_t n = f != NULL ? fread(text, 1, sizeof text, f) : 0;
    if (f == NULL || n == sizeof text) {
        fprintf(stderr, "cannot read %s\n", argv[1]);
        return 1;
    }
    fclose(f);
    gw_cfg_default(&cfg);
    const int bad = gw_cfg_parse(&cfg, text, n);
    const char *problem = bad == 0 ? gw_cfg_problem(&cfg) : "this line is wrong";
    if (problem != NULL) {
        fprintf(stderr, "%s line %d: %s\n", argv[1], bad, problem);
        return 1;
    }
    const int fd = open(argv[2], O_RDWR | O_CREAT, 0600);
    const off_t had = fd >= 0 ? lseek(fd, 0, SEEK_END) : -1;
    if (had < 0 || (had != 0 && had != (off_t)(SECTORS * GW_SECTOR)) || ftruncate(fd, SECTORS * GW_SECTOR) != 0 ||
        (flash = mmap(NULL, SECTORS * GW_SECTOR, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0)) == MAP_FAILED) {
        fprintf(stderr, "cannot use %s as flash memory\n", argv[2]);
        return 1;
    }
    if (had == 0) {
        memset(flash, 0xFF, SECTORS * GW_SECTOR);
    }
    base_port = atoi(argv[3]);
    struct pollfd p[1 + GW_LINKS];
    for (int i = 0; i <= GW_LINKS; i++) {
        sock[i] = listen_on(base_port + i);
        p[i] = (struct pollfd){ .fd = sock[i], .events = POLLIN };
    }
    signal(SIGUSR1, on_signal);
    signal(SIGTERM, on_signal);
    signal(SIGINT, on_signal);
    const gw_hal_t hal = { .millis = millis, .clock_get = clock_get, .clock_set = clock_set, .random32 = random32,
        .battery_mv = battery, .temp_c = temperature, .siren = siren, .flash_sectors = SECTORS, .flash_read = f_read,
        .flash_program = f_program, .flash_erase = f_erase, .radio_airtime_ms = air, .radio_busy = busy,
        .radio_send = radio_send, .link_power = link_power, .link_state = link_state, .link_send = link_send };
    if (!gw_init(&gateway, &cfg, &hal)) {
        return 1;
    }
    gw_on_time(&gateway, (uint32_t)time(NULL));
    printf("%ld gateway %u started, %u items waiting\n", (long)time(NULL), cfg.gateway, gateway.n_pend);
    fflush(stdout);
    uint64_t told = millis(NULL);
    while (!stop) {
        if (poll(p, 1 + GW_LINKS, 20) > 0) {
            for (int i = 0; i <= GW_LINKS; i++) {
                uint8_t b[2048];
                const ssize_t k = (p[i].revents & POLLIN) != 0 ? recv(sock[i], b, sizeof b, 0) : -1;
                if (k > 0 && i == 0) {
                    gw_on_radio(&gateway, b, (int)k);
                } else if (k > 0) {
                    gw_on_packet(&gateway, i - 1, b, (size_t)k);
                }
            }
        }
        if (button) {
            button = 0;
            gw_button(&gateway);
        }
        if (millis(NULL) - told > 3600000u) {
            told = millis(NULL);
            gw_on_time(&gateway, (uint32_t)time(NULL));
        }
        gw_poll(&gateway);
    }
    return 0;
}
