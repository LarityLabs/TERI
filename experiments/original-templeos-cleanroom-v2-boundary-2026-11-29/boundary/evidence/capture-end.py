import socket,time,sys
s=socket.create_connection(('127.0.0.1',10999),timeout=3); s.settimeout(.5)
try: print(s.recv(4096).decode('utf-8','replace'))
except Exception: pass
for line in ['sendkey end','screendump '+sys.argv[1]]:
 s.sendall((line+'\r\n').encode('ascii')); time.sleep(1)
 try: print(repr(s.recv(4096).decode('utf-8','replace')[-500:]))
 except Exception: pass
s.close()
