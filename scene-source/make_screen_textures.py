"""Draw the screen and poster images used by client_changes_nov2.py into scene-source/textures/.

Run with any Python that has Pillow:  python make_screen_textures.py
The images are illustrative process data for the R&D and QA/QC laboratories (composition dashboards, an emission
spectrum, a LIMS sample list, ICP and UV-Vis software screens, a periodic table poster).
"""
import math,random
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

OUT=Path(__file__).resolve().parent/'textures';OUT.mkdir(exist_ok=True)
F='C:/Windows/Fonts/'
def font(name,size):return ImageFont.truetype(F+name,size)
BG,PANEL,EDGE,TXT,DIM=(14,24,33),(22,36,48),(44,66,84),(226,236,242),(132,156,172)
TEAL,AMBER,ROSE,LIME,SKY,VIOLET=(64,196,190),(240,176,64),(232,104,112),(150,206,96),(96,164,236),(170,136,232)
rnd=random.Random(4)

def panel(d,box,title):
 d.rounded_rectangle(box,14,fill=PANEL,outline=EDGE,width=2)
 d.text((box[0]+22,box[1]+16),title,font=font('segoeuib.ttf',30),fill=TXT)
def header(d,w,text,sub):
 d.rectangle((0,0,w,92),fill=(10,18,26));d.text((34,18),'GIGA MINES',font=font('bahnschrift.ttf',44),fill=TEAL)
 d.text((330,26),text,font=font('segoeuib.ttf',34),fill=TXT);d.text((w-520,30),sub,font=font('segoeui.ttf',28),fill=DIM)
def bars(d,box,items,unit='%',vmax=None):
 x0,y0,x1,y1=box;vmax=vmax or max(v for _,v,_ in items)*1.15;n=len(items);bw=(x1-x0)/n
 for i,(lab,v,c) in enumerate(items):
  bx=x0+i*bw+bw*.18;h=(y1-y0-60)*v/vmax
  d.rounded_rectangle((bx,y1-40-h,bx+bw*.64,y1-40),6,fill=c)
  d.text((bx,y1-34),lab,font=font('segoeuib.ttf',28),fill=TXT);d.text((bx-4,y1-82-h),f'{v:g}{unit}',font=font('segoeui.ttf',26),fill=TXT)
def lines(d,box,series,xlab,ymax=100):
 x0,y0,x1,y1=box
 for k in range(5):
  y=y1-(y1-y0)*k/4;d.line((x0,y,x1,y),fill=EDGE,width=1);d.text((x0-58,y-14),f'{int(ymax*k/4)}',font=font('segoeui.ttf',22),fill=DIM)
 for lab,c,f in series:
  pts=[(x0+(x1-x0)*t/60,y1-(y1-y0)*f(t)/ymax) for t in range(61)];d.line(pts,fill=c,width=5)
  d.text((pts[-1][0]-70,pts[-1][1]-34),lab,font=font('segoeuib.ttf',26),fill=c)
 d.text((x1-200,y1+10),xlab,font=font('segoeui.ttf',22),fill=DIM)
def save(im,name):im.save(OUT/name);print('TEXTURE',name,im.size)

# 1. R&D wall: black mass feed assay and leach recovery.
w,h=1920,1080;im=Image.new('RGB',(w,h),BG);d=ImageDraw.Draw(im)
header(d,w,'R&D  ·  BLACK MASS FEED ASSAY','Batch BM-2611-07   ·   ICP-OES')
panel(d,(30,120,1000,1050),'Feed composition (wt %)')
bars(d,(60,200,980,1030),[('Ni',18.9,TEAL),('Co',6.4,SKY),('Mn',5.8,VIOLET),('Li',3.6,LIME),('Cu',2.1,AMBER),('Al',1.7,ROSE),('Fe',0.6,DIM)])
panel(d,(1030,120,1890,600),'Leach recovery (%)')
lines(d,(1110,200,1860,560),[('Li',LIME,lambda t:98*(1-math.exp(-t/9))),('Co',SKY,lambda t:96*(1-math.exp(-t/13))),('Ni',TEAL,lambda t:94*(1-math.exp(-t/16))),('Mn',VIOLET,lambda t:91*(1-math.exp(-t/19)))],'time (min)')
panel(d,(1030,630,1890,1050),'Leach conditions')
for i,(k,v) in enumerate([('Acid','H2SO4  2.0 M'),('Reductant','H2O2  4 vol %'),('Temperature','70 °C'),('Pulp density','100 g/L'),('Agitation','400 rpm')]):
 d.text((1070,710+i*64),k,font=font('segoeui.ttf',30),fill=DIM);d.text((1400,710+i*64),v,font=font('segoeuib.ttf',30),fill=TXT)
