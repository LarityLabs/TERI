import hashlib,json,subprocess
from pathlib import Path
run=Path(__file__).resolve().parent.parent
files=[Path(r'D:\TERI\templeos\iso\TempleOS_v5-03.ISO'),run/'teri-imapi-joliet.iso',Path(r'D:\TERI\templeos\runs\original-templeos-blkread-joliet-probe-20261128T074146-e70db2\helper-fat32.raw'),run/'ISOPROBE.HC',run/'helper-fat32-overlay.qcow2']
rows=[{'path':str(p),'size':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest().upper()} for p in files]
(run/'evidence'/'input-hashes-before-qemu.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8')
exe=Path(r'D:\TERI\toolchain\msys64\ucrt64\bin\qemu-system-x86_64.exe')
args=['-machine','pc','-m','768M','-smp','1','-accel','tcg','-cpu','qemu64','-boot','order=d','-drive',f'file={run / "helper-fat32-overlay.qcow2"},format=qcow2,if=ide,index=0,media=disk','-drive',r'file=D:\TERI\templeos\iso\TempleOS_v5-03.ISO,format=raw,if=ide,index=2,media=cdrom,readonly=on','-drive',f'file={run / "teri-imapi-joliet.iso"},format=raw,if=ide,index=3,media=cdrom,readonly=on','-net','none','-display','sdl','-monitor','tcp:127.0.0.1:4550,server,nowait','-L',r'D:\TERI\toolchain\msys64\ucrt64\share\qemu','-d','guest_errors','-D',str(run/'evidence'/'qemu-guest.log')]
command='"'+str(exe)+'" '+' '.join(args)
(run/'evidence'/'qemu-command.txt').write_text(command+'\n',encoding='utf-8')
(run/'evidence'/'qemu-run-mode.txt').write_text('TCG; -net none; original TempleOS ISO readonly=on; Joliet ISO readonly=on; only fresh QCOW2 overlay writable; no -snapshot\n',encoding='utf-8')
v=subprocess.run([str(exe),'--version'],capture_output=True,text=True,check=True)
(run/'evidence'/'qemu-version.txt').write_text(v.stdout,encoding='utf-8')
print(command)
