/* Battery voltage, supply voltage and temperature, once a second, with the converter in the
 * processor. The supply is found from the built-in reference, then the battery from the supply. */
#include "board.h"

static uint16_t battery, supply;
static int8_t temperature;

static uint32_t convert(uint32_t channel)
{
    ADC_ISR = ADC_ISR_CCRDY;
    ADC_CHSELR = 1u << channel;
    while ((ADC_ISR & ADC_ISR_CCRDY) == 0) {
    }
    uint32_t sum = 0;
    for (int i = 0; i < 16; i++) {
        ADC_CR |= ADC_CR_ADSTART;
        while ((ADC_ISR & ADC_ISR_EOC) == 0) {
        }
        sum += ADC_DR; /* reading clears EOC */
    }
    return sum;
}

void analog_measure(void)
{
    pin_analog(PIN_VBAT_SENSE);
    RCC_CCIPR |= RCC_CCIPR_ADC_HSI;
    RCC_APB2ENR |= RCC_APB2ENR_ADC;
    (void)RCC_APB2ENR;
    ADC_CR = ADC_CR_ADVREGEN;
    ADC_CCR = ADC_CCR_VREFEN | ADC_CCR_TSEN;
    sys_delay_us(150); /* regulator 20 us, reference 12 us, sensor 120 us (data sheet, tables 36, 70, 78) */
    ADC_CR |= ADC_CR_ADCAL;
    while ((ADC_CR & ADC_CR_ADCAL) != 0) {
    }
    sys_delay_us(1); /* four converter clocks */
    ADC_ISR = ADC_ISR_ADRDY;
    ADC_CR |= ADC_CR_ADEN;
    while ((ADC_ISR & ADC_ISR_ADRDY) == 0) {
    }
    ADC_SMPR = 7u; /* 160.5 clocks, 10 us: the divider's 100 nF holds the voltage meanwhile */

    const uint32_t ref = convert(ADC_CH_VREFINT), bat = convert(ADC_CH_PB3), ts = convert(ADC_CH_TEMP);

    ADC_CR |= ADC_CR_ADDIS;
    while ((ADC_CR & ADC_CR_ADEN) != 0) {
    }
    ADC_CR = 0;
    ADC_CCR = 0;
    RCC_APB2ENR &= ~RCC_APB2ENR_ADC;

    if (ref == 0) {
        return;
    }
    const uint32_t cal = 3300u * VREFINT_CAL; /* RM0461, 16.9 */
    supply = (uint16_t)(cal * 16u / ref);
    battery = (uint16_t)((uint64_t)cal * bat * 2u / ref / 4096u); /* divider by 2 */
    /* The sensor was calibrated at 3.3 V: scale the reading to that supply first. */
    const int32_t t = (int32_t)(ts * supply / 3300u), t1 = 16 * TS_CAL1, t2 = 16 * TS_CAL2;
    if (t2 > t1) {
        const int32_t c = 30 + (t - t1) * 100 / (t2 - t1);
        temperature = (int8_t)(c < -128 ? -128 : c > 127 ? 127 : c);
    }
}

uint16_t analog_battery_mv(void) { return battery; }
uint16_t analog_supply_mv(void) { return supply; }
int8_t analog_temp_c(void) { return temperature; }
