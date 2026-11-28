import socket,time
from pathlib import Path
p=Path(r"D:\TERI\templeos\runs\original-templeos-inmemory-isofile-readback-20261128T070322-c71d3a")
s=socket.create_connection(("127.0.0.1",4456),timeout=5);s.setblocking(False)
try:
 while s.recv(8192):pass
except BlockingIOError:pass
for k in ["shift-m","o","u","n","t","semicolon"]:
 s.sendall(("sendkey "+k+"\r\n").encode());time.sleep(.25)
 try:
  while s.recv(8192):pass
 except BlockingIOError:pass
s.sendall(("screendump "+str(p/"mount-ready-retry.ppm").replace("\\","/")+"\r\n").encode());time.sleep(.3);s.close()
