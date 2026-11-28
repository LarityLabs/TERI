import socket,time
from pathlib import Path
p=4533
s=socket.create_connection(('127.0.0.1',p),timeout=3);s.settimeout(.2)
try: s.recv(8192)
except Exception: pass
s.sendall(b'info block\r\n');time.sleep(.4)
out=b''
try:
 while True: out+=s.recv(8192)
except Exception: pass
(Path(__file__).resolve().parent.parent/'evidence'/'hmp-info-block.txt').write_bytes(out)
s.sendall(b'quit\r\n');time.sleep(.2)
try:
 out2=b''
 while True: out2+=s.recv(8192)
except Exception: pass
(Path(__file__).resolve().parent.parent/'evidence'/'hmp-quit.txt').write_bytes(out2)
s.close()
print('captured info block and issued HMP quit')
