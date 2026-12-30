# make test   settings, unit tests with memory and overflow checks, static check, target processor
# make replay_bin   the program that replay/ feeds with recordings (build/replay, replay_safe, replay_pair)
CC ?= gcc
SN := ../../sensornode/firmware
WARN := -Wall -Wextra -Werror -Wshadow
SAN := -g -O1 -fsanitize=address,undefined -fno-sanitize-recover=undefined
OWN := src/hs_detect.c src/hs_node.c
CORE := $(addprefix $(SN)/src/,sn_fx.c sn_ads1220.c sn_link.c sn_msg.c sn_siphash.c sn_rec.c)
# Only the tests need these: an unchanged river unit and gateway to talk to.
RIVER := $(addprefix $(SN)/src/,sn_node.c sn_config.c sn_seis.c sn_level.c sn_radar.c sn_vote.c sn_gate.c sn_site.c sn_json.c sn_sha256.c)
INC := -Iinclude -Isim -I$(SN)/include
HEAD := $(wildcard include/*.h sim/*.h) ../settings.json
ARM := arm-none-eabi-
CM4 := -std=c11 -mcpu=cortex-m4 -mthumb -mfloat-abi=soft $(INC)
B := build

.PHONY: test settings units replay_bin analyse cm4 clean
test: settings units analyse cm4
	@echo "all headstation tests passed"

$(B):
	mkdir -p $@

settings:
	python3 ../tools/make_settings.py --check

$(B)/test_hs: $(OWN) $(CORE) $(RIVER) sim/hs_sim.c test/test_hs.c $(HEAD) | $(B)
	for f in $(OWN); do $(CC) -std=c11 $(WARN) -Wconversion $(INC) -c $$f -o $(B)/strict.o || exit 1; done
	$(CC) -std=gnu11 $(WARN) $(SAN) $(INC) $(OWN) $(CORE) $(RIVER) sim/hs_sim.c test/test_hs.c -lm -o $@

$(B)/replay: $(OWN) $(CORE) sim/hs_sim.c sim/replay.c $(HEAD) | $(B)
	$(CC) -std=gnu11 -O2 $(WARN) $(INC) $(OWN) $(CORE) sim/hs_sim.c sim/replay.c -lm -o $@

$(B)/replay_safe: $(OWN) $(CORE) sim/hs_sim.c sim/replay.c $(HEAD) | $(B)
	$(CC) -std=gnu11 $(WARN) $(SAN) $(INC) $(OWN) $(CORE) sim/hs_sim.c sim/replay.c -lm -o $@

$(B)/replay_pair: $(OWN) $(CORE) sim/hs_sim.c sim/replay_pair.c $(HEAD) | $(B)
	$(CC) -std=gnu11 -O2 $(WARN) $(INC) $(OWN) $(CORE) sim/hs_sim.c sim/replay_pair.c -lm -o $@

replay_bin: $(B)/replay $(B)/replay_safe $(B)/replay_pair

units: $(B)/test_hs
	./$(B)/test_hs

analyse:
	@if command -v cppcheck > /dev/null; then \
	    cppcheck --quiet --std=c11 --enable=warning,portability,performance --error-exitcode=1 $(INC) src && echo "cppcheck: clean"; \
	else echo "cppcheck not installed: skipped"; fi

# The program linked for the processor's memory map with an empty hardware layer: what it needs,
# the deepest stack, no floating point, and the instructions one sample costs on an emulated Cortex-M4.
cm4: | $(B)
	@if command -v $(ARM)gcc > /dev/null; then sh test/cm4/fit.sh "$(SN)" "$(B)"; else echo "arm-none-eabi-gcc not installed: skipped"; fi

clean:
	rm -rf $(B)
