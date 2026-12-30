/* Registers of the STM32WLE5 that this firmware uses. Written by hand from the
 * reference manual RM0461 rev 11 (section given at each block) and the data sheet
 * DS13105 rev 12; no vendor code. `make regcheck SVD=file` compares every offset
 * with a register description file from ST, which is not stored here. */
#ifndef WLE5_H
#define WLE5_H

#include <stdint.h>

#define BIT(n) (1u << (n))
#define REG(addr) (*(volatile uint32_t *)(addr))
#define REG16(addr) (*(volatile uint16_t *)(addr))
#define REG8(addr) (*(volatile uint8_t *)(addr))

/* ---- RCC, section 6.4 ---- */
#define RCC_BASE 0x58000000u
#define RCC_CR REG(RCC_BASE + 0x00)
#define RCC_CR_HSION BIT(8)
#define RCC_CR_HSIRDY BIT(10)
#define RCC_CR_HSEBYPPWR BIT(21) /* pin PB0 feeds the crystal oscillator module */
#define RCC_CFGR REG(RCC_BASE + 0x08)
#define RCC_CFGR_SW_HSI 1u
#define RCC_CFGR_SWS_HSI (1u << 2)
#define RCC_CFGR_STOPWUCK_HSI BIT(15)
#define RCC_AHB2ENR REG(RCC_BASE + 0x4C)
#define RCC_AHB2ENR_GPIOA BIT(0)
#define RCC_AHB2ENR_GPIOB BIT(1)
#define RCC_AHB2ENR_GPIOC BIT(2)
#define RCC_AHB2ENR_GPIOH BIT(7)
#define RCC_APB1ENR1 REG(RCC_BASE + 0x58)
#define RCC_APB1ENR1_USART2 BIT(17)
#define RCC_APB1ENR1_LPTIM1 BIT(31)
#define RCC_APB2ENR REG(RCC_BASE + 0x60)
#define RCC_APB2ENR_ADC BIT(9)
#define RCC_APB2ENR_SPI1 BIT(12)
#define RCC_APB2ENR_USART1 BIT(14)
#define RCC_APB3ENR REG(RCC_BASE + 0x64)
#define RCC_APB3ENR_SUBGHZSPI BIT(0)
#define RCC_CCIPR REG(RCC_BASE + 0x88)
#define RCC_CCIPR_LPTIM1_MASK (3u << 18)
#define RCC_CCIPR_LPTIM1_LSI (1u << 18)
#define RCC_CCIPR_LPTIM1_LSE (3u << 18)
#define RCC_CCIPR_ADC_HSI (1u << 28)
#define RCC_BDCR REG(RCC_BASE + 0x90)
#define RCC_BDCR_LSEON BIT(0)
#define RCC_BDCR_LSERDY BIT(1)
#define RCC_BDCR_LSESYSEN BIT(7)
#define RCC_BDCR_LSESYSRDY BIT(11)
#define RCC_CSR REG(RCC_BASE + 0x94)
#define RCC_CSR_LSION BIT(0)
#define RCC_CSR_LSIRDY BIT(1)
#define RCC_CSR_RFRSTF BIT(14)
#define RCC_CSR_RFRST BIT(15)
#define RCC_CSR_RMVF BIT(23)
#define RCC_CSR_RFILARSTF BIT(24)
#define RCC_CSR_OBLRSTF BIT(25)
#define RCC_CSR_PINRSTF BIT(26)
#define RCC_CSR_BORRSTF BIT(27)
#define RCC_CSR_SFTRSTF BIT(28)
#define RCC_CSR_IWDGRSTF BIT(29)
#define RCC_CSR_WWDGRSTF BIT(30)
#define RCC_CSR_LPWRRSTF BIT(31)

/* ---- PWR, section 5.5 ---- */
#define PWR_BASE 0x58000400u
#define PWR_CR1 REG(PWR_BASE + 0x00)
#define PWR_CR1_LPMS_MASK 7u
#define PWR_CR1_LPMS_STOP1 1u
#define PWR_CR1_DBP BIT(8)
#define PWR_SR2 REG(PWR_BASE + 0x14)
#define PWR_SR2_RFBUSYS BIT(1)
#define PWR_SR2_RFBUSYMS BIT(2)
#define PWR_SUBGHZSPICR REG(PWR_BASE + 0x90)
#define PWR_SUBGHZSPICR_NSS BIT(15)

