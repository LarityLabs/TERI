import socket,time
from pathlib import Path
r=Path(__file__).resolve().parent.parent
code=(r/'evidence/include-command-exact.txt').read_text(encoding='ascii')
symbols={' ':'spc','"':'shift-apostrophe',':':'shift-semicolon','/':'slash','.':'dot','#':'shift-3',';':'semicolon'}
def key(c):
 if c in symbols:return symbols[c]
 if c.isalpha():return ('shift-'+c.lower()) if c.isupper() else c
 if c.isdigit():return c
 raise ValueError(repr(c))
keys=[key(c) for c in code]
s=socket.create_connection(('127.0.0.1',4493),timeout=5);s.setblocking(False)
try:
 while s.recv(8192):pass
except BlockingIOError:pass
for k in keys:
 s.sendall(('sendkey '+k+'\r\n').encode());time.sleep(.25)
 try:
  while s.recv(8192):pass
 except BlockingIOError:pass
s.close()
(r/'evidence/include-keymap.txt').write_text(f'chars={len(code)}\nkeys={" ".join(keys)}\n')
print('staged',len(code),'characters; no Return sent')
