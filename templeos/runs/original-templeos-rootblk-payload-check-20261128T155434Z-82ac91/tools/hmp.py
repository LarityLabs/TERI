import socket,sys,time
p=4550; cmd=sys.argv[1]; s=socket.create_connection(('127.0.0.1',p),timeout=3); time.sleep(.1); s.settimeout(.2)
try:s.recv(8192)
except:pass
s.sendall((cmd+'\r\n').encode());time.sleep(.5)
try:s.recv(8192)
except:pass
s.close()


