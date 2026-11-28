from pathlib import Path
import subprocess,sys
from PIL import Image
r=Path(__file__).resolve().parent.parent
ppm=r/'evidence'/f'{sys.argv[1]}.ppm';png=ppm.with_suffix('.png')
subprocess.run([sys.executable,str(r/'tools'/'hmp.py'),f"screendump {ppm.as_posix()}"],check=True,stdout=subprocess.DEVNULL)
Image.open(ppm).save(png)
print(png)


