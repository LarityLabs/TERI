import socket,sys,time
s=socket.create_connection(('127.0.0.1',10997),timeout=3); s.settimeout(1)
try: print(s.recv(8192).decode('utf-8','replace'))
except Exception: pass
s.sendall(f'screendump {sys.argv[1]}\r\n'.encode()); time.sleep(.5)
try: print(s.recv(8192).decode('utf-8','replace'))
except Exception: pass
s.close()
