import socket,sys,time
p=4473; cmd=sys.argv[1]; s=socket.create_connection(('127.0.0.1',p),timeout=3); time.sleep(.1); s.settimeout(.2)
try: print(s.recv(8192).decode('utf-8','replace'),end='')
except Exception: pass
s.sendall((cmd+'\r\n').encode()); time.sleep(.5)
try: print(s.recv(8192).decode('utf-8','replace'),end='')
except Exception: pass
s.close()
