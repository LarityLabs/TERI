import socket,time
from pathlib import Path
base=Path(r"D:\TERI\templeos\runs\original-templeos-fat32-helper-readback-20261128T071709-9bd174")
code=(base/"guest-include-command.txt").read_text(encoding="ascii")
symbols={" ":"spc","\"":"shift-apostrophe",":":"shift-semicolon","/":"slash",".":"dot","#":"shift-3"}
def key(c):
 if c in symbols:return symbols[c]
 if c.isalpha():return ("shift-"+c.lower()) if c.isupper() else c
 if c.isdigit():return c
 raise ValueError(repr(c))
keys=[key(c) for c in code]
s=socket.create_connection(("127.0.0.1",4459),timeout=5);s.setblocking(False)
try:
 while s.recv(8192):pass
except BlockingIOError:pass
for k in keys:
 s.sendall(("sendkey "+k+"\r\n").encode());time.sleep(.2)
 try:
  while s.recv(8192):pass
 except BlockingIOError:pass
s.sendall(("screendump "+str(base/"include-command-typed.ppm").replace("\\","/")+"\r\n").encode());time.sleep(.3);s.close()
(base/"include-keymap.txt").write_text("chars="+str(len(code))+"\nkeys="+" ".join(keys)+"\n",encoding="ascii")
print("typed",len(code),"characters")
