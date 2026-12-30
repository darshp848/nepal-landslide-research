# make test    one command: unit tests, a quick pass through every scenario, checks of the code
# make judge   the full judged runs on the held-out seeds, about 5 min on 4 cores; ONLY="truck quake" picks some
# make misses  how weak and how shallow a flow may be, some minutes
# make radio   radio time and radar time of a quiet day and of a day with ten trucks
# make sample  writes ../docs/sample_messages.jsonl and ../docs/sample_sites.jsonl
CC ?= gcc
WARN := -Wall -Wextra -Werror -Wshadow
GATE := src/sn_json.c src/sn_sha256.c src/sn_gate.c src/sn_site.c
CORE := $(filter-out $(GATE),$(wildcard src/*.c))
HEAD := $(wildcard include/*.h sim/*.h test/*.h)
SAN := -g -O1 -fsanitize=address,undefined -fno-sanitize-recover=undefined
JUDGE_SEED ?= 3001
B := build
ARM := arm-none-eabi-
CM4 := -std=c11 -mcpu=cortex-m4 -mthumb -mfloat-abi=soft -Iinclude

.PHONY: test units quick safe reader analyse cm4 judge misses radio sample clean
test: units quick safe reader analyse cm4
	@echo "all host tests passed"

$(B):
	mkdir -p $@

$(B)/test_units: $(CORE) $(GATE) test/test_units.c $(HEAD) | $(B)
	$(CC) -std=c11 $(WARN) -Wconversion $(SAN) -Iinclude -c src/sn_node.c -o $(B)/strict.o
	$(CC) -std=c11 $(WARN) $(SAN) -Iinclude -Itest $(CORE) $(GATE) test/test_units.c -lm -o $@

$(B)/scenarios: $(CORE) $(GATE) sim/sim.c test/scenarios.c $(HEAD) | $(B)
	$(CC) -std=gnu11 -O2 $(WARN) -Iinclude -Isim $(CORE) $(GATE) sim/sim.c test/scenarios.c -lm -lpthread -o $@

$(B)/scenarios_safe: $(CORE) $(GATE) sim/sim.c test/scenarios.c $(HEAD) | $(B)
	$(CC) -std=gnu11 $(WARN) $(SAN) -Iinclude -Isim $(CORE) $(GATE) sim/sim.c test/scenarios.c -lm -lpthread -o $@

$(B)/sample: $(CORE) $(GATE) sim/sim.c test/sample.c $(HEAD) | $(B)
	$(CC) -std=gnu11 -O2 $(WARN) -Iinclude -Isim $(CORE) $(GATE) sim/sim.c test/sample.c -lm -o $@

units: $(B)/test_units
	./$(B)/test_units

# Development seeds, one run in ten. The pass marks belong to "make judge".
quick: $(B)/scenarios
	./$(B)/scenarios -s 1 -n 10 -v $(shell grep -o '^    { "[a-z_]*", .* true }' test/scenarios.c | cut -d'"' -f2)

# The same firmware with memory and overflow checks on, a few runs of each kind.
safe: $(B)/scenarios_safe
	./$(B)/scenarios_safe -s 1 -n 1 flow_small flow_medium flow_huge flow_after_quake convoy rain animal \
	    quake_big dead_sensor_flow relay_flow battery_empty watch_mode drill forged > $(B)/safe.txt || (cat $(B)/safe.txt; false)
	@tail -1 $(B)/safe.txt

reader: $(B)/sample
	./$(B)/sample $(B)/sample.jsonl $(B)/sites.jsonl
	python3 tools/read_messages.py --key EXAMPLE-LINE-KEY --check $(B)/sample.jsonl
	python3 tools/read_messages.py --key EXAMPLE-LINE-KEY --sites $(B)/sites.jsonl
	python3 tools/read_messages.py --self-test

analyse:
	@if command -v cppcheck > /dev/null; then \
	    cppcheck --quiet --std=c11 --enable=warning,portability,performance --error-exitcode=1 -Iinclude src && \
	    echo "cppcheck: clean"; else echo "cppcheck not installed: skipped"; fi

# Compile for the real processor family, prove that the unit code needs no floating point,
# and run the unit tests on an emulated Cortex-M4.
cm4: | $(B)
	@if command -v $(ARM)gcc > /dev/null; then \
	    rm -f $(B)/cm4_*.o; \
	    for f in $(CORE); do $(ARM)gcc $(CM4) -Os $(WARN) -Wconversion -ffunction-sections -c $$f -o $(B)/cm4_$$(basename $$f .c).o || exit 1; done; \
	    if $(ARM)nm $(B)/cm4_*.o | grep -E ' U __aeabi_[fd]|2f|2d' ; then echo "floating point used"; exit 1; fi; \
	    $(ARM)size -t $(B)/cm4_*.o | tail -1 | awk '{print "Cortex-M4: " $$1 " bytes of code, no floating point"}'; \
	    if command -v qemu-system-arm > /dev/null; then \
	        $(ARM)gcc $(CM4) -O1 -Itest $(CORE) $(GATE) test/test_units.c test/cm4/start.c -T test/cm4/mps2.ld \
	            --specs=rdimon.specs -nostartfiles -lm -o $(B)/units_cm4.elf && \
	        timeout 60 qemu-system-arm -M mps2-an386 -nographic -monitor none -serial null \
	            -semihosting-config enable=on,target=native -kernel $(B)/units_cm4.elf && \
	        $(ARM)gcc $(CM4) -Os $(CORE) test/cm4/cost.c test/cm4/start.c -T test/cm4/mps2.ld \
	            --specs=rdimon.specs -nostartfiles -o $(B)/cost.elf && \
	        timeout 60 qemu-system-arm -M mps2-an386 -icount shift=0 -nographic -monitor none -serial null \
	            -semihosting-config enable=on,target=native -kernel $(B)/cost.elf; \
	    else echo "qemu-system-arm not installed: skipped"; fi; \
	else echo "arm-none-eabi-gcc not installed: skipped"; fi

judge: $(B)/scenarios
	./$(B)/scenarios -s $(JUDGE_SEED) -m $(ONLY)

misses: $(B)/scenarios
	./$(B)/scenarios -s $(JUDGE_SEED) misses

radio: $(B)/scenarios
	./$(B)/scenarios -s 1 radio

sample: $(B)/sample
	./$(B)/sample ../docs/sample_messages.jsonl ../docs/sample_sites.jsonl

clean:
	rm -rf $(B)
