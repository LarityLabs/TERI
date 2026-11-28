import socket,time
n=204
s=socket.create_connection(('127.0.0.1',4533),timeout=5);s.setblocking(False)
try:
 while s.recv(8192):pass
except BlockingIOError:pass
for _ in range(n):
 s.sendall(b'sendkey backspace\r\n');time.sleep(.03)
 try:
  while s.recv(8192):pass
 except BlockingIOError:pass
s.close()
print('sent',n,'Backspace events to clear unsubmitted draft')
