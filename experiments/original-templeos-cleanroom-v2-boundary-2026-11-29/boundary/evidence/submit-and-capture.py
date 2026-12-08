import socket,time,sys
s=socket.create_connection(('127.0.0.1',10999),timeout=3); s.settimeout(.5)
try: s.recv(4096)
except Exception: pass
s.sendall(b'sendkey ret\r\n'); time.sleep(5)
try: print(repr(s.recv(4096).decode('utf-8','replace')[-500:]))
except Exception: pass
s.sendall(('screendump '+sys.argv[1]+'\r\n').encode('ascii')); time.sleep(2)
try: print(repr(s.recv(4096).decode('utf-8','replace')[-500:]))
except Exception: pass
s.close()
