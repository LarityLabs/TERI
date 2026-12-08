import socket,time,sys
port=int(sys.argv[1]); s=socket.create_connection(('127.0.0.1',port),timeout=3); s.settimeout(0.5)
try: print(s.recv(4096).decode('utf-8','replace'))
except Exception: pass
s.sendall(b'quit\r\n'); time.sleep(0.3)
try: print(s.recv(4096).decode('utf-8','replace'))
except Exception: pass
s.close()
