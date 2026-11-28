import socket,time
text='I64 n=0;U8 *p=FileRead("C:/ISOPROBE.HC",&n);if(p&&n==1273){*(p+13)=0;Print("SIZE=%d PREFIX=%s",n,p);}else Print("SIZE=%d PREFIX_TOO_SHORT",n);if(p)Free(p);'
mods={'"':'shift-apostrophe','(':'shift-9',')':'shift-0','&':'shift-7','*':'shift-8','%':'shift-5',':':'shift-semicolon','\\\\':'backslash','+':'shift-equal','{':'shift-left-bracket','}':'shift-right-bracket'}
def key(c):
    if c in mods:return mods[c]
    if c.isupper():return 'shift-'+c.lower()
    if c.islower() or c.isdigit():return c
    if c==' ':return 'spc'
    if c=='/':return 'slash'
    if c==';':return 'semicolon'
    if c=='.':return 'dot'
    if c==',':return 'comma'
    if c=='=':return 'equal'
    if c=='_':return 'shift-minus'
    raise ValueError(repr(c))
keys=[key(c) for c in text]
open('evidence/filecheck-command.txt','w',encoding='ascii').write(text+'\n')
open('evidence/filecheck-keymap.txt','w',encoding='ascii').write('chars=%d\nkeys=%s\n'%(len(keys),' '.join(keys)))
s=socket.create_connection(('127.0.0.1',4535),timeout=3);s.settimeout(.1)
try:s.recv(8192)
except:pass
for k in keys:
    s.sendall(('sendkey '+k+'\r\n').encode());time.sleep(.075)
    try:
        while s.recv(8192):pass
    except:pass
s.close()
