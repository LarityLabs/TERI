import socket,time
from pathlib import Path
r=Path(__file__).resolve().parent.parent
command=(r/'evidence'/'runfile-command.txt').read_text(encoding='ascii').strip()
symbols={' ':'spc','(':'shift-9',')':'shift-0','"':'shift-apostrophe',':':'shift-semicolon','/':'slash','.':'dot',';':'semicolon'}
def key(c):
 if c in symbols:return symbols[c]
 if c.isalpha():return ('shift-'+c.lower()) if c.isupper() else c
 if c.isdigit():return c
 raise ValueError(repr(c))
keys=[key(c) for c in command]
(r/'evidence'/'runfile-keymap.txt').write_text(f'chars={len(command)}\nkeys={" ".join(keys)}\n',encoding='ascii')
s=socket.create_connection(('127.0.0.1',4533),timeout=5);s.setblocking(False)
try:
 while s.recv(8192):pass
except BlockingIOError:pass
for k in keys:
 s.sendall(('sendkey '+k+'\r\n').encode());time.sleep(.2)
 try:
  while s.recv(8192):pass
 except BlockingIOError:pass
s.close()
print('staged',len(command),'characters; no Return sent')

