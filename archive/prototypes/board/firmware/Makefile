# make         the program for the board, with a report of sizes (fails if less than 20 % is free)
# make test    host tests, then the finished program in the emulator (needs: pip install unicorn), about 3 min
# make regcheck SVD=STM32WLE5_CM4.svd   compares the register addresses with ST's description file
UNIT := ../../sensornode/firmware
ARM := arm-none-eabi-
CC ?= gcc
PY ?= python3
B := build
WARN := -Wall -Wextra -Werror -Wshadow -Wundef
FLAGS := -std=gnu11 -mcpu=cortex-m4 -mthumb -mfloat-abi=soft -Os -g -ffunction-sections -fdata-sections \
         -fstack-usage -fno-common -ffreestanding $(WARN) -Iinclude -I$(UNIT)/include
GATE := $(addprefix $(UNIT)/src/,sn_json.c sn_sha256.c sn_gate.c sn_site.c)
SRC := $(wildcard src/*.c) $(filter-out $(GATE),$(wildcard $(UNIT)/src/*.c))
OBJ := $(patsubst %.c,$(B)/%.o,$(notdir $(SRC)))
VPATH := src $(UNIT)/src

.PHONY: all test host emu regcheck clean
all: $(B)/board.elf $(B)/board.bin
	@$(PY) tools/size_report.py $(B) $(ARM)

$(B):
	mkdir -p $@
$(B)/%.o: %.c $(wildcard include/*.h $(UNIT)/include/*.h) Makefile | $(B)
	@echo "  $<"
	@$(ARM)gcc $(FLAGS) -c $< -o $@
$(B)/board.elf: $(OBJ) src/wle5.ld
	@$(ARM)gcc $(FLAGS) $(OBJ) -T src/wle5.ld -nostartfiles --specs=nano.specs --specs=nosys.specs \
	    -Wl,--gc-sections -Wl,-Map=$(B)/board.map -Wl,--fatal-warnings -Wl,--no-warn-rwx-segments -o $@
$(B)/board.bin: $(B)/board.elf
	@$(ARM)objcopy -O binary $< $@

test: all host emu
	@echo "all tests passed"

HOST := -std=gnu11 -g $(WARN) -Iinclude -I$(UNIT)/include
SAN := -fsanitize=address,undefined -fno-sanitize-recover=undefined
host: | $(B)
	@$(CC) $(HOST) $(SAN) -DHOST_TEST src/nvm.c test/test_nvm.c -o $(B)/test_nvm && $(B)/test_nvm
	@$(CC) $(HOST) $(SAN) -DHOST_TEST -DXF_PAGES=512u src/xflash.c test/test_xflash.c -o $(B)/test_xflash && $(B)/test_xflash
	@$(CC) $(HOST) test/rec_writer.c $(UNIT)/src/sn_rec.c -o $(B)/rec_writer
	@$(PY) test/test_reader.py $(B)/rec_writer

PEER := $(addprefix $(UNIT)/src/,sn_msg.c sn_link.c sn_gate.c sn_json.c sn_siphash.c sn_sha256.c sn_vote.c sn_fx.c)
$(B)/peer.so: test/peer.c $(PEER) | $(B)
	@$(CC) $(HOST) -shared -fPIC $^ -o $@

# ONLY="watchdog charger" runs some of the scenarios
emu: $(B)/board.elf $(B)/board.bin $(B)/peer.so
	@$(PY) -c "import unicorn" || { echo "the emulator needs: pip install unicorn"; exit 1; }
	@$(PY) test/test_emu.py $(B) $(ONLY)

regcheck:
	@$(PY) tools/regcheck.py include/wle5.h "$(SVD)"

clean:
	rm -rf $(B)
