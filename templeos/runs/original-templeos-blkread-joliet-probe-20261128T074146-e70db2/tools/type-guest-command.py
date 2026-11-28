import socket,time,sys
from pathlib import Path
run=Path(__file__).resolve().parent.parent
code=(run/'evidence/guest-include-command.txt').read_text(encoding='ascii')
symbols={' ':'spc','"':'shift-apostrophe',':':'shift-semicolon','/':'slash','.':'dot','#':'shift-3',';':'semicolon'}
def key(c):
 if c in symbols:return symbols[c]
 if c.isalpha():return ('shift-'+c.lower()) if c.isupper() else c
 if c.isdigit():return c
 raise ValueError(repr(c))
s=socket.create_connection(('127.0.0.1',4473),timeout=5);s.setblocking(False)
try:
 while s.recv(8192):pass
except BlockingIOError:pass
keys=[key(c) for c in code]
for k in keys:
 s.sendall(('sendkey '+k+'\r\n').encode());time.sleep(.2)
 try:
  while s.recv(8192):pass
 except BlockingIOError:pass
(run/'evidence/guest-include-keys.txt').write_text(f'chars={len(code)}\nkeys={" ".join(keys)}\n')
s.close();print('typed',len(code),'characters')
