import socket, sys, time
port = int(sys.argv[1])
keys = sys.argv[2:]
s = socket.create_connection(('127.0.0.1', port), timeout=3)
s.settimeout(0.1)
try: s.recv(8192)
except Exception: pass
for key in keys:
    s.sendall(f'sendkey {key}\r\n'.encode('ascii'))
    time.sleep(0.20)
s.close()
