import socket,time,sys
s=socket.create_connection(('127.0.0.1',4550),timeout=3);s.settimeout(.08)
try:s.recv(8192)
except:pass
for k in sys.argv[1:]:
 s.sendall(f'sendkey {k}\r\n'.encode());time.sleep(.3)
 try:
  while s.recv(8192):pass
 except:pass
s.close()


