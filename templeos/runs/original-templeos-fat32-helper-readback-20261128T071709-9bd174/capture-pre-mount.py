import socket,time
from pathlib import Path
p=Path(r"D:\TERI\templeos\runs\original-templeos-fat32-helper-readback-20261128T071709-9bd174")
s=socket.create_connection(("127.0.0.1",4459),timeout=5);s.setblocking(False)
try:
 while s.recv(8192):pass
except BlockingIOError:pass
s.sendall(b"info block\r\n");time.sleep(.3)
try:
 data=b""
 while True:data+=s.recv(8192)
except BlockingIOError:pass
(p/"hmp-info-block-attempt3.txt").write_bytes(data)
s.sendall(("screendump "+str(p/"shell-pre-mount.ppm").replace("\\","/")+"\r\n").encode());time.sleep(.3);s.close()
