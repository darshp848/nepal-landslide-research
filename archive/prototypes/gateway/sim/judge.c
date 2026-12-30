/* The judged runs. Each prints lines that tools/summary.py adds up.
 *   judge alarms SEED N [LOG]   N worlds with 50 alarms each
 *   judge cuts PART PARTS       the power fails at every byte written, in turn
 *   judge paced SEED N          the same as alarms, with a stranger who knows how the box thinks
 *   judge days SEED N DAYS      long runs; memory of the process on standard output
 *   judge dead SEED N           N units die */
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

#include "world.h"

static long rss_kb(void)
{
    long pages = 0, all = 0;
    FILE *f = fopen("/proc/self/statm", "r");
    if (f == NULL || fscanf(f, "%ld %ld", &all, &pages) != 2) {
        pages = 0;
    }
    if (f != NULL) {
        fclose(f);
    }
    return pages * (sysconf(_SC_PAGESIZE) / 1024);
}

static void add_event(world_t *w, double at, bool both, bool drill)
{
    if (w->n_ev == W_EVENTS) {
        abort();
    }
    w->ev[w->n_ev++] = (event_t){ .t0 = -1, .got = -1, .start = at, .both = both, .drill = drill,
        .first = uni(&w->rng) < 0.5 ? 1 : 2, .lasts = 180.0 + 540.0 * uni(&w->rng) };
}

static void sums(const world_t *w)
{
    long lost = 0, stored = 0;
    uint32_t wear = 0;
    for (uint32_t i = 1; i < W_IDS; i++) {
        stored += (w->seen[i] & 2u) != 0;
        lost += w->seen[i] == 2u;
    }
    for (int i = 0; i < W_SECTORS_MAX; i++) {
        wear = w->wear[i] > wear ? w->wear[i] : wear;
    }
    printf("W stored=%ld lost=%ld items=%ld doubles=%ld renamed=%ld bad_lines=%ld bad_packets=%ld cuts=%d "
           "siren_starts=%ld siren_wrong=%ld siren_late=%ld siren_due=%ld resumed=%ld forged=%ld replayed=%ld damaged=%ld "
           "frames=%ld false_silent=%ld silent=%ld wear=%u core_lost=%u flash_fails=%u hours=%.0f calls=%ld quick=%ld slow10=%ld on_worst=%.1f never=%ld too_long=%ld copies=%u",
           stored, lost, w->items, w->doubles, w->renamed, w->bad_lines, w->bad_packets, w->n_cuts, w->siren_starts,
           w->siren_wrong, w->siren_late, w->siren_due, w->resumed, w->forged_sent, w->replayed_sent, w->damaged_sent,
           w->frames_in, w->false_silent, w->silent_reports, wear, w->g->lost, w->g->flash_fails, w->t / 3600.0, w->on_calls, w->on_quick, w->on_slow10, w->on_worst, w->on_never, w->too_long, w->g->store.copies);
    for (int l = 0; l < GW_LINKS; l++) {
        printf(" bytes%d=%ld packets%d=%ld", l + 1, w->link_bytes[l], l + 1, w->link_packets[l]);
    }
    printf("\n");
}