/* ---- FLASH, section 3.8 ---- */
#define FLASH_BASE 0x58004000u
#define FLASH_ACR REG(FLASH_BASE + 0x00)
#define FLASH_ACR_LATENCY_MASK 7u
#define FLASH_ACR_DCEN BIT(10)
#define FLASH_ACR_DCRST BIT(12)
#define FLASH_KEYR REG(FLASH_BASE + 0x08)
#define FLASH_SR REG(FLASH_BASE + 0x10)
#define FLASH_SR_EOP BIT(0)
#define FLASH_SR_ERRORS 0x0000C3FAu /* OPERR, PROGERR .. FASTERR, RDERR, OPTVERR */
#define FLASH_SR_BSY BIT(16)
#define FLASH_SR_PESD BIT(19)
#define FLASH_CR REG(FLASH_BASE + 0x14)
#define FLASH_CR_PG BIT(0)
#define FLASH_CR_PER BIT(1)
#define FLASH_CR_PNB(page) ((uint32_t)(page) << 3)
#define FLASH_CR_STRT BIT(16)
#define FLASH_CR_LOCK BIT(31)
#define FLASH_ECCR REG(FLASH_BASE + 0x18)
#define FLASH_ECCR_ECCD BIT(31)

/* ---- GPIO, section 8.4 ---- */
#define GPIOA_BASE 0x48000000u
#define GPIOB_BASE 0x48000400u
#define GPIOC_BASE 0x48000800u
#define GPIO_MODER(p) REG((p) + 0x00)
#define GPIO_OTYPER(p) REG((p) + 0x04)
#define GPIO_OSPEEDR(p) REG((p) + 0x08)
#define GPIO_PUPDR(p) REG((p) + 0x0C)
#define GPIO_IDR(p) REG((p) + 0x10)
#define GPIO_BSRR(p) REG((p) + 0x18)
#define GPIO_AFR(p, pin) REG((p) + 0x20 + ((pin) >= 8u ? 4u : 0u))

/* ---- EXTI, section 14.6; line numbers in table 81 ---- */
#define EXTI_BASE 0x58000800u
#define EXTI_RTSR1 REG(EXTI_BASE + 0x00)
#define EXTI_FTSR1 REG(EXTI_BASE + 0x04)
#define EXTI_PR1 REG(EXTI_BASE + 0x0C)
#define EXTI_IMR1 REG(EXTI_BASE + 0x80)
#define EXTI_IMR1_USART1 BIT(26)
#define EXTI_IMR1_USART2 BIT(27)
#define EXTI_IMR1_LPTIM1 BIT(29)
#define EXTI_IMR2 REG(EXTI_BASE + 0x90)
#define EXTI_IMR2_RADIO BIT(12) /* line 44 */

/* ---- SPI1 and the radio's own SPI, section 35.9 ---- */
#define SPI1_BASE 0x40013000u
#define SUBGHZSPI_BASE 0x58010000u
#define SPI_CR1(p) REG((p) + 0x00)
#define SPI_CR1_CPHA BIT(0)
#define SPI_CR1_MSTR BIT(2)
#define SPI_CR1_BR(n) ((uint32_t)(n) << 3) /* clock / 2^(n+1) */
#define SPI_CR1_SPE BIT(6)
#define SPI_CR1_SSI BIT(8)
#define SPI_CR1_SSM BIT(9)
#define SPI_CR2(p) REG((p) + 0x04)
#define SPI_CR2_DS_8BIT (7u << 8)
#define SPI_CR2_FRXTH BIT(12)
#define SPI_SR(p) REG((p) + 0x08)
#define SPI_SR_RXNE BIT(0)
#define SPI_SR_TXE BIT(1)
#define SPI_SR_BSY BIT(7)
#define SPI_DR8(p) REG8((p) + 0x0C) /* byte access: one byte per write */

/* ---- USART, section 33.8 ---- */
#define USART1_BASE 0x40013800u
#define USART2_BASE 0x40004400u
#define USART_CR1(p) REG((p) + 0x00)
#define USART_CR1_UE BIT(0)
#define USART_CR1_RE BIT(2)
#define USART_CR1_TE BIT(3)
#define USART_CR1_RXNEIE BIT(5)
#define USART_CR1_TXEIE BIT(7)
#define USART_BRR(p) REG((p) + 0x0C)
#define USART_ISR(p) REG((p) + 0x1C)
#define USART_ISR_FE BIT(1)
#define USART_ISR_NE BIT(2)
#define USART_ISR_ORE BIT(3)
#define USART_ISR_RXNE BIT(5)
#define USART_ISR_TC BIT(6)
#define USART_ISR_TXE BIT(7)
#define USART_ISR_BUSY BIT(16)
#define USART_ICR(p) REG((p) + 0x20)
#define USART_RDR(p) REG((p) + 0x24)
#define USART_TDR(p) REG((p) + 0x28)

