import socket,time
from pathlib import Path
p=Path(r"D:\TERI\templeos\runs\original-templeos-fat32-helper-readback-20261128T071709-9bd174")
s=socket.create_connection(("127.0.0.1",4459),timeout=5);s.settimeout(1);s.recv(8192);s.sendall(b"info block"+bytes([13,10]));time.sleep(.3);o=s.recv(16384);(p/"hmp-info-block-after.txt").write_bytes(o);s.sendall(b"quit"+bytes([13,10]));time.sleep(.3);s.close()
