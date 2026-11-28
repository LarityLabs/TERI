import socket,sys,time
port=4551;s=socket.create_connection(('127.0.0.1',port),timeout=3);s.settimeout(.1)
try:s.recv(8192)
except Exception:pass
s.sendall(b'sendkey ret\r\n');time.sleep(1)
try:print(s.recv(8192).decode(errors='replace'))
except Exception:pass
s.close()
