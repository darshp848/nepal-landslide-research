# make test     everything quick: unit tests with memory checks, short runs, receiver, the program killed, Cortex-M4
# make judge    the judged runs on held-out seeds; some minutes on 4 cores. Results go to results/
# make neighbours VALLEYALARM=folder   with the real unit firmware and the alarm software's own reader
# make gateway  the program for a PC
CC ?= gcc
SN := ../sensornode/firmware
SNS := $(addprefix $(SN)/src/,sn_msg.c sn_siphash.c sn_link.c sn_gate.c sn_site.c sn_sha256.c)
CORE := $(wildcard src/*.c)
HEAD := $(wildcard include/*.h sim/*.h $(SN)/include/*.h)
INC := -Iinclude -Isim -I$(SN)/include
WARN := -Wall -Wextra -Werror -Wshadow
SAN := -g -O1 -fsanitize=address,undefined -fno-sanitize-recover=undefined -Wno-format-truncation
B := build
ARM := arm-none-eabi-
CM4 := -std=c11 -mcpu=cortex-m4 -mthumb -mfloat-abi=soft $(INC)
PARTS := 0 1 2 3

.PHONY: neighbours test units quick receiver kill cm4 judge gateway clean
test: units quick receiver kill cm4
	@echo "all tests passed"
$(B):
	mkdir -p $@
$(B)/test_core: $(CORE) $(SNS) test/test_core.c $(HEAD) | $(B)
	$(CC) -std=c11 $(WARN) -Wconversion $(INC) -c src/gw_core.c -o $(B)/strict.o
	$(CC) -std=gnu11 $(WARN) $(SAN) $(INC) $(CORE) $(SNS) test/test_core.c -o $@
$(B)/judge: $(CORE) $(SNS) sim/world.c sim/judge.c $(HEAD) | $(B)
	$(CC) -std=gnu11 -O2 $(WARN) $(INC) $(CORE) $(SNS) sim/world.c sim/judge.c -lm -o $@
$(B)/judge_safe: $(CORE) $(SNS) sim/world.c sim/judge.c $(HEAD) | $(B)
	$(CC) -std=gnu11 $(WARN) $(SAN) $(INC) $(CORE) $(SNS) sim/world.c sim/judge.c -lm -o $@
$(B)/gateway: $(CORE) $(SNS) port/gateway.c $(HEAD) | $(B)
	$(CC) -std=gnu11 -O2 $(WARN) $(INC) $(CORE) $(SNS) port/gateway.c -o $@
gateway: $(B)/gateway

units: $(B)/test_core
	./$(B)/test_core
quick: $(B)/judge $(B)/judge_safe
	./$(B)/judge_safe alarms 1 2 > $(B)/quick_a.txt
	./$(B)/judge cuts 3 400 > $(B)/quick_c.txt
	./$(B)/judge dead 1 20 > $(B)/quick_x.txt
	python3 tools/summary.py $(B)/quick_a.txt $(B)/quick_c.txt $(B)/quick_x.txt
receiver: $(B)/judge
	./$(B)/judge alarms 4 1 $(B)/packets.log > /dev/null
	python3 tools/receiver.py --read $(B)/packets.log
kill: $(B)/gateway
	python3 tools/kill_test.py ./$(B)/gateway 10

# Size on the real processor family, no calls to malloc, and the unit tests on an emulated Cortex-M4.
cm4: | $(B)
	@rm -f $(B)/cm4_*.o
	@for f in $(CORE) $(SNS); do $(ARM)gcc $(CM4) -Os -ffunction-sections -fdata-sections -fstack-usage -c $$f -o $(B)/cm4_$$(basename $$f .c).o || exit 1; done
	@if $(ARM)nm $(B)/cm4_*.o | grep -E ' U (malloc|calloc|realloc|free)$$| U __aeabi_[fd]' ; then echo "malloc or floating point used"; exit 1; fi
	@$(ARM)gcc $(CM4) -Os -ffunction-sections -fdata-sections -Wl,--gc-sections $(CORE) $(SNS) test/cm4_size.c -T test/cm4_size.ld -nostartfiles --specs=nano.specs --specs=nosys.specs -o $(B)/size.elf 2> /dev/null
	@$(ARM)size $(B)/size.elf | awk 'NR == 2 {f = $$1 + $$2; r = $$2 + $$3; printf "Cortex-M4 with C library: %d bytes of code (%.0f %% of 256 kB), %d bytes of memory (%.0f %% of 64 kB) without stack\n", f, f / 2621.44, r, r / 655.36}'
	@$(ARM)gcc $(CM4) -O1 $(CORE) $(SNS) test/test_core.c $(SN)/test/cm4/start.c -T $(SN)/test/cm4/mps2.ld --specs=rdimon.specs -nostartfiles -o $(B)/core_cm4.elf
	@timeout 100 qemu-system-arm -M mps2-an386 -nographic -monitor none -serial null -semihosting-config enable=on,target=native -kernel $(B)/core_cm4.elf

# With the real firmware of the river units (pull request 1) and the reader of the alarm software
# (pull request 2). VALLEYALARM: folder that contains sensor_message.py
neighbours: | $(B)
	$(CC) -std=gnu11 -O2 $(INC) -I$(SN)/sim $(CORE) $(wildcard $(SN)/src/*.c) $(SN)/sim/sim.c test/with_units.c -lm -o $(B)/with_units
	./$(B)/with_units $(B)/units.log
	python3 tools/check_with_valleyalarm.py $(VALLEYALARM) $(B)/units.log

judge: $(B)/judge $(B)/judge_safe $(B)/gateway
	sh tools/judge.sh

clean:
	rm -rf $(B)
