from pathlib import Path
import subprocess,sys
run=Path(__file__).resolve().parent.parent;ppm=run/'evidence'/f'{sys.argv[1]}.ppm';png=ppm.with_suffix('.png')
subprocess.run([sys.executable,str(run/'tools'/'hmp.py'),'4551',f'screendump {ppm.as_posix()}'],check=True,stdout=subprocess.DEVNULL)
from PIL import Image
Image.open(ppm).save(png);print(png)
