from draw import *
from collections import defaultdict
from itertools import product
FURN=F/'furn'
wood=F/'grain.jpg'
oak=wood
brass=(None,(.86,.62,.29),.22,2)
walnut=(wood,(.56,.48,.432),.36,3)
ash=(oak,(.59,.61,.62),.44,3)
def box(r,loc,sz,mat,rot=np.eye(3),uvscale=1):
 v=np.array(list(product([-.5,.5],repeat=3)))*sz
 f=[[0,1,3,2],[4,6,7,5],[0,4,5,1],[2,3,7,6],[0,2,6,4],[1,5,7,3]]
 st=[]
 for i,j,k,l in f:
  st.append([(0,0),(np.linalg.norm(v[j]-v[i])*uvscale,0),(np.linalg.norm(v[j]-v[i])*uvscale,np.linalg.norm(v[l]-v[i])*uvscale),(0,np.linalg.norm(v[l]-v[i])*uvscale)])
 return Mesh(r,v@rot.T+loc,f,st,*mat,flat=True)
def obj(r,name,mats,loc,scale=.01,angle=0,offset=V(0,0,0),pivot=None):
 d=FURN/name
 v=[];uv=[];g='';b='';parts=defaultdict(list)
 for s in (d/(name+'.obj')).read_text(errors='ignore').splitlines():
  l=s.split()
  if not l:continue
  if l[0]=='v':v.append(list(map(float,l[1:4])))
  if l[0]=='vt':uv.append(list(map(float,l[1:3])))
  if l[0]=='o':g=l[1]
  if l[0]=='usemtl':b=l[1]
  if l[0]=='f':
   p=[a.split('/') for a in l[1:]]
   parts[g,b].append(([int(a[0])-1 for a in p],[uv[int(a[1])-1] if len(a)>1 and a[1] else (0,0) for a in p]))
 p=(np.array(v)-offset)*scale@Y(angle).T+loc
 movable=[]
 for (name0,b),data in parts.items():
  f,st=zip(*data)
  mat=mats[b] if b in mats else mats['*']
  ob=Mesh(r,p,f,st,*mat,flat=name in ['wardrobe','bedsideTable2'] and 'Circle' not in name0)
  if name=='desklamp':ob.light=True
  if name0 in ['Anta.001','Circle.001_Circle.000'] and pivot is not None:
   ob.skip=True;movable.append((ob,p-pivot))
 return movable
class Room:
 def __init__(self,r):
  self.r=r
  box(r,(0,-.035,.4),(4,.06,5),(F/'rug.jpg',(.39,.43,.46),.98,7))
  plaster=(None,(.32,.47,.49),.93,6)
  box(r,(0,1.5,-1.11),(4,3,.04),plaster)
  for k in [-1,1]:
   box(r,(k*1.96,1.5,.52),(.04,3,4.0),plaster)
  box(r,(0,1.5,2.47),(4,3,.04),plaster)
  box(r,(0,.07,-1.06),(4,.14,.04),ash)
  box(r,(0,.145,-1.055),(4,.012,.06),ash)
  self.pivot=V(.212,.009,-.471)+V(44.705,0,0)*.0095
  self.door=obj(r,'wardrobe',{'Wood':walnut,'Plastic':brass},V(.212,.009,-.471),.0095,0,V(0,0,64.8),self.pivot)
  box(r,(.426,.86,-.862),(.42,1.06,.011),(None,(.066,.054,.049),.8,9))
  obj(r,'bedsideTable2',{'bed_venge':ash,'*':brass},V(-.437,-.004,-.134),.0102,7)
  obj(r,'desklamp',{'Material':brass,'Material.002':(None,(1.,1.,1.),.52,4)},V(-.418,.474,-.125))
  obj(r,'bed2',{'structure':walnut,'sheet':(None,(.35,.48,.61),.95,5),'*':(None,(.74,.79,.77),.95,5)},V(-1.186,.0,.016),.008,0,V(110,0,0))
  obj(r,'teddyBear',{'teddy':(FURN/'teddyBear/teddy.jpg',(.94,.84,.75),.95,5),'eyes':(None,(.14,.095,.049),.18,8)},V(.036,.06,-.123),.0078,-11)
  obj(r,'basketball',{'*':(FURN/'basketball/Basketball-ColorMap.jpg',(.96,.83,.65),.76,0)},V(.257,.098,-.19),.008)
  obj(r,'caballito',{'Madera':walnut,'*':(None,(.74,.34,.16),.48,3),'C3':(None,(.83,.69,.44),.51,3),'X':(None,(.12,.21,.33),.65,3)},V(.68,.0,.048),.0075,25,V(24,0,-19))
  for i,color in enumerate([(.20,.38,.48),(.55,.17,.10),(.29,.43,.35)]):
   p=V(-.308,.484+i*.030,.015);a=Y(-7+i*9)
   box(r,p,(.122,.024,.161),(None,(.8,.76,.60),.82,5),a)
   for s in [-1,1]:box(r,p+V(0,.013*s,0),(.129,.003,.165),(None,color,.64,5),a)
   box(r,p+a@V(.063,0,0),(.005,.028,.166),(None,color,.68,5),a)
  for i in range(4):
   box(r,(-.96+i*.097,1.225,-1.05),(.087,.36,.009),ash)
  for k in range(2):
   for i in range(2):
    box(r,(1.923,1.25+.59*i,.12+.39*k),(.02,.55,.35),(None,(.72,.84,.94),.18,8))
 def pose(self,angle):
  for ob,p in self.door:ob.update(p@Y(angle).T+self.pivot)
if __name__=='__main__':
 r=Renderer(1080);room=Room(r);room.pose(25)
 d=r.render(V(.185,.88,1.63),V(-.025,.525,.19),53,V(0,1,0),0)
 Image.frombytes('RGB',r.dim,d).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(Path('../review/01-room.jpg'),quality=96)
