# Canonical rerun command after the verified workspace migration.
# The exact command used for the historical run is preserved in commands.executed-original.ps1.
& ".\toolchain\msys64\ucrt64\bin\qemu-system-x86_64.exe" -machine pc -m 768M -smp 1 -accel tcg -cpu qemu64 -boot order=d -cdrom ".\templeos\iso\TempleOS_v5-03.ISO" -snapshot -net none -display sdl -monitor stdio -L ".\toolchain\msys64\ucrt64\share\qemu" -d guest_errors -D ".\templeos\runs\original-templeos-smoke-20261128T023243-1447\qemu-guest.log"