static void alarms(uint64_t seed, FILE *log, bool paced)
{
    gw_cfg_t cfg;
    const int set = (int)(seed % W_SETS), rule = 1 + (int)(seed / W_SETS % 3u);
    world_cfg(&cfg, set, rule);
    world_t *w = world_new(seed, &cfg, 128);
    w->log = log;
    w->paced = paced;
    w->sinks = uni(&w->rng) < BATTERY_LOW;
    double t = 1800.0;
    for (int i = 0; i < ALARMS_PER_WORLD; i++) {
        add_event(w, t, uni(&w->rng) < 0.7, false);
        t += ALARM_GAP_MIN_S + (ALARM_GAP_MAX_S - ALARM_GAP_MIN_S) * uni(&w->rng);
        if (i % 12 == 5) {
            add_event(w, t, true, true);
            t += 1200.0;
        }
    }
    w->end = t + CALM_END_S;
    world_plan_outages(w, w->end - CALM_END_S);
    w->cut_at = 1e17 + 1e16; /* plan the first cut when the power comes on */
    world_run(w, w->end);
    for (int i = 0; i < w->n_ev; i++) {
        const event_t *e = &w->ev[i];
        if (e->drill) {
            continue;
        }
        unsigned mask;
        const int up = world_links_up(w, e->t0, e->t0 + 60.0, &mask);
        printf("A seed=%lu set=%d rule=%d t0=%.1f delay=%.1f up=%d mask=%u powered=%d heard=%d\n", (unsigned long)seed, set, rule,
               e->t0, e->got < 0 ? -1.0 : e->got - e->t0, up, mask, world_powered(w, e->t0, e->t0 + 60.0), e->heard);
    }
    sums(w);
    world_free(w);
}

/* A short scene on a small flash whose links are away at first, so that items pile up and the
 * journal has to move them. */
static world_t *scene(uint64_t seed)
{
    gw_cfg_t cfg;
    world_cfg(&cfg, 1, GW_RULE_TWO_STATIONS);
    cfg.siren_s = 120;
    world_t *w = world_new(seed, &cfg, 8);
    w->flaky = false;
    w->links_perfect = w->radio_perfect = true;
    w->stranger = true;
    w->m[0].out[0] = w->m[1].out[0] = (outage_t){ 0, 2600.0, false };
    w->m[0].n_out = w->m[1].n_out = 1;
    add_event(w, 20.0, true, false);
    add_event(w, 1800.0, true, false);
    w->ev[0].lasts = 200.0;
    w->ev[1].lasts = 100.0;
    return w;
}

static void cuts(long part, long parts)
{
    world_t *w = scene(7);
    world_run(w, 4000.0);
    const long n = w->writes;
    printf("C base writes=%ld items=%ld erases=%u copies=%u\n", n, w->items, w->g->store.erases, w->g->store.copies);
    if (w->g->store.copies == 0) {
        printf("C fail the scene never makes the journal move an item\n");
    }
    world_free(w);
    for (long k = part; k < n; k += parts) {
        w = scene(7);
        w->budget = k;
        /* half of the time a second cut follows soon after the restart */
        bool second = k % 2 == 1;
        for (double t = 1.0; t <= 4000.0; t += 1.0) {
            world_run(w, t);
            if (second && w->n_cuts == 1 && w->power) {
                w->budget = (long)(uni(&w->rng) * 1500.0);
                second = false;
            }
        }
        long lost = 0;
        for (uint32_t i = 1; i < W_IDS; i++) {
            lost += w->seen[i] == 2u;
        }
        const bool events = w->ev[0].got >= 0 && w->ev[1].got >= 0;
        if (lost != 0 || w->renamed != 0 || !events || w->siren_wrong != 0 || w->bad_lines != 0 || w->siren_starts < 2 || w->n_cuts < 1) {
            printf("C fail k=%ld lost=%ld renamed=%ld events=%d siren_wrong=%ld bad_lines=%ld starts=%ld cuts=%d\n", k, lost,
                   w->renamed, events, w->siren_wrong, w->bad_lines, w->siren_starts, w->n_cuts);
        }
        printf("C run cuts=%d\n", w->n_cuts);
        world_free(w);
    }
}