save(im,'rd_wall_assay.png')

# 2. R&D wall: emission spectrum with element lines.
im=Image.new('RGB',(w,h),BG);d=ImageDraw.Draw(im)
header(d,w,'R&D  ·  EMISSION SPECTRUM','Sample LP-14  ·  pregnant leach solution')
panel(d,(30,120,1890,760),'Intensity (counts) vs wavelength (nm)')
x0,y0,x1,y1=90,200,1850,700;d.line((x0,y1,x1,y1),fill=EDGE,width=2)
peaks=[(231.6,'Ni',.92,TEAL),(238.9,'Co',.7,SKY),(257.6,'Mn',.64,VIOLET),(259.9,'Fe',.18,DIM),(324.7,'Cu',.4,AMBER),(396.2,'Al',.33,ROSE),(670.8,'Li',.86,LIME)]
def X(nm):return x0+(x1-x0)*(nm-200)/(700-200)
pts=[]
for px in range(x0,x1,2):
 nm=200+(px-x0)/(x1-x0)*500;v=.03+.02*rnd.random()+sum(a*math.exp(-((nm-p)/1.2)**2) for p,_,a,_ in peaks)
 pts.append((px,y1-(y1-y0)*min(v,1)))
d.line(pts,fill=(170,200,220),width=3)
for p,lab,a,c in peaks:d.text((X(p)-16,y1-(y1-y0)*a-44),lab,font=font('segoeuib.ttf',30),fill=c)
for nm in range(200,701,50):d.text((X(nm)-24,y1+10),str(nm),font=font('segoeui.ttf',22),fill=DIM)
panel(d,(30,790,1890,1050),'Concentrations (mg/L)')
for i,(el,v,c) in enumerate([('Ni','18 420',TEAL),('Co','6 210',SKY),('Mn','5 640',VIOLET),('Li','3 480',LIME),('Cu','2 030',AMBER),('Al','1 610',ROSE),('Fe','560',DIM)]):
 d.text((80+i*258,870),el,font=font('segoeuib.ttf',44),fill=c);d.text((80+i*258,940),v,font=font('segoeui.ttf',36),fill=TXT)
save(im,'rd_wall_spectrum.png')

# 3. R&D wall: process mass balance.
im=Image.new('RGB',(w,h),BG);d=ImageDraw.Draw(im)
header(d,w,'R&D  ·  HYDROMETALLURGY MASS BALANCE','Pilot run P-09  ·  100 kg black mass')
steps=[('Black mass','100 kg',DIM),('Leach','H2SO4 / H2O2',AMBER),('Purification','Cu, Al, Fe removal',ROSE),('Solvent extraction','Co / Ni / Mn',SKY),('Crystallisation','sulphates',TEAL),('Li recovery','Li2CO3',LIME)]
for i,(a,b,c) in enumerate(steps):
 x=40+i*312;d.rounded_rectangle((x,260,x+270,460),16,fill=PANEL,outline=c,width=4)
 d.text((x+20,290),a,font=font('segoeuib.ttf',30),fill=TXT);d.text((x+20,350),b,font=font('segoeui.ttf',26),fill=DIM)
 if i<5:d.polygon([(x+278,350),(x+300,360),(x+278,370)],fill=TXT)
panel(d,(40,520,940,1050),'Product (kg)')
bars(d,(70,600,920,1030),[('NiSO4',39.8,TEAL),('CoSO4',14.6,SKY),('MnSO4',15.1,VIOLET),('Li2CO3',18.2,LIME)],unit='')
panel(d,(980,520,1880,1050),'Overall recovery (%)')
bars(d,(1010,600,1860,1030),[('Ni',95.2,TEAL),('Co',96.1,SKY),('Mn',92.4,VIOLET),('Li',90.7,LIME)],vmax=110)
save(im,'rd_wall_massbalance.png')

# 4-7. Desktop software screens (16:10).
def window(title):
 im=Image.new('RGB',(1680,1050),(236,240,243));d=ImageDraw.Draw(im)
 d.rectangle((0,0,1680,46),fill=(32,52,68));d.text((18,8),title,font=font('segoeui.ttf',26),fill=(236,240,243))
 d.rectangle((0,1010,1680,1050),fill=(210,216,222));return im,d
