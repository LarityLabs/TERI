import socket,time
s=socket.create_connection(('127.0.0.1',4537),timeout=3);s.settimeout(.1)
try:s.recv(8192)
except:pass
for _ in range(240):
    s.sendall(b'sendkey backspace\r\n');time.sleep(.02)
s.close()
