import socket,sys,time
port=int(sys.argv[1]); cmd=sys.argv[2]; s=socket.create_connection(('127.0.0.1',port),timeout=3); s.settimeout(.15)
try:s.recv(8192)
except Exception:pass
s.sendall((cmd+'\r\n').encode()); time.sleep(.35)
try:print(s.recv(8192).decode(errors='replace'))
except Exception:pass
s.close()
