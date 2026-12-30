/* Byte stream parsers for the two supported level radars. No floating point. */
#ifndef SN_RADAR_H
#define SN_RADAR_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef enum {
    SN_RADAR_LD2413 = 0, /* Hi-Link HLK-LD2413, 24 GHz, 0.15-10 m, sends by itself */
    SN_RADAR_SEN0676     /* DFRobot SEN0676, 80 GHz, 0.15-40 m, Modbus, must be asked */
} sn_radar_kind_t;

typedef struct {
    sn_radar_kind_t kind;
    uint8_t buf[16];
    uint8_t n;
} sn_radar_parser_t;

void sn_radar_init(sn_radar_parser_t *p, sn_radar_kind_t kind);
/* True when a whole valid frame has arrived; *mm is the distance. */
bool sn_radar_push(sn_radar_parser_t *p, uint8_t byte, int32_t *mm);
/* Bytes to send to ask for one reading; 0 if the radar needs no request. */
size_t sn_radar_request(sn_radar_kind_t kind, uint8_t out[8]);
/* Longest distance the radar can report, mm. */
int32_t sn_radar_max_mm(sn_radar_kind_t kind);

#endif
