import socket,time,sys
from pathlib import Path
host='127.0.0.1'; port=10999
s=socket.create_connection((host,port),timeout=3); s.settimeout(.5)
try: banner=s.recv(4096).decode('utf-8','replace')
except Exception: banner=''
log=['HMP banner: '+repr(banner)]
def send(line, wait=.2):
 s.sendall((line+'\r\n').encode('ascii')); time.sleep(wait)
 try: out=s.recv(8192).decode('utf-8','replace')
 except Exception: out=''
 log.append(line+' => '+repr(out))
def keys(seq, delay=.15):
 for k in seq.split():
  send('sendkey '+k,delay)
def shot(path):
 send('screendump '+str(path),.6)
keys('n ret n ret',.8)
shot(Path(sys.argv[1]).resolve())
keys('shift-m o u n t semicolon ret',.4)
keys('c ret ret 1 ret ret',.5)
shot(Path(sys.argv[2]).resolve())
keys('shift-r u n shift-f i l e shift-9 shift-apostrophe shift-c shift-semicolon slash shift-t shift-l shift-m shift-t shift-e shift-s shift-t dot shift-h shift-c shift-apostrophe shift-0 semicolon',.12)
time.sleep(.5)
shot(Path(sys.argv[3]).resolve())
s.close()
Path(sys.argv[4]).write_text('\n'.join(log)+'\n',encoding='utf-8')
