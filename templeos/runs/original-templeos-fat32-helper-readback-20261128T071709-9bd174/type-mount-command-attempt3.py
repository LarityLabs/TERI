import socket,time
from pathlib import Path
p=Path(r"D:\TERI\templeos\runs\original-templeos-fat32-helper-readback-20261128T071709-9bd174")
s=socket.create_connection(("127.0.0.1",4459),timeout=5);s.setblocking(False)
try:
 while s.recv(8192):pass
except BlockingIOError:pass
for k in ["shift-m","o","u","n","t"]:
 s.sendall(("sendkey "+k+"\r\n").encode());time.sleep(.25)
 try:
  while s.recv(8192):pass
 except BlockingIOError:pass
s.sendall(("screendump "+str(p/"mount-completion-attempt3.ppm").replace("\\","/")+"\r\n").encode());time.sleep(.3);s.close()
