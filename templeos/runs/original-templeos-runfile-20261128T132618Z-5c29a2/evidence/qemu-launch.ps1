$qemu='D:\TERI\toolchain\msys64\ucrt64\bin\qemu-system-x86_64.exe'
$run='D:\TERI\templeos\runs\original-templeos-runfile-20261128T132618Z-5c29a2'
$iso='D:\TERI\templeos\iso\TempleOS_v5-03.ISO'
$joliet=Join-Path $run 'teri-imapi-joliet.iso'
$overlay=Join-Path $run 'helper-fat32-overlay.qcow2'
$arguments=@('-machine','pc','-m','768M','-smp','1','-accel','tcg','-cpu','qemu64','-boot','order=d','-drive',"file=$overlay,format=qcow2,if=ide,index=0,media=disk",'-drive',"file=$iso,format=raw,if=ide,index=2,media=cdrom,readonly=on",'-drive',"file=$joliet,format=raw,if=ide,index=3,media=cdrom,readonly=on",'-net','none','-display','sdl','-monitor','tcp:127.0.0.1:4533,server,nowait','-L','D:\TERI\toolchain\msys64\ucrt64\share\qemu','-d','guest_errors','-D',(Join-Path $run 'evidence\qemu-guest.log'))
Start-Process -FilePath $qemu -ArgumentList $arguments -WorkingDirectory $run -WindowStyle Normal
