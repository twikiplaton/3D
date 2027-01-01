from tailoring import fit_shirt,fit_pants
from draw import *
from detail import refine,strands
from vorontsov import BASE,WEIGHTS,joint,target,proxy,faces,uvs,TEX
from scipy.sparse import csr_matrix
from scipy.spatial.transform import Rotation
from scipy.interpolate import PchipInterpolator
I=np.eye(3)
def ease(t,a,b):
 u=min(1,max(0,(t-a)/(b-a)));return u*u*(3-2*u)
def pulse(t,a,b,c,d):return ease(t,a,b)-ease(t,c,d)
def swing(a,b):
 a,b=unit(a),unit(b);c=np.cross(a,b);D=a@b
 if D<-.99999:return Rotation.from_rotvec(unit(np.cross(a,V(0,0,1)))*pi).as_matrix()
 return I+skew(c)+skew(c)@skew(c)/max(1.e-7,1+D)
def skew(x):
 a,b,c=x;return np.array([[0,-c,b],[c,0,-a],[-b,a,0]])
def frame(a,b):
 b=unit(b);c=unit(np.cross(a,b));return np.array([np.cross(b,c),b,c]).T
def rotmix(a,b,u):return Rotation.from_rotvec(Rotation.from_matrix(b@a.T).as_rotvec()*u).as_matrix()@a
def xf(R,orig,dest):return np.column_stack((R,dest-R@orig))
def app(A,x):return A[:,:3]@x+A[:,3]
def track(points):
 a=np.array(points);return PchipInterpolator(a[:,0],a[:,1:],axis=0)
# Jaw aperture, rounding, lateral spread and lip compression.
visemes=track([
 (0,.045,0,0,0),(.13,0,0,0,.53),(.22,.235,.06,.11,0),(.35,.20,.05,.08,0),(.455,0,0,0,.55),(.58,.029,0,0,0),
 (.805,0,.08,0,.68),(.91,.132,.26,0,0),(.996,.059,0,.08,0),(1.082,.16,0,.27,0),(1.21,.066,.17,0,0),(1.308,.09,0,.31,0),(1.375,.002,0,0,.6),(1.46,.12,.0,.31,0),(1.56,.172,.0,.2,0),(1.642,.054,.0,.03,0),(1.73,.16,.04,.08,0),(1.82,.072,.17,0,0),(1.92,.131,.45,.0,0),(2.001,.055,.24,0,0),(2.09,.095,.41,0,0),(2.211,.027,.03,0,0),
 (2.42,.047,.1,0,0),(2.52,.154,.27,0,0),(2.65,.057,.05,.0,0),(2.746,.131,.07,.0,0),(2.84,.054,.03,0,0),(2.975,.158,.0,.25,0),(3.092,.00,.01,0,.67),(3.20,.18,.16,.0,0),(3.309,.072,.04,.0,0),(3.54,.015,0,0,0),(4.51,.04,.03,.0,0),(5.58,.07,.05,.0,0),
 (5.75,.156,.31,.0,0),(5.89,.063,.12,.03,0),(6.002,.128,.06,.18,0),(6.09,.068,.27,0,0),(6.168,.19,.0,.12,0),(6.25,.029,0,.11,0),(6.326,0,.05,0,.6),(6.391,.108,.25,0,0),(6.456,0,.02,0,.6),(6.54,.195,.04,.05,0),(6.643,.05,.21,0,0),(6.744,.14,0,.21,0),(6.84,.056,0,0,0),
 (7.78,.135,0,0,0),(8.088,0,.01,0,.59),(8.24,.25,.0,.12,0),(8.42,.217,.02,.08,0),(8.58,0,.0,0,.6),(8.704,.043,0,0,0),
 (8.928,0,.0,0,.68),(9.034,.42,0,.14,0),(9.25,.5,0,.18,0),(9.415,0,0,0,.7),(9.497,.11,.0,.13,0),(9.61,.32,0,.3,0),(9.75,.14,.1,0,0),(9.87,.13,.265,.0,0),(10.003,.271,.01,.36,0),(10.143,.26,.0,.37,0),(10.278,.12,.0,.2,0),(11,.09,0,0,0)])
names=list(WEIGHTS);indices={n:i for i,n in enumerate(names)}
rows=[(i,k,w) for k,n in enumerate(names) for i,w in WEIGHTS[n]]
def weights(rows,N,M):
 i,k,w=zip(*rows);A=csr_matrix((w,(i,k)),shape=(N,M));return A.multiply(1./np.maximum(A.sum(axis=1),1.e-8)).tocsr()
BW=weights(rows,len(BASE),len(names))
def refs2mat(refs):
 return weights([(i,j,w) for i,row in enumerate(refs) for j,w in row],len(refs),len(BASE))
