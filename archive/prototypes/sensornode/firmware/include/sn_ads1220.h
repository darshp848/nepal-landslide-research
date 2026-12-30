/* TI ADS1220 converter: register writes, reads, and the coil test current. */
#ifndef SN_ADS1220_H
#define SN_ADS1220_H

#include <stdbool.h>
#include <stdint.h>

#include "sn_hal.h"

#define SN_ADC_GAIN 8
/* Name of the setting. The real rate is 4.096 MHz / 23664 = 173.1 per second, and the converter's
 * own clock is within 2 % (data sheet, tables 8-4 and 6.5). Never use it to tell the time. */
#define SN_ADC_SPS 175
#define SN_ADC_FS_CODE 8388607 /* 2^23 - 1 */

typedef enum { SN_IDAC_OFF = 0, SN_IDAC_50UA = 2 } sn_idac_t;

/* Reset, configure for the geophone, read the registers back, start. */
bool sn_ads1220_start(const sn_hal_t *hal);
/* Switch the coil test current. Restarts the conversion. */
bool sn_ads1220_set_idac(const sn_hal_t *hal, sn_idac_t idac);
/* Read the newest 24-bit result, sign extended. Call after DRDY falls. */
int32_t sn_ads1220_read(const sn_hal_t *hal);

/* Lowest power until the next sn_ads1220_start. */
void sn_ads1220_sleep(const sn_hal_t *hal);

#endif
