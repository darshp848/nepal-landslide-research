/* Everything the box needs from the core, linked once, to see how big it gets. Not a real port. */
#include "gw_core.h"

static gw_t g;
static gw_cfg_t cfg;
static const gw_hal_t hal;

void reset(void);
void _init(void);
void _fini(void);
void _init(void) {}
void _fini(void) {}
void reset(void)
{
    static char text[1024];
    static uint8_t buf[GW_PKT_MAX];
    gw_cfg_default(&cfg);
    (void)gw_cfg_parse(&cfg, text, sizeof text);
    (void)gw_init(&g, &cfg, &hal);
    for (;;) {
        gw_on_radio(&g, buf, 28);
        gw_on_packet(&g, 0, buf, sizeof buf);
        gw_on_time(&g, 0);
        gw_button(&g);
        gw_forget(&g, 1);
        gw_poll(&g);
    }
}
