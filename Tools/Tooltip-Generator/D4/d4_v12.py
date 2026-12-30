from d4_v3 import asset,nine,ROOT
from PIL import Image,ImageDraw,ImageFont
import re,json,zipfile,shutil
P=ROOT/'d4_v12_assets';P.mkdir(exist_ok=True)
F='/usr/share/fonts/truetype/paratype/'
def f(n,b=False,italic=False):return ImageFont.truetype(F+('PTF56F.ttf' if italic else 'PTF75F.ttf' if b else 'PTF55F.ttf'),n)
C='#d5c7ae'; N='#c5c1b8'; Y='#e8e681'; G='#e6bb74'; WHITE='#e5e1d5'; ORANGE='#ef902e'; PURPLE='#c0afe9'
rows=[]
z=zipfile.ZipFile(ROOT/'d4-batch-icon-candidates.zip'); e=zipfile.ZipFile(ROOT/'d4-exact-icon-review.zip')
selected={'Insatiable Fury':(e,'icons/insatiable-fury.png'),'The Hemat Stone':(e,'icons/the-hemat-stone.png'),'Litany of Sable':(e,'icons/litany-of-sable.png'),'Terror Demon':(e,'icons/terror-demon.png'),'Inexorable Reaper':(e,'icons/inexorable-reaper.png'),'Aspect of Metamorphosis':(e,'icons/aspect-of-metamorphosis.png'),'Dread Claws':(z,'dread-claws-0.png'),'Nether Step':(z,'nether-step-0.png'),'Sever':(z,'sever-0.png'),'Flay':(z,'flay-0.png'),'Ritualist Shard':(z,'ritualist-shard-3.png')}
def get(title):
 a,b=selected[title];return Image.open(a.open(b)).convert('RGBA')
KEYS=r'\b(?:Overpower|Hexed|Hex|Volatility|Shadowform|Stealth|Vampiric Curse)\b'
# Keep spaces and punctuation in the shaped line. Colored runs use a common baseline,
# and each x coordinate is measured from the whole prefix rather than added word widths.
def layout(d,s,font,width):
 lines=[]
 for p in s.split('\n'):
  if not p: lines.append('');continue
  line=''
  for word in p.split():
   trial=(line+' '+word).strip()
   if line and d.textlength(trial,font=font)>width:lines.append(line);line=word
   else:line=trial
  lines.append(line)
 return lines

def paint(d,x,baseline,line,font,color,accent,under=True,rolls=False):
 pattern=r'\[[0-9.]+\s*[-–]\s*[0-9.]+\]|'+KEYS+r'|\d[\d,.]*(?:%|\b)'
 runs=[];pos=0
 for m in re.finditer(pattern,line):
  if m.start()>pos:runs.append((pos,m.start(),color,False))
  v=m.group();key=bool(re.fullmatch(KEYS,v));runs.append((m.start(),m.end(),WHITE if key else PURPLE if rolls and v.startswith('[') else accent,under and key));pos=m.end()
 if pos<len(line):runs.append((pos,len(line),color,False))
 for a,b,c,u in runs:
  xx=x+d.textlength(line[:a],font=font); end=x+d.textlength(line[:b],font=font)
  d.text((xx,baseline),line[a:b],font=font,fill=c,anchor='ls')
  if u:d.line((xx,baseline+3,end,baseline+3),fill=c,width=1)