static void days(uint64_t seed, double n_days, bool show)
{
    gw_cfg_t cfg;
    world_cfg(&cfg, (int)(seed % W_SETS), 1 + (int)(seed % 3u));
    world_t *w = world_new(seed, &cfg, 128);
    w->end = n_days * 86400.0 + CALM_END_S;
    for (int i = 0; i < 40; i++) {
        add_event(w, (0.5 + i) * n_days * 86400.0 / 40.0, uni(&w->rng) < 0.7, i % 8 == 7);
    }
    world_plan_outages(w, w->end - CALM_END_S);
    w->cut_at = 1e17 + 1e16;
    for (int d = 1; d <= (int)n_days; d++) {
        world_run(w, d * 86400.0);
        if (!show) {
            continue;
        }
        printf("D seed=%lu day=%d rss_kb=%ld pend=%u\n", (unsigned long)seed, d, rss_kb(), w->g->n_pend);
    }
    if (show) {
        world_run(w, w->end);
        sums(w);
    }
    world_free(w);
}

static void dead(uint64_t seed)
{
    gw_cfg_t cfg;
    world_cfg(&cfg, (int)(seed % W_SETS), GW_RULE_TWO_STATIONS);
    world_t *w = world_new(seed, &cfg, 128);
    const int unit = 1 + (int)(uni(&w->rng) * W_UNITS);
    const double at = 3600.0 + 7200.0 * uni(&w->rng);
    w->u[unit].dies = at;
    w->end = at + 3600.0 + CALM_END_S;
    world_plan_outages(w, at + 3600.0);
    w->cut_at = 1e17 + 1e16;
    world_run(w, w->end);
    unsigned mask;
    printf("X seed=%lu set=%lu delay=%.1f up=%d powered=%d\n", (unsigned long)seed, (unsigned long)(seed % W_SETS),
           w->silent_at[unit] < 0 ? -1.0 : w->silent_at[unit] - at, world_links_up(w, at, at + 1500.0, &mask),
           world_powered(w, at, at + 1500.0));
    sums(w);
    world_free(w);
}

int main(int argc, char **argv)
{
    if (argc == 3 && strcmp(argv[1], "one") == 0) { /* look closely at one cut */
        world_t *w = scene(7);
        w->budget = atol(argv[2]);
        for (double t = 10.0; t <= 1800.0; t += 10.0) {
            world_run(w, t);
            printf("%5.0f power=%d cuts=%d siren=%d pend=%u store=%d head=%u off=%u errors=%u state=%d,%d items=%ld frames=%u refused=%u old=%u jumped=%u\n", t,
                   w->power, w->n_cuts, w->siren, w->g->n_pend, w->g->store.open, w->g->store.head, w->g->store.off, w->g->store.errors,
                   w->g->link[0].state, w->g->link[1].state, w->items, w->g->frames, w->g->refused, w->g->old_start, w->g->jumped);
        }
        return 0;
    }
    if (argc < 4) {
        fprintf(stderr, "usage: judge alarms|cuts|days|dead ...\n");
        return 2;
    }
    if (strcmp(argv[1], "days") == 0 && mlockall(MCL_CURRENT) != 0) { /* load all of the program first */
        fprintf(stderr, "mlockall failed: memory growth will include loading the program\n");
    }
    const uint64_t a = strtoull(argv[2], NULL, 10), b = strtoull(argv[3], NULL, 10);
    if (strcmp(argv[1], "paced") == 0) { /* the hole that is known to be open: see docs/SIREN.md */
        for (uint64_t s = a; s < a + b; s++) {
            alarms(s, NULL, true);
        }
        return 0;
    }
    if (strcmp(argv[1], "cuts") == 0) {
        cuts((long)a, (long)b);
        return 0;
    }
    FILE *log = argc > 4 && argv[1][0] == 'a' ? fopen(argv[4], "w") : NULL;
    for (uint64_t s = a; s < a + b; s++) {
        if (argv[1][0] == 'a') {
            alarms(s, log, false);
        } else if (strcmp(argv[1], "days") == 0) {
            if (s == a) {
                days(1, 2.0, false); /* so that all of the program is in memory before it is measured */
            }
            days(s, argc > 4 ? atof(argv[4]) : 30.0, true);
        } else {
            dead(s);
        }
    }
    return log != NULL && fclose(log) != 0;
}
