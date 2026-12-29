from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import zipfile,re,json
ROOT=Path(__file__).parent
z=zipfile.ZipFile(ROOT/'Texture Files.zip')
def asset(n):
 p=next(p for p in z.namelist() if p.startswith('Text/') and p.endswith(' '+n+'.png'));return Image.open(z.open(p)).convert('RGBA')
def nine(im,prefix,edge,frame=False):
 w,h=im.size
 for y,r in enumerate(['Top','','Bottom']):
  for x,c in enumerate(['Left','','Right']):
   if frame and x==y==1:continue
   n=r+c or 'Middle'
   if frame:n+='Corner' if x!=1 and y!=1 else 'Edge'
   im.alpha_composite(asset(prefix+n).resize(([edge,w-2*edge,edge][x],[edge,h-2*edge,edge][y]),Image.Resampling.LANCZOS),([0,edge,w-edge][x],[0,edge,h-edge][y]))
FONT='/usr/share/fonts/truetype/adf/AccanthisADFStd-Regular.otf'
def f(n):return ImageFont.truetype(FONT,n)
W=520;cream='#e1d7c3';gold='#e6ae70';muted='#bdb09a';yellow='#e6dc91'
def render(name,title,unique,tags,stats,body,footer=None,icon=None):
 # Measure text first, then compose original game textures at the required height.
 scratch=Image.new('RGBA',(W,1200));d=ImageDraw.Draw(scratch)
 def t(x,y,s,n=25,c=cream,anchor='lt'):d.text((x,y),s,font=f(n),fill=c,anchor=anchor)
 def line(y):
  a=asset('TooltipFrame_Divider');scratch.alpha_composite(a.resize((W-76,4)),(38,y))
  a=asset('Tooltip_DividerDeco');a.thumbnail((32,16));scratch.alpha_composite(a,(W//2-a.width//2,y+2-a.height//2))
 def para(s,y,c):
  x=38; size=26
  for word in s.split():
   width=d.textlength(word,font=f(size));space=d.textlength(' ',font=f(size))
   if x+width>W-38:x=38;y+=30
   t(x,y,word,size,yellow if re.search(r'\d',word) else c);x+=width+space
  return y+30
 if icon:
  a=Image.open(icon).convert('RGBA');a.thumbnail((72,72));scratch.alpha_composite(a,(W//2-a.width//2,24));start=108
 else:start=27
 t(W//2,start,title,36,gold if unique else cream,'mt');y=start+52
 if unique:t(38,y,'Unique Chest Armor',25,muted);y+=38
 else:
  x=38
  for i,tag in enumerate(tags):
   tw=round(d.textlength(tag,font=f(20)))+18
   a=asset('TooltipKeywordBG').resize((tw,30));scratch.alpha_composite(a,(x,y));
   if i==0:d.rectangle((x,y,x+tw-1,y+29),fill='#214321',outline='#49634b')
   t(x+tw//2,y+5,tag,20,cream,'mt');x+=tw+5
  y+=44
 line(y);y+=22
 for label,value in stats:
  t(38,y,label,25,muted);t(38+d.textlength(label,font=f(25)),y,value,25,yellow);y+=31
 if stats:y+=10
 y=para(body,y,gold if unique else cream)
 if footer:
  y+=12;line(y);y+=17;t(38,y,footer[0],22,muted);t(W-38,y,footer[1],22,muted,'rt');y+=26
 H=y+30
 im=Image.new('RGBA',(W,H));nine(im,'TooltipBaseBackground_',48)
 if unique:nine(im,'TooltipRarityBackground_Unique_',85)
 nine(im,'TooltipFrame_',19,True);im.alpha_composite(scratch.crop((0,0,W,H)))
 out=Image.new('RGBA',(W+20,H+20));out.alpha_composite(im,(10,10));out.save(ROOT/(name+'-v3.png'))
 return out
if __name__=='__main__':
 render('trample','Trample',False,['Wrath','Shapeshifting','Werebear','Mobility'],[('Generates Spirit: ','20'),('Cooldown: ','20 seconds'),('Lucky Hit Chance: ','20%')],'Shapeshift and charge forward, dealing 150% damage and Knocking Back enemies.',('Physical Damage','Druid'))
 render('insatiable-fury','INSATIABLE FURY',True,[],[],'For 4 seconds after Casting Trample, you may Cast Trample again without incurring the Cooldown. Trample additionally deals x [150 - 200%] bonus damage.')
