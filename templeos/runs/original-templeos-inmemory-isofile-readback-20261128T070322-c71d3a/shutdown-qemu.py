import socket,time
from pathlib import Path
p=Path(r"D:\TERI\templeos\runs\original-templeos-inmemory-isofile-readback-20261128T070322-c71d3a")
s=socket.create_connection(("127.0.0.1",4456),timeout=5);s.settimeout(1);s.recv(8192);s.sendall(b"info block"+bytes([13,10]));time.sleep(.3);o=s.recv(16384);(p/"hmp-info-block.txt").write_bytes(o);s.sendall(b"quit"+bytes([13,10]));time.sleep(.3);s.close()
