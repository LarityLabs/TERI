import socket,time
s=socket.create_connection(('127.0.0.1',4493),timeout=5);s.setblocking(False)
try:
 while s.recv(8192):pass
except BlockingIOError:pass
for k in ['shift-i','s','o','p','r','o','b','e','semicolon']:
 s.sendall(('sendkey '+k+'\r\n').encode());time.sleep(.3)
 try:
  while s.recv(8192):pass
 except BlockingIOError:pass
s.close()
