#!/bin/sh
# fit.sh SENSORNODE_FIRMWARE BUILD: size, stack, floating point and cost on the target processor type.
set -e
SN=$1; B=$2; A=arm-none-eabi-
FLAGS="-std=c11 -mcpu=cortex-m4 -mthumb -mfloat-abi=soft -Os -ffunction-sections -fdata-sections -Wall -Wextra -Werror -Iinclude -I$SN/include"
SRC="src/hs_detect.c src/hs_node.c"
for f in sn_fx sn_ads1220 sn_link sn_msg sn_siphash sn_rec; do SRC="$SRC $SN/src/$f.c"; done
rm -rf "$B/cm4"; mkdir -p "$B/cm4"
for f in $SRC test/cm4/fit.c; do ${A}gcc $FLAGS -fstack-usage -fcallgraph-info=su -c "$f" -o "$B/cm4/$(basename "$f" .c).o"; done
${A}gcc $FLAGS -Wl,--gc-sections -nostartfiles --specs=nano.specs -T test/cm4/wle5.ld "$B"/cm4/*.o -o "$B/fit.elf"
if ${A}nm "$B/fit.elf" | grep -E '__aeabi_[fd](add|sub|mul|div)'; then echo "floating point used"; exit 1; fi
python3 test/cm4/fit.py "$B" "$(${A}size "$B/fit.elf" | tail -1)"
# The same made-up collapse on the PC and on the emulated processor.
gcc -std=c11 -Iinclude -I"$SN/include" src/hs_detect.c "$SN/src/sn_fx.c" test/cm4/cost.c -o "$B/cost_pc"
if command -v qemu-system-arm > /dev/null; then
    ${A}gcc $FLAGS src/hs_detect.c "$SN/src/sn_fx.c" test/cm4/cost.c "$SN/test/cm4/start.c" -T "$SN/test/cm4/mps2.ld" --specs=rdimon.specs -nostartfiles -o "$B/cost.elf"
    timeout 120 qemu-system-arm -M mps2-an386 -icount shift=0 -nographic -monitor none -serial null \
        -semihosting-config enable=on,target=native -kernel "$B/cost.elf" > "$B/cost_arm.txt"
    "$B/cost_pc" > "$B/cost_pc.txt"
    grep alarm "$B/cost_arm.txt" | cmp - "$B/cost_pc.txt" && echo "emulated Cortex-M4 and PC agree: $(cat "$B/cost_pc.txt")"
    grep cost "$B/cost_arm.txt"
else echo "qemu-system-arm not installed: skipped"; fi
