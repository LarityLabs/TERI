import socket,time
from pathlib import Path
p=Path(r"D:\TERI\templeos\runs\original-templeos-inmemory-isofile-readback-20261128T070322-c71d3a")
s=socket.create_connection(("127.0.0.1",4456),timeout=5);s.setblocking(False)
try:
 while s.recv(8192):pass
except BlockingIOError:pass
s.sendall(b"sendkey ret\r\n");time.sleep(.6)
try:
 while s.recv(8192):pass
except BlockingIOError:pass
s.sendall(("screendump "+str(p/"source-presence-result.ppm").replace("\\","/")+"\r\n").encode());time.sleep(.3);s.close()
