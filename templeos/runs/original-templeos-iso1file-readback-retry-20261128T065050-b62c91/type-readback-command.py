import socket,time
from pathlib import Path
base=Path(r"D:\TERI\templeos\runs\original-templeos-iso1file-readback-retry-20261128T065050-b62c91")
code=(base/"guest-readback-command.txt").read_text(encoding="ascii")
symbols={" ":"spc","\"":"shift-apostrophe","'":"apostrophe",";":"semicolon",",":"comma","(":"shift-9",")":"shift-0","*":"shift-8","/":"slash","&":"shift-7","%":"shift-5","<":"shift-comma",">":"shift-dot","^":"shift-6","{":"shift-bracketleft","}":"shift-bracketright","[":"shift-bracketleft","]":"shift-bracketright","=":"equal","+":"shift-equal","-":"minus","_":"shift-minus",".":"dot",":":"shift-semicolon"}
def key(c):
 if c in symbols:return symbols[c]
 if c.isalpha():return ("shift-"+c.lower()) if c.isupper() else c
 if c.isdigit():return c
 raise ValueError(repr(c))
keys=[key(c) for c in code]
s=socket.create_connection(("127.0.0.1",4455),timeout=5);s.setblocking(False)
try:
 while s.recv(8192):pass
except BlockingIOError:pass
for k in keys:
 s.sendall(("sendkey "+k+"\r\n").encode("ascii"));time.sleep(.12)
 try:
  while s.recv(8192):pass
 except BlockingIOError:pass
s.sendall(("screendump "+str(base/"readback-command-typed.ppm").replace("\\","/")+"\r\n").encode("ascii"));time.sleep(.4);s.close()
(base/"typed-readback-keymap.txt").write_text("chars="+str(len(code))+"\nkeys="+" ".join(keys)+"\n",encoding="ascii")
print("typed",len(code),"characters")


