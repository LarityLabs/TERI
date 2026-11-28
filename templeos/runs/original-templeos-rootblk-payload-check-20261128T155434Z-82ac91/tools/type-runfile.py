import socket,time
text='RunFile("C:/ISOPROBE.HC");'
mods={'"':'shift-apostrophe',':':'shift-semicolon','(':'shift-9',')':'shift-0'}
def key(c):
    if c in mods:return mods[c]
    if c.isupper():return 'shift-'+c.lower()
    return {'/':'slash','.':'dot',';':'semicolon'}[c] if not c.islower() else c
keys=[key(c) for c in text]
open('evidence/runfile-command.txt','w',encoding='ascii').write(text+'\n')
open('evidence/runfile-keymap.txt','w',encoding='ascii').write('chars=%d\nkeys=%s\n'%(len(keys),' '.join(keys)))
s=socket.create_connection(('127.0.0.1',4550),timeout=3);s.settimeout(.1)
try:s.recv(8192)
except:pass
for k in keys:
    s.sendall(('sendkey '+k+'\r\n').encode());time.sleep(.05)
s.close()


