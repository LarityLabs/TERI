import socket,time,sys
p=4473
s=socket.create_connection(('127.0.0.1',p),timeout=3); s.settimeout(.08)
try:s.recv(8192)
except:pass
for k in sys.argv[1:]:
 s.sendall(f'sendkey {k}\r\n'.encode()); time.sleep(.35)
s.close()