def body(child):
 v=BASE.copy();target(v,'caucasian-male-child' if child else 'caucasian-female-young',1.)
 if child:
  for name,w in {'*eye-scale-incr':.16,'head-round':.19,'*cheek-volume-incr':.24,'eyebrows-left-inner-up':.42,'eyebrows-right-inner-up':.5,'mouth-angles-down':.15,'mouth-upperlip-height-decr':.09}.items():target(v,name,w)
 v-=joint(v,'upperleg01.L')*V(0,1,1)
 return v
def ik(s,w,pole,u,l):
 d=np.linalg.norm(w-s);a=unit(w-s);d=min(u+l-.00035,max(abs(u-l)+.0006,d))
 b=unit(pole-(pole@a)*a);t=(d*d+u*u-l*l)/(2*d)
 return s+a*t+b*np.sqrt(max(0,u*u-t*t)),s+a*d
def handbasis(j,side):return frame(j['finger2-1.'+side]-j['finger5-1.'+side],j['finger3-1.'+side]-j['wrist.'+side])
def fingers(T,j,side,ori,wrist,bend,spread=1):
 h=handbasis(j,side)
 R=ori@h.T;tx=xf(R,j['wrist.'+side],wrist);T['wrist.'+side]=tx
 for k in range(1,5):T['metacarpal%d.'%k+side]=tx
 for i in range(1,6):
  old=tx
  for k in range(1,4):
   b='finger%d-%d.'%(i,k)+side
   u=bend[i-1]
   sign=1 if side=='L' else -1
   turn=Z((i-3.2)*3.7*spread if k==1 else 0)@X(-sign*u*[.78,1.,.52][k-1])
   if i==1:turn=Y(sign*u*.70)@Z(-u*.27)
   rot=old[:,:3]@h@turn@h.T
   T[b]=old=xf(rot,j[b],app(old,j[b]))
 return R
def skinned(v,m):
 return np.einsum('ijk,ik->ij',m[:,:,:3],v)+m[:,:,3]
class Arm:
 def __init__(self,r,child):
  self.child=child;self.side='L' if child else 'R';s=self.side;v=body(child)*(.094 if child else .097)
  self.j=j={b:joint(v,b) for b in names}
  a=[i for i,n in enumerate(names) if n.endswith('.'+s) and n.startswith(('finger','metacarpal','lowerarm','wrist','upperarm02'))]
  sel=BW[:,a].sum(1).A.ravel()>.55
  f=[i for i,p in enumerate(faces) if sel[p].all()]
  ids,inv=np.unique(np.array([faces[i] for i in f]),return_inverse=True)
  self.W=BW[ids];self.v=v[ids]
  self.m=Mesh(r,self.v,inv.reshape(-1,4),[uvs[i] for i in f],TEX/'young_lightskinned_female_diffuse.png',(.71,.79,.84) if child else (1.,.97,.97),.51,10 if child else 1)
  self.m.skip=True
 def pose(self,wrist,arm,ori,bends,spread=1):
  j=self.j;s=self.side;T={}
  R=fingers(T,j,s,ori,wrist,bends,spread)
  U=swing(R@(j['wrist.'+s]-j['lowerarm01.'+s]),arm)@R
  base=xf(U,j['wrist.'+s],wrist)
  self.current=skinned(self.v,(self.W@np.array([T.get(n,base) for n in names]).reshape(-1,12)).reshape(-1,3,4))
  self.m.update(self.current)