im,d=window('LIMS  ·  Sample register  ·  QA/QC')
cols=['Sample ID','Material','Received','Test','Status'];xs=[30,300,640,900,1300]
for x,c in zip(xs,cols):d.text((x,70),c,font=font('segoeuib.ttf',26),fill=(30,40,50))
mats=['Black mass','Leach liquor','NiSO4 crystal','CoSO4 crystal','Li2CO3','Filter cake'];tests=['ICP-OES metals','Moisture','UV-Vis','XRF screen','Particle size']
for i in range(22):
 y=120+i*40;d.rectangle((20,y-4,1660,y+32),fill=(255,255,255) if i%2 else (244,247,249))
 st=rnd.choice(['Released','In test','Received','Released'])
 for x,v in zip(xs,[f'QC-{2610+i:04d}',rnd.choice(mats),f'02 Nov {8+i%3:02d}:{(i*7)%60:02d}',rnd.choice(tests),st]):d.text((x,y),v,font=font('segoeui.ttf',24),fill=(40,52,62) if v!=st else ((40,140,90) if st=='Released' else (200,130,30)))
save(im,'pc_lims.png')
im,d=window('ICP Expert  ·  Worksheet NMC-leach-0211')
for k,(el,c) in enumerate([('Ni 231.604',TEAL),('Co 238.892',SKY),('Li 670.783',LIME)]):
 x=30+k*550;d.rectangle((x,70,x+520,520),outline=(170,180,190),width=2);d.text((x+14,80),el+' nm  calibration',font=font('segoeuib.ttf',24),fill=(30,40,50))
 for j in range(5):d.ellipse((x+60+j*100-8,480-j*85-8,x+60+j*100+8,480-j*85+8),fill=c)
 d.line((x+40,500,x+500,90),fill=(60,70,80),width=2);d.text((x+300,470),'R² 0.9998',font=font('segoeui.ttf',22),fill=(60,70,80))
for i in range(10):
 y=560+i*42;d.rectangle((30,y,1650,y+36),fill=(255,255,255) if i%2 else (244,247,249))
 for x,v in zip((40,330,640,940,1240),[f'S{i+1:02d}',f'{rnd.uniform(17000,19500):.0f}',f'{rnd.uniform(5800,6600):.0f}',f'{rnd.uniform(3200,3700):.0f}','mg/L']):d.text((x,y+4),v,font=font('segoeui.ttf',24),fill=(40,52,62))
save(im,'pc_icp.png')
im,d=window('UV-Vis  ·  Scan  ·  Co(II) in sulphate matrix')
x0,y0,x1,y1=90,90,1620,960;d.rectangle((x0,y0,x1,y1),outline=(170,180,190),width=2)
pts=[(x0+(x1-x0)*t/600,y1-(y1-y0)*(.08+.75*math.exp(-((t-310)/70)**2)+.25*math.exp(-((t-80)/40)**2))) for t in range(601)];d.line(pts,fill=(200,60,80),width=4)
for k,nm in enumerate(range(300,901,100)):d.text((x0+(x1-x0)*k/6-20,y1+10),f'{nm} nm',font=font('segoeui.ttf',22),fill=(60,70,80))
save(im,'pc_uvvis.png')
im,d=window('Process data  ·  Leach trials  ·  Excel')
for i in range(26):
 for j in range(9):
  x,y=20+j*180,60+i*36;d.rectangle((x,y,x+180,y+36),outline=(206,212,218),fill=(255,255,255))
  v=['Trial','T °C','Acid M','H2O2 %','t min','Li %','Co %','Ni %','Mn %'][j] if i==0 else (f'T-{i:02d}' if j==0 else f'{rnd.uniform(60,99):.1f}')
  d.text((x+10,y+5),v,font=font('segoeuib.ttf' if i==0 else 'segoeui.ttf',22),fill=(30,40,50))
save(im,'pc_trials.png')

# 8. Periodic table poster.
im=Image.new('RGB',(1800,1100),(248,248,244));d=ImageDraw.Draw(im)
d.text((40,24),'PERIODIC TABLE OF THE ELEMENTS',font=font('bahnschrift.ttf',56),fill=(30,40,50))
rows=['H . . . . . . . . . . . . . . . . He','Li Be . . . . . . . . . . B C N O F Ne','Na Mg . . . . . . . . . . Al Si P S Cl Ar','K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr','Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe','Cs Ba La Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn','Fr Ra Ac Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og']
pal=[(250,204,160),(255,226,140),(200,226,250),(204,236,204),(236,212,236),(224,224,224)]
for r,row in enumerate(rows):
 for c,el in enumerate(row.split()):
  if el=='.':continue
  x,y=40+c*96,130+r*128;col=pal[0 if c<2 else (2 if c<12 else 3)] if el not in ('Li','Co','Ni','Mn') else (240,120,110)
  d.rectangle((x,y,x+90,y+120),fill=col,outline=(120,120,120));d.text((x+18,y+34),el,font=font('segoeuib.ttf',40),fill=(30,30,30))
save(im,'periodic_table.png')
