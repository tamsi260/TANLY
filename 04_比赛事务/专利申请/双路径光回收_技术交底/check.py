from pathlib import Path
import os,pypdfium2 as pp
from PIL import Image
os.chdir(Path(__file__).parent)
a=pp.PdfDocument(str(next(Path().glob('实*.pdf'))))
img=Image.new('RGB',(900,430*((len(a)+2)//3)),'#aaa')
for i,page in enumerate(a):
 t=page.get_textpage().get_text_range()
 print(i+1,len(t),t[25:45])
 img.paste(page.render(scale=.49).to_pil(),(300*(i%3),430*(i//3)))
img.save('preview.png')