class Actor:
 def __init__(self,r):
  v=body(True);sc=.094;self.j={b:joint(v,b)*sc for b in names};self.sc=sc
  self.mom=Arm(r,False);self.other=Arm(r,True);self.parts=[]
  self.morph=[]
  for keys in ['mouth-open','mouth-pursing','mouth-retraction','mouth-compression','eye-left-closure eye-right-closure','eyebrows-left-inner-up eyebrows-right-inner-up','mouth-depression']:
   b=np.zeros_like(v)
   for key in keys.split():target(b,key,sc)
   self.morph.append(b)
  self.morph=np.array(self.morph)
  a,f,u,hide,refs=proxy(v,'clothes/male_casualsuit02')
  self.top=fit_shirt(a)
  self.stencil,f,u=refine(a,f,u)
  self.cloth=Mesh(r,self.stencil@(a*sc),f,u,TEX/'male_casualsuit02_diffuse.png',(.85,.94,.96),.89,13)
  self.parts.append((self.cloth,a*sc,refs2mat(refs)@BW,None))
  sel=[i for i,p in enumerate(faces) if not hide.intersection(p)]
  self.skin=Mesh(r,v[:13380]*sc,[faces[i] for i in sel],[uvs[i] for i in sel],TEX/'young_lightskinned_female_diffuse.png',(1.,.976,.936),.53,1)
  self.parts.append((self.skin,v[:13380]*sc,BW[:13380],True))
  for p,t,tint,k in [('eyes/high-poly','brownlight_eye',(.84,.809,.795),12),('hair/short02','short02_diffuse',(.68,.58,.50),11),('eyebrows/eyebrow011','eyebrow011',(.55,.45,.36),14),('teeth/teeth_base',None,(.52,.47,.40),0)]:
   a,f,u,_,refs=proxy(v,p)
   if p.startswith('hair'):
    a[:,0]*=.963;a[:,1]=5.5+(a[:,1]-5.5)*.995
    pass
   part=Mesh(r,a*sc,f,u,TEX/(t+'.png') if t else None,tint,.145 if k==8 else .68,k)
   self.parts.append((part,a*sc,p,refs2mat(refs)))
  for ob,*_ in self.parts:ob.skip=True
 def pose(self,t):
  j=self.j;T={}
  look=pulse(t,4.53,5.74,7.15,7.89);fear=ease(t,7.36,8.41);yell=ease(t,8.85,9.13)
  lift=ease(t,7.74,8.85);reach=ease(t,.31,1.95);grip=pulse(t,1.31,1.97,7.65,8.165)
  breath=sin(3.7*t+.3)+.34*sin(5.35*t)
  hip=V(-.094,.116,.175)
  U=Y(5+1.5*breath-4*fear)@X(3+2*reach+1.3*breath-10*fear)@Z(1.76-4.6*lift)
  base=xf(U,V(0,0,0),hip)
  for n in names:T[n]=base
  # Head and neck, with a glance towards the open wardrobe.
  pitch=-17-2.1*breath+7*look+6*pulse(t,1.05,1.66,2.11,2.81)+15*pulse(t,7.39,8.24,8.35,8.99)-yell*4
  yaw=10+3.1*sin(1.64*t)+52*look+20*pulse(t,7.61,8.09,8.57,8.94)
  RH=Y(yaw)@X(pitch)@Z(-4+2*sin(2.22*t)-look*5+fear*8)
  old=base
  for k,fac in enumerate([.22,.48,.81,1.]):
   n=['neck01','neck02','neck03','head'][k]
   T[n]=old=xf(rotmix(U,RH,fac),j[n],app(old,j[n]))
  H=T['head']
  RH=RH@np.diag([1.14,1.115,1.105])
  H=T['head']=xf(RH,j['head'],app(H,j['head']))
  
  for n in names:
   if n.startswith(('oris','levat','oculi','orbicu','spe','riso','eye','jaw','tongue')):T[n]=H
  for s,sign in [('L',1),('R',-1)]:
   def bone(b):return b+'.'+s
   def J(b):return j[bone(b)]
   A,B,C=J('upperleg01'),J('lowerleg01'),J('foot');a=A+hip
   b,c=ik(a,hip+V(sign*.139,-.048,.49),V(sign*.295,.92,.26),np.linalg.norm(B-A),np.linalg.norm(C-B))
   leg=swing(B-A,b-a);lower=swing(C-B,c-b)
   for k in ['01','02']:
    T[bone('upperleg'+k)]=xf(leg,A,a);T[bone('lowerleg'+k)]=xf(lower,B,b)
   for n in names:
    if n.endswith('.'+s) and n.startswith(('toe','foot')):T[n]=xf(Y(sign*17)@X(-43),C,c)
   A,B,C=J('upperarm01'),J('lowerarm01'),J('wrist');a=app(base,A)
   if s=='L':
    w0=V(.076,.307,.407)+reach*V(.026,.14,.129)+breath*V(.001,.002,.001)
    wave=sin(6.52*(t-8.56))*ease(t,8.41,8.84)
    w=(1-lift)*w0+lift*V(.145+.016*wave,.657+.009*sin(5*t),.462)
    w+=V(.076,.004,-.045)*sin(lift*pi)
    o1=frame(V(-1,-.05,.04),V(.08,.20+.24*reach,1.))
    o2=Z(-20*wave-5.)@Y(-10)@frame(V(-1,0,0),V(0,1,.09))
    ori=rotmix(o1,o2,lift)
    bends=np.array([8,8,11,15,20])*(1.-lift)+lift*np.array([7,1,1,4,7])+grip*V(8,12,15,18,19)+2.3*sin(t*6)
    pole=V(.6,-1,-.6)
   else:
    w=hip+V(-.159+.024*fear,.195+.006*breath+.039*fear,.329)
    ori=frame(V(1,.2,.16),V(.51,-.60,.81));bends=V(12,13,14,17,21);pole=V(-.76,-.85,-.16)
   b,c=ik(a,w,pole,np.linalg.norm(B-A),np.linalg.norm(C-B))
   R=fingers(T,j,s,ori,c,bends,.4 if s=='L' else -.7)
   Ra=frame(c-b,b-a)@frame(C-B,B-A).T
   Rf=swing(R@(C-B),c-b)@R
   for k in ['01','02']:
    T[bone('upperarm'+k)]=xf(Ra,A,a)
    T[bone('lowerarm'+k)]=xf(rotmix(swing(Ra@(C-B),c-b)@Ra,Rf,.22 if k=='01' else 1.),B,b)
   if s=='L':self.childw=c
  blink=sum(pulse(t,i,i+.073,i+.094,i+.185) for i in [.63,2.26,3.56,4.95,6.91,8.68,9.83])
  op,rounding,wide,compress=visemes(t)
  morph=np.einsum('i,ijk->jk',V(op,rounding,wide,compress,.92*blink,.24+.24*look+.48*fear,.38*op),self.morph)
  M=np.stack([T[n] for n in names]).reshape(-1,12)
  for obj,pos,w,mat in self.parts:
   if not isinstance(w,str):
    p=pos if mat is None else pos+morph[:len(pos)]
    p=skinned(p,(w@M).reshape(-1,3,4))
    if obj==self.cloth:
     p[self.top]=pos[self.top]@U.T+hip
     p=fit_pants(p,pos,hip,U)
     p=self.stencil@p
    obj.update(p)
   else:
    p=pos.copy()
    if w.startswith('eyes/'):
     for side in ['L','R']:
      center=j['eye.'+side]
      pick=(p[:,0]*center[0])>0
      g=Y(12*look-.50+1.1*sin(t*3.2)-np.sign(center[0])*2.3)@X(-1+8*pulse(t,1,1.4,2,2.75)+5*pulse(t,7.4,7.83,8.3,8.55))
      p[pick]=(p[pick]-center)@g.T+center
    elif w.startswith('teeth'):
     mask=p[:,1]<.094*4.833;p[mask]+=V(0,-.025,-.023)*op
    elif not w.startswith('hair'):p+=mat@morph
    obj.update(p@RH.T+H[:,3])
  # Mother's right hand supports the extended arm and loses its grip.
  arrival=ease(t,.88,1.82);release=ease(t,7.76,8.32)
  mp=V(.115,.382,.638)+V(.254,-.348,.166)*(1-arrival)+V(.175,-.19,.146)*release+V(.0,.006*breath,.0)
  mp+=V(.03,.086,-.045)*pulse(t,7.73,8.16,8.24,8.82)+V(-.09,.29,-.11)*ease(t,9.26,10.07)
  self.mom.pose(mp,V(-.33,.52,-.9),frame(V(1,.0,0),V(-.17,.13+.44*release,-1)),V(36,32,40,41,37)*grip+V(6,4,7,9,12))
  # The other hand appears in the dark gap before the boy's hand lifts.
  phase=ease(t,6.67,7.58);wave=sin(6.52*(t-7.48))*ease(t,7.39,7.74)
  w=V(.314+.021*wave,.598+.169*phase+.012*sin(t*5),-.802+.413*phase)
  self.other.m.hide=phase<.02
  self.other.pose(w,V(-.12,.83,.74),Z(-20*wave-5)@Y(-10)@frame(V(-1,0,0),V(0,1,.09)),V(7,1,1,4,7)+V(17,32,30,27,26)*(1-phase)+2.3*sin((t+1.08)*6),1.4)
  if 1.51<t<8.04:self.contact()
 def contact(self):
  from scipy.spatial import cKDTree
  from trimesh.triangles import closest_point
  # Test against actual skinned triangles, then push only the penetrating points out.
  tri=self.skin.data[:,:3].reshape(-1,3,3).astype(float)
  cen=tri.mean(1)
  tri=tri[(cen[:,2]>.441)&(cen[:,1]>.28)&(cen[:,0]>0)]
  p=self.mom.current.copy()
  tree=cKDTree(tri.mean(1))
  ds,ids=tree.query(p,k=14)
  close=ds[:,0]<.014
  if not close.any():return
  k=ids[close]
  pts=p[close]
  hit=closest_point(tri[k].reshape(-1,3,3),np.repeat(pts,k.shape[1],axis=0)).reshape(k.shape+(3,))
  vec=pts[:,None,:]-hit
  sel=(np.arange(len(pts)),np.argmin((vec*vec).sum(2),axis=1))
  a,b,c=tri[k[sel]].transpose(1,0,2)
  n=np.cross(b-a,c-a);n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1.e-15)
  dist=(n*vec[sel]).sum(1)
  move=np.where(dist<0.,np.minimum(.00055-dist,.007),0.)
  p[close]+=move[:,None]*n
  self.mom.m.update(p)
