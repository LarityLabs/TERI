import socket,time
text='I64 n=0;U8 *p=FileRead("C:/ISOPROBE.HC",&n);Print("SIZE=%d ",n);if(p&&n>=13)Print("PREFIX=%c%c%c%c%c%c%c%c%c%c%c%c%c",p[0],p[1],p[2],p[3],p[4],p[5],p[6],p[7],p[8],p[9],p[10],p[11],p[12]);if(p)Free(p);'
mods={'"':'shift-apostrophe','(':'shift-9',')':'shift-0','&':'shift-7','*':'shift-8','%':'shift-5',':':'shift-semicolon','+':'shift-equal','>':'shift-period'}
def key(c):
    if c in mods:return mods[c]
    if c.isupper():return 'shift-'+c.lower()
    if c.islower() or c.isdigit():return c
    return {' ':'spc','/':'slash',';':'semicolon','.':'dot',',':'comma','=':'equal','[':'bracket_left',']':'bracket_right','_':'shift-minus'}[c]
keys=[key(c) for c in text]
open('evidence/preflight-command.txt','w',encoding='ascii').write(text+'\n')
open('evidence/preflight-keymap.txt','w',encoding='ascii').write('chars=%d\nkeys=%s\n'%(len(keys),' '.join(keys)))
s=socket.create_connection(('127.0.0.1',4537),timeout=3);s.settimeout(.1)
try:s.recv(8192)
except:pass
for k in keys:
    s.sendall(('sendkey '+k+'\r\n').encode());time.sleep(.025)
s.close()
