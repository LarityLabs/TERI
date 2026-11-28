import socket,time,sys
from pathlib import Path
run=Path(__file__).resolve().parent.parent; name=sys.argv[1]; text=(run/'evidence'/f'{name}-command.txt').read_text(encoding='ascii').rstrip('\n'); port=4551
mods={'"':'shift-apostrophe','(':'shift-9',')':'shift-0','&':'shift-7','*':'shift-8','%':'shift-5',':':'shift-semicolon','>':'shift-period','[':'bracket_left',']':'bracket_right','_':'shift-minus'}
def key(c):
 if c in mods:return mods[c]
 if c.isupper():return 'shift-'+c.lower()
 if c.islower() or c.isdigit():return c
 return {' ':'spc','/':'slash',';':'semicolon','.':'dot',',':'comma','=':'equal'}[c]
keys=[key(c) for c in text]
(run/'evidence'/f'{name}-keymap.txt').write_text(f'chars={len(keys)}\nkeys='+ ' '.join(keys)+'\n',encoding='ascii')
s=socket.create_connection(('127.0.0.1',port),timeout=3);s.settimeout(.1)
try:s.recv(8192)
except Exception:pass
for k in keys:s.sendall(('sendkey '+k+'\r\n').encode());time.sleep(.04)
s.close();print(f'staged {len(keys)} keys')