/* ---- LPTIM1, section 26.7 ---- */
#define LPTIM1_BASE 0x40007C00u
#define LPTIM1_ISR REG(LPTIM1_BASE + 0x00)
#define LPTIM_CMPM BIT(0)
#define LPTIM_CMPOK BIT(3)
#define LPTIM_ARROK BIT(4)
#define LPTIM1_ICR REG(LPTIM1_BASE + 0x04)
#define LPTIM1_IER REG(LPTIM1_BASE + 0x08)
#define LPTIM1_CFGR REG(LPTIM1_BASE + 0x0C)
#define LPTIM1_CR REG(LPTIM1_BASE + 0x10)
#define LPTIM_CR_ENABLE BIT(0)
#define LPTIM_CR_CNTSTRT BIT(2)
#define LPTIM1_CMP REG(LPTIM1_BASE + 0x14)
#define LPTIM1_ARR REG(LPTIM1_BASE + 0x18)
#define LPTIM1_CNT REG(LPTIM1_BASE + 0x1C)

/* ---- ADC inside the processor, section 16.12 ---- */
#define ADC_BASE 0x40012400u
#define ADC_ISR REG(ADC_BASE + 0x00)
#define ADC_ISR_ADRDY BIT(0)
#define ADC_ISR_EOC BIT(2)
#define ADC_ISR_CCRDY BIT(13)
#define ADC_CR REG(ADC_BASE + 0x08)
#define ADC_CR_ADEN BIT(0)
#define ADC_CR_ADDIS BIT(1)
#define ADC_CR_ADSTART BIT(2)
#define ADC_CR_ADVREGEN BIT(28)
#define ADC_CR_ADCAL BIT(31)
#define ADC_CFGR2 REG(ADC_BASE + 0x10)
#define ADC_SMPR REG(ADC_BASE + 0x14)
#define ADC_CHSELR REG(ADC_BASE + 0x28)
#define ADC_DR REG(ADC_BASE + 0x40)
#define ADC_CCR REG(ADC_BASE + 0x308)
#define ADC_CCR_VREFEN BIT(22)
#define ADC_CCR_TSEN BIT(23)
#define ADC_CH_PB3 2u      /* data sheet, table 19 */
#define ADC_CH_TEMP 12u    /* RM0461, section 16.3.1 */
#define ADC_CH_VREFINT 13u
#define TS_CAL1 REG16(0x1FFF75A8u) /* at 30 C and 3.3 V; data sheet, tables 13 and 14 */
#define TS_CAL2 REG16(0x1FFF75C8u) /* at 130 C and 3.3 V */
#define VREFINT_CAL REG16(0x1FFF75AAu)

/* ---- IWDG, section 28.4 ---- */
#define IWDG_BASE 0x40003000u
#define IWDG_KR REG(IWDG_BASE + 0x00)
#define IWDG_PR REG(IWDG_BASE + 0x04)
#define IWDG_RLR REG(IWDG_BASE + 0x08)
#define IWDG_SR REG(IWDG_BASE + 0x0C)

/* ---- processor core: Armv7-M reference manual, B3.2 to B3.4 ---- */
#define SCB_VTOR REG(0xE000ED08u)
#define SCB_AIRCR REG(0xE000ED0Cu)
#define SCB_AIRCR_SYSRESET 0x05FA0004u
#define SCB_SCR REG(0xE000ED10u)
#define SCB_SCR_SLEEPDEEP BIT(2)
#define SCB_CFSR REG(0xE000ED28u)
#define SYST_CSR REG(0xE000E010u)
#define SYST_RVR REG(0xE000E014u)
#define SYST_CVR REG(0xE000E018u)
#define NVIC_ISER(n) REG(0xE000E100u + 4u * ((n) / 32u))
#define NVIC_ICER(n) REG(0xE000E180u + 4u * ((n) / 32u))
#define NVIC_ICPR(n) REG(0xE000E280u + 4u * ((n) / 32u))
#define NVIC_IPR(n) REG8(0xE000E400u + (n)) /* upper 4 bits count */

/* interrupt numbers: RM0461, table 78 */
#define IRQ_EXTI0 6u
#define IRQ_EXTI3 9u
#define IRQ_USART1 36u
#define IRQ_USART2 37u
#define IRQ_LPTIM1 39u
#define IRQ_RADIO 50u

static inline void irq_on(uint32_t n) { NVIC_ISER(n) = 1u << (n % 32u); }
static inline void irq_off(uint32_t n)
{
    NVIC_ICER(n) = 1u << (n % 32u);
    __asm volatile("dsb\n isb" ::: "memory");
}

static inline uint32_t irq_lock(void)
{
    uint32_t was;
    __asm volatile("mrs %0, primask\n cpsid i" : "=r"(was)::"memory");
    return was;
}
static inline void irq_unlock(uint32_t was)
{
    __asm volatile("msr primask, %0" ::"r"(was) : "memory");
}

#endif