def render(num,cl,title,kind,tags,stats,body,url,footer='',note='',sub=''):
 W=598 if kind!='Skill' else 578; layer=Image.new('RGBA',(W,2400));d=ImageDraw.Draw(layer);unique=kind=='Unique'; aspect=kind=='Legendary';mechanic=title in ('Ritualist Shard','Abyssal Fragment');top=title in selected and not mechanic and not unique;panel_y=46 if top else 6;left=38 if kind!='Skill' else 47;right=W-left
 def t(x,y,s,n=26,c=N,b=False,a='ls',italic=False):d.text((x,y),s,font=f(n,b,italic),fill=c,anchor=a)
 def div(y,half=False):
  w=230 if half else W-136;x=left if half else (W-w)//2;layer.alpha_composite(asset('TooltipFrame_Divider').resize((w,4)),(x,y+5));layer.alpha_composite(asset('Tooltip_DividerDeco').resize((34,13)),(x+w-20 if half else W//2-17,y))
 def para(y,s,c=N,n=26,x=None,edge=None,italic=False,accent=G,rolls=False,under=True):
  x=left if x is None else x;edge=right if edge is None else edge;ft=f(n,italic=italic)
  for line in layout(d,s,ft,edge-x):
   if not line:y+=17;continue
   assert d.textlength(line,font=ft)<=edge-x+1,(title,line)
   paint(d,x,y,line,ft,c,accent,under,rolls);y+=33 if n>=25 else 29
  return y
 def framed_icon(icon):
  frame=asset('IconFrame_Square').resize((98,98));layer.alpha_composite(frame,(W//2-49,5));icon.thumbnail((78,78));layer.alpha_composite(icon,(W//2-icon.width//2,54-icon.height//2))
 def marker(x,y,star=False,color=G):
  if star:
   import math
   pts=[(x+math.cos(i*math.pi/8-math.pi/2)*(9 if i%2==0 else 4),y+math.sin(i*math.pi/8-math.pi/2)*(9 if i%2==0 else 4)) for i in range(16)]
   d.polygon(pts,fill=color)
  else:layer.alpha_composite(asset('Bullet_Tooltip').resize((14,18)),(x-7,y-9))
 def bullet(y,s,c=N,star=False):
  marker(left+9,y-9,star,("#aa886a" if star else "#87837c") if unique else G);return para(y,s,c,x=left+33,accent=PURPLE if star else N if unique else G,rolls=star)
 if unique:
  artwork=get(title);artwork.thumbnail((105,138));layer.alpha_composite(artwork,(W-24-artwork.width,15))
  # Unique title is left-aligned and uppercase; use PT Serif, not unlicensed game font.
  name=title.upper();n=29
  while d.textlength(name,font=f(n,True))>W-168:n-=1
  t(left,58,name,n,"#d7ad83",True);t(left,92,sub,25,"#bf9d7c");t(left,125,'900 Item Power' if title=='Litany of Sable' else '850 Item Power',25,N)
  y=146;div(y,True);y+=39
  if title=='Litany of Sable':
   t(left,y,'1,728 Damage Per Second',27,WHITE,True);y+=37
   y=para(y,'[1,152 - 1,728] Damage per Hit\n1.20 Attacks per Second (Very Fast)',x=left+24,accent=N)
   y=bullet(y,'+3 to Dread Claws [2 - 3]');body='Dread Claws deals 120%[x] [100 - 120]% increased damage and additional claws fire out when you gain a stack of Shadowform. Gaining more than one stack at once will fire a full Dread Claws.'
  elif title=='Insatiable Fury':
   y=bullet(y,'+[2 - 3] to Trample');y=bullet(y,'+[83 - 99] Willpower');y=bullet(y,'+[1,016 - 1,225] Maximum Life');y=bullet(y,'+[1,561 - 1,962] Armor');body='For 4 seconds after Casting Trample, you may Cast Trample again without incurring the Cooldown. Trample additionally deals [150 - 200]%[x] bonus damage.'
  else:
   t(left,y,'157 All Resist',26,N);y+=33;y=bullet(y,'+[1 - 2] to Occult Skills');y=bullet(y,'+[6.5 - 8.5]% Critical Strike Chance');y=bullet(y,'x[26 - 50]% Critical Strike Damage Multiplier');y=bullet(y,'+[1,526 - 1,830] Maximum Life');body='Bonuses from Command Valloch and the Ritualist Shard and its Fragments have [77 - 154]%[+] increased Potency. Your Occult Skills deal [40 - 60]%[x] increased damage.'
  y=bullet(y,body,'#d6aa79',True)
  if title=='Litany of Sable':
   d.ellipse((left,y-25,left+26,y+1),outline='#8e8880',width=2);t(left+34,y,'Empty Socket',25,'#8e8880');y+=43
   y=para(y,'“Adiya shrouded herself in shadow and walked amongst men. From her countless mouths poured the song of the abyss. Its sound drowned the mind in fog as she came to feed.” -Annals of Hadal','#938e86',24,italic=True,accent='#938e86');drop='Astaroth';url='User in-game Litany of Sable screenshot'
  elif title=='Insatiable Fury':drop='Andariel';url='https://db.duskforge.gg/d4/item/insatiable-fury-00m1nix'
  else:drop='Bartuc';url='https://db.duskforge.gg/d4/item/the-hemat-stone-08lprwi'
  y+=12;t(right,y,cl,25,N,a='rs');y+=20;div(y);y+=39;t(left,y,'Drops from:',25,N);y+=34;marker(left+14,y-9);t(left+32,y,drop,25,N);y+=10
 elif kind=='Variant':
  # Dedicated variant header: diamond frame, upright cropped original artwork.
  from PIL import ImageChops
  frame=asset('IconFrame_Square').resize((72,72),Image.Resampling.LANCZOS).rotate(45,Image.Resampling.BICUBIC,expand=True)
  layer.alpha_composite(frame,(W//2-frame.width//2,0))
  icon=get(title).resize((78,78),Image.Resampling.LANCZOS)
  mask=Image.new('L',(78,78));ImageDraw.Draw(mask).polygon([(39,2),(75,39),(39,75),(2,39)],fill=255)
  icon.putalpha(ImageChops.multiply(icon.getchannel('A'),mask));layer.alpha_composite(icon,(W//2-39,12))
  t(W//2,132,sub,26,N,a='ms');t(W//2,182,title,31,WHITE,True,'ms');div(212);y=259
  y=para(y,body,accent=G)
  y+=10;t(left,y,'You may only select one modifier.',25,'#b77c45');y+=12
 elif aspect:
  # Mobility: original circular artwork, square holder. Screenshot is the source of roll and damage example.
  framed_icon(get(title));t(W//2,138,title,30,ORANGE,True,'ms');t(W//2,172,'Legendary Aspect',26,ORANGE,a='ms');div(187);y=234
  marker(left+12,y-9,True,ORANGE);y=para(y,"Evade transforms you into a cloud of bats, dealing 3,456 Physical damage and inflicting Vampiric Curse to enemies in your path. Evade's Cooldown is increased by [4.0 - 10.0] seconds.",ORANGE,x=left+39,accent=PURPLE,rolls=True);url='User in-game Aspect of Metamorphosis screenshot'
 else:
  if top:framed_icon(get(title));y=154
  else:y=75
  size=33 if not mechanic else 30
  while d.textlength(title,font=f(size,True))>W-80:size-=1
  t(W//2,y,title,size,WHITE,True,'ms');y+=25
  if sub and not mechanic:y+=20;t(W//2,y,sub,24,C,a='ms');y+=23
  if tags:
   x=left
   for i,tag in enumerate(tags):
    w=int(d.textlength(tag,font=f(25)))+28
    if x+w>right:x=left;y+=54
    layer.alpha_composite(asset('TooltipKeywordBG').resize((w,45)),(x,y))
    if i==0 and kind=='Skill':layer.alpha_composite(Image.new('RGBA',(w,45),(0,90,0,100)),(x,y))
    t(x+w//2,y+32,tag,25,C,a='ms');x+=w+8
   y+=53
  if mechanic:div(y);y+=43
  else:y+=21
  for label,val in stats:
   t(left,y,label,26,C);paint(d,left+d.textlength(label,font=f(26)),y,val,f(26),N,Y);y+=33
  y=para(y,body,accent=G if mechanic else Y)
  if title=='Ritualist Shard':
   y-=7;div(y);y+=19;icon=get(title);icon.thumbnail((58,58));layer.alpha_composite(icon,(left+18,y));t(left+96,y+39,'Grants the Summon Valloch skill.',26,N);y+=58
  if footer:
   y+=4;layer.alpha_composite(asset('Tooltip_DividerDecoRightHalf').resize((247,12)),(W-296,y));y+=35;t(right,y,footer,26,N,a='rs');y+=12
 bounds=layer.getbbox(); H=max(panel_y+100,bounds[3]+32);im=Image.new('RGBA',(W,H));panel=Image.new('RGBA',(W-12,H-panel_y-6));nine(panel,'TooltipBaseBackground_',48)
 if unique or aspect:
  nine(panel,'TooltipRarityBackground_'+kind+'_',85)
  # Grade only the rarity background, before frame, icons and lettering.
  # Preserve original texture detail and alpha around the panel edges.
  from PIL import ImageOps
  alpha=panel.getchannel('A')
  gray=panel.convert('L')
  if unique:
   graded=ImageOps.colorize(gray,black='#191918',white='#c5aa91',mid='#353431',midpoint=108)
  else:
   graded=ImageOps.colorize(gray,black='#0e0d0c',white='#e5a04c',mid='#492419',midpoint=108)
   glow=Image.new('L',(1,panel.height))
   depth=min(320,round(panel.height*.45))
   glow.putdata([round(155*max(0,1-y/depth)**2) for y in range(panel.height)])
   graded=Image.composite(Image.new('RGB',panel.size,'#62200b'),graded,glow.resize(panel.size))
  graded.putalpha(alpha)
  panel=graded
 nine(panel,'TooltipFrame_',19,True);im.alpha_composite(panel,(6,panel_y));im.alpha_composite(layer.crop((0,0,W,H)))
 fn=f'{num:02d}_{cl.lower()}_{re.sub(r"[^a-z0-9]+","-",title.lower()).strip("-")}.png';im.save(P/fn)
 rows.append(dict(file=fn,name=title,character_class=cl,source=url,recreated=True,status='review preview',icon=selected[title][1] if title in selected else None,notes=note+(' Illustrative build-informed affix choices; ranges verified for 850 item power, exact guide slot selections not accessible; no actual roll implied.' if unique and title!='Litany of Sable' else '')+(' Screenshot-derived values.' if title in ('Litany of Sable','Aspect of Metamorphosis','Terror Demon') or mechanic else ' Prior V8 data retained except updated unique item records; verify before use.')))
shutil.copyfile(ROOT/'d4_v7_batch/02_druid_trample.png',P/'02_druid_trample.png');rows.append(dict(file='02_druid_trample.png',name='Trample',source='User screenshot',status='approved V7 style; learning status omitted',recreated=True))
render(1,'Druid','Insatiable Fury','Unique',[],[], 'For 4 seconds after Casting Trample, you may Cast Trample again without incurring the Cooldown. Trample additionally deals x [150 - 200%] bonus damage.','https://diablo4.gg/items/insatiable-fury/',sub='Ancestral Unique Chest Armor')
render(5,'Warlock','The Hemat Stone','Unique',[],[],'Bonuses from Command Valloch and the Ritualist Shard and its Fragments have + [51 - 103%] increased Potency. Your Occult Skills deal x [27 - 40%] increased damage.','https://diablo4.gg/items/the-hemat-stone',sub='Unique Amulet')
render(6,'Warlock','Litany of Sable','Unique',[],[],'Dread Claws deals [100 - 120]%[x] increased damage and additional claws fire out when you gain a stack of Shadowform. Gaining more than one stack at once will fire a full Dread Claws.','https://db.duskforge.gg/d4/item/litany-of-sable-0ww2ebi',sub='Ancestral Unique Dagger')
render(7,'Warlock','Dread Claws','Skill',['Core','Greater Demon'],[('Wrath Cost: ','30'),('Lucky Hit Chance: ','15%')],'Burst forth 4 shadowy claws, each dealing 70% damage.','https://d4guides.gg/en/database/skills/dread-claws')
render(8,'Warlock','Terror Demon','Variant',[],[],"Metamorphosis becomes an Abyss Skill that does not replace any Skills and lasts for 15.00 seconds. Metamorphosis grants 4 Shadowform stacks every second and Abyss Skills do not break its Stealth while active. Metamorphosis now has a 36 second Cooldown which starts immediately.",'User in-game Terror Demon screenshot',note='Exact screenshot transcription; dedicated variant template.',sub='Metamorphosis')
render(9,'Warlock','Nether Step','Skill',['Defensive'],[('Cooldown: ','12 seconds')],'Step through the shadows of Hell to emerge at the target location, gaining 4 stacks of Shadowform as well as x50% increased Movement Speed which decays over 4 seconds.','https://diablo4.gg/skills/')
render(10,'Necromancer','Sever','Skill',['Core','Darkness'],[('Essence Cost: ','20')],'A specter of you charges forward, dealing 60% damage, then attacks with its scythe, dealing 100% damage.','https://d4guides.gg/en/database/skills/sever',footer='Shadow Damage')
render(13,'Necromancer','Inexorable Reaper','Variant',[],[],'Sever is also a Mobility Skill that dashes you forward to attack instead.','https://www.wowhead.com/diablo-4/skill/inexorable-reaper-481785?mod=2',note='Variant layout and modifier restriction inferred from Terror Demon; exact wording and footer require verification.',sub='Sever')
render(11,'Spiritborn','Aspect of Metamorphosis','Legendary',[],[],'Evade transforms you into a cloud of bats, dealing [X] Physical damage and inflicting Vampiric Curse to enemies in your path. Evade’s Cooldown is increased by [10 - 4] seconds.','https://diablo4.gg/aspects/',note='Candidate for requested Spiritborn mechanic; does not explain animation bug. Damage is variable.',sub='Mobility Aspect')
render(12,'Barbarian','Flay','Skill',['Basic','Bleed','Slashing','Martial'],[('Generate Fury: ','15')],'Flay the enemy, dealing 5.5% damage and inflicting 115% Bleeding damage over 5 seconds.','https://d4guides.gg/en/database/skills/flay',footer='Physical Damage')
render(3,'Warlock','Ritualist Shard','Mechanic',[],[],"Occult Skills deal 3.5%[x] increased damage per 1 stack of Overpower and gain 10%[+] increased Size per 2 stacks of Overpower.\n\nWith at least 4 stacks of Overpower, Occult Abyss Skills apply 1 additional Hex to enemies on hit, and Occult Hellfire Skills have a 30% chance to grant Volatility for 4 seconds when Cast.",'User in-game screenshot')
render(4,'Warlock','Abyssal Fragment','Mechanic',[],[],"Hex stacks up to a maximum of 4. When a target gains 4 stacks, 25% of the Occult Abyss Skill damage dealt to the target echoes after 4 seconds and removes all stacks of Hex.\n\nCasting Command Valloch now causes Hexed enemies to instantly take 100% of the Occult Abyss Skill damage and killing enemies reduces your active Occult Abyss Skill Cooldowns by 0.5 seconds while you've siphoned its power.",'User in-game screenshot')
old=ROOT/'d4_v10_assets'
old_rows={r['file']:r for r in json.loads((old/'manifest.json').read_text())}
for i,r in enumerate(rows):
 if r['name'] in ('Terror Demon','Inexorable Reaper','Ritualist Shard','Abyssal Fragment','Trample'):
  shutil.copyfile(old/r['file'],P/r['file']);rows[i]=old_rows[r['file']]
# Preserve all approved Trample foreground pixels; remove 40 px of empty lower padding.
tr=P/'02_druid_trample.png'; src=Image.open(tr).convert('RGBA'); cut_top,cut_bottom=512,552
short=Image.new('RGBA',(src.width,src.height-(cut_bottom-cut_top)))
short.paste(src.crop((0,0,src.width,cut_top)),(0,0));short.paste(src.crop((0,cut_bottom,src.width,src.height)),(0,cut_top));short.save(tr)
for r in rows:
 if r['name']=='Trample':r['notes']='V12: removed 40 pixels of empty padding below Physical Damage; preserved existing icon, text and frame.'
 if r['name']=='Insatiable Fury':
  r['guide']='https://mobalytics.gg/diablo-4/builds/druid-trample-endgame-build-guide';r['additional_guide']='https://mobalytics.gg/diablo-4/builds/druid-build-trampleslide-screamheart';r['affix_sources']=['https://db.duskforge.gg/d4/affix/willpower-1bl6fho','https://db.duskforge.gg/d4/affix/maximum-life-1vstodl','https://db.duskforge.gg/d4/affix/armor-0gvpvvy']
 if r['name']=='The Hemat Stone':
  r['guide']='https://mobalytics.gg/diablo-4/builds/warlock-umbral-chains-endgame-build-guide';r['affix_sources']=['https://db.duskforge.gg/d4/affix/critical-strike-chance-11ury37','https://db.duskforge.gg/d4/affix/critical-strike-damage-multiplier-196kl84','https://db.duskforge.gg/d4/affix/maximum-life-1x9vbcj']
 if r['name']=='Litany of Sable':r['guide']='https://mobalytics.gg/diablo-4/builds/warlock-dread-claws';r['notes']='User screenshot affixes retained; guide confirms item selection. Item Power to DPS spacing reduced.'
(P/'manifest.json').write_text(json.dumps(sorted(rows,key=lambda r:r['file']),indent=2))
# Review sheet, with original-size cards arranged in four columns.
files=sorted(P.glob('*.png')); thumbs=[]
for path in files:
 im=Image.open(path).convert('RGBA');im.thumbnail((300,460));thumbs.append(im)
sheet=Image.new('RGB',(1280,500*((len(thumbs)+3)//4)), '#202020')
for i,im in enumerate(thumbs):
 x=(i%4)*320+(320-im.width)//2;y=(i//4)*500+10;sheet.paste(im,(x,y),im)
sheet.save(ROOT/'d4-v12-contact-sheet.png')
with zipfile.ZipFile(ROOT/'Goblin_Inc_D4_V12_assets.zip','w',zipfile.ZIP_DEFLATED) as out:
 for p in sorted(P.iterdir()):out.write(p,p.name)

 out.write(ROOT/'d4-v12-contact-sheet.png','contact-sheet.png')
 out.write(ROOT/'d4_v12.py','d4_v12.py')
