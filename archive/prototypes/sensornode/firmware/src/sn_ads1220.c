#include "sn_ads1220.h"

#include <string.h>

/* Command bytes and register fields: ADS1220 datasheet SBAS501D, tables 8-7 to 8-14. */
#define CMD_POWERDOWN 0x02
#define CMD_RESET 0x06
#define CMD_START 0x08
#define CMD_RREG 0x20
#define CMD_WREG 0x40

#define REG0_AIN0_AIN1_G8 (3u << 1)             /* MUX 0000, GAIN 011, PGA on */
#define REG1_175SPS_CONT ((3u << 5) | (1u << 2)) /* DR 011, normal mode, continuous */
#define REG3_IDAC1_AIN2 (3u << 5) /* not AIN0: its series resistor would be measured too */

static void command(const sn_hal_t *hal, uint8_t c)
{
    uint8_t rx;
    hal->adc_spi(hal->ctx, &c, &rx, 1);
}

static bool configure(const sn_hal_t *hal, sn_idac_t idac)
{
    const uint8_t want[4] = {
        REG0_AIN0_AIN1_G8, REG1_175SPS_CONT, (uint8_t)idac,
        idac == SN_IDAC_OFF ? 0 : REG3_IDAC1_AIN2
    };
    uint8_t tx[5] = { CMD_WREG | 3, want[0], want[1], want[2], want[3] };
    uint8_t rx[5];
    hal->adc_spi(hal->ctx, tx, rx, sizeof tx);
    memset(tx, 0, sizeof tx);
    tx[0] = CMD_RREG | 3;
    hal->adc_spi(hal->ctx, tx, rx, sizeof tx);
    command(hal, CMD_START);
    return memcmp(rx + 1, want, sizeof want) == 0;
}

bool sn_ads1220_start(const sn_hal_t *hal)
{
    command(hal, CMD_RESET);
    hal->delay_us(hal->ctx, 100); /* datasheet: at least 50 us + 32 clocks = 58 us */
    return configure(hal, SN_IDAC_OFF);
}

bool sn_ads1220_set_idac(const sn_hal_t *hal, sn_idac_t idac)
{
    return configure(hal, idac);
}

int32_t sn_ads1220_read(const sn_hal_t *hal)
{
    const uint8_t tx[3] = { 0, 0, 0 };
    uint8_t rx[3];
    hal->adc_spi(hal->ctx, tx, rx, 3);
    int32_t v = ((int32_t)rx[0] << 16) | ((int32_t)rx[1] << 8) | rx[2];
    return v >= 0x800000 ? v - 0x1000000 : v;
}

void sn_ads1220_sleep(const sn_hal_t *hal)
{
    command(hal, CMD_POWERDOWN);
}
