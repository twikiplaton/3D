from acting import *
from cinema import *
import wave
def envelope():
 with wave.open(str(D/'main.wav')) as w:
  a=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,w.getnchannels()).mean(1)/32768
  return np.sqrt(np.mean(a[:len(a)//480*480].reshape(-1,480)**2,axis=1))
env=envelope()
def lip(t):
 i=round(t*100)+2
 ener=min(1.,np.mean(env[i-3:i+4])**.75*3.55)
 def peaks(a,dt):return max(np.exp(-((t-x)/dt)**2) for x in a)
 shut=peaks([22.58,23.39,23.85,24.52,27.03,28.60,28.89,30.10,32.095,33.08,33.93,34.18,35.14,39.78,40.46,41.29,41.49,44.64],.047)
 oo=peaks([22.43,22.97,23.28,23.53,24.14,24.88,25.45,26.62,27.01,28.77,29.14,30.20,30.42,31.35,31.70,33.53,34.4,35.71,36.34,38.26,39.85,40.84,41.37,42.36,43.46],.087)
 wide=peaks([21.99,23.99,25.82,26.84,29.41,30.78,31.14,33.98,35.14,36.17,37.19,39.2,40.42,41.18,44.29],.105)
 return V(.014+ener*(.26-.065*oo-.045*wide)*(1-shut),.44*oo,.22*wide,.44*shut)
def blink(t,starts):return sum(pulse(t,i,i+.065,i+.095,i+.20) for i in starts)
class Family:
 def __init__(self,r,kid,seated=True):
  self.kid=kid
  v=body(kid);sc=self.sc=.094 if kid else .096
  if not kid:
   for n,w in [('mouth-angles-down',.21),('*eye-bag-incr',.32),('head-oval',.22),('head-age-incr',.24)]:target(v,n,w)
  self.j={b:joint(v,b)*sc for b in names}
  self.morph=[]
  for keys in ['mouth-open','mouth-pursing','mouth-retraction','mouth-compression','eye-left-closure eye-right-closure','eyebrows-left-inner-up eyebrows-right-inner-up','mouth-depression']:
   b=np.zeros_like(v)
   for key in keys.split():target(b,key,sc)
   self.morph.append(b)
  self.morph=np.array(self.morph)
  name='male_casualsuit02' if kid else 'female_casualsuit01'
  a,f,u,hide,refs=proxy(v,'clothes/'+name)
  if kid and seated:self.top=fit_shirt(a)
  self.stencil,f,u=refine(a,f,u)
  self.cloth=Mesh(r,self.stencil@(a*sc),f,u,TEX/(name+'_diffuse.png'),(.85,.94,.96) if kid else (.46,.24,.196),.9,13 if kid else 16)
  self.skin=Mesh(r,v[:13380]*sc,[p for p in faces if not hide.intersection(p)],[uvs[i] for i,p in enumerate(faces) if not hide.intersection(p)],TEX/'young_lightskinned_female_diffuse.png',(1.,.976,.936),.76,1)
  self.parts=[(self.cloth,a*sc,refs2mat(refs)@BW,None),(self.skin,v[:13380]*sc,BW[:13380],True)]
  hair='short02' if kid else 'ponytail01'
  for p,t,tint,k in [('eyes/high-poly','brownlight_eye',(.87,.84,.83),12),('hair/'+hair,hair+'_diffuse',(.65,.51,.425),11),('eyebrows/eyebrow011','eyebrow011',(.58,.46,.37),14),('teeth/teeth_base',None,(.55,.50,.46),0)]:
   a,f,u,_,refs=proxy(v,p)
   if kid and k==11:a[:,0]*=.963;a[:,1]=5.5+(a[:,1]-5.5)*.995
   part=Mesh(r,a*sc,f,u,TEX/(t+'.png') if t else None,tint,.65,k)
   self.parts.append((part,a*sc,p,refs2mat(refs)))
  self.obs=[i[0] for i in self.parts]
 def pose(self,hip,Q,U,RH,arms,mouth,bl,worry,gaze=I,sit=True):
  j=self.j;base=xf(U,np.zeros(3),hip);T=dict.fromkeys(names,base);old=base
  for n,fac in zip(['neck01','neck02','neck03','head'],[.22,.48,.81,1.]):
   T[n]=old=xf(rotmix(U,RH,fac),j[n],app(old,j[n]))
  if self.kid:RH=RH@np.diag([1.14,1.115,1.105])
  H=T['head']=xf(RH,j['head'],app(old,j['head']))
  for n in names:
   if n.startswith(('oris','levat','oculi','orbicu','spe','riso','eye','jaw','tongue')):T[n]=H
  for s,sign in [('L',1),('R',-1)]:
   def J(b):return j[b+'.'+s]
   A,B,C=J('upperleg01'),J('lowerleg01'),J('foot');a=Q@A+hip
   leg=Q@X(-84 if sit else 0)@Z(-sign*1);lower=Q@X(9 if sit else 0)
   b=leg@(B-A)+a;c=lower@(C-B)+b
   for k in ['01','02']:
    T['upperleg'+k+'.'+s]=xf(leg,A,a);T['lowerleg'+k+'.'+s]=xf(lower,B,b)
   for n in names:
    if n.endswith('.'+s) and n.startswith(('toe','foot')):T[n]=xf(Q,C,c)
   A,B,C=J('upperarm01'),J('lowerarm01'),J('wrist');a=app(base,A)
   w,o,bend=arms(s,sign,H)
   pole=Q@V(sign*.57,-1,-.42)
   if hasattr(self,"reach") and s==self.reach[0]:pole+=self.reach[1]*(Q@self.reach[2]-pole)
   b,c=ik(a,w,pole,np.linalg.norm(B-A),np.linalg.norm(C-B))
   if hasattr(self,"reach") and s==self.reach[0]:
    from wrist import safe
    o=safe(j,s,o,b,c)
   R=fingers(T,j,s,o,c,bend,-1.)
   ra=frame(c-b,b-a)@frame(C-B,B-A).T;rf=swing(R@(C-B),c-b)@R
   for k in ['01','02']:
    T['upperarm'+k+'.'+s]=xf(ra,A,a)
    T['lowerarm'+k+'.'+s]=xf(rotmix(swing(ra@(C-B),c-b)@ra,rf,.3 if k=='01' else 1.),B,b)
  if hasattr(self,'contact'):self.contact(T)
  self.T=T
  morph=np.einsum('i,ijk->jk',np.r_[mouth,.96*bl,worry,.32*mouth[0]],self.morph)
  M=np.stack([T[n] for n in names]).reshape(-1,12)
  for ob,pos,w,mat in self.parts:
   if not isinstance(w,str):
    p=skinned(pos if mat is None else pos+morph[:len(pos)],(w@M).reshape(-1,3,4))
    if ob==self.cloth:
     if self.kid and sit:
      p[self.top]=pos[self.top]@U.T+hip
      p=fit_pants((p-hip)@Q,pos,V(0,0,0),Q.T@U)@Q.T+hip
     p=self.stencil@p
   else:
    p=pos.copy()
    if w.startswith('eyes'):
     for s in 'LR':
      c=j['eye.'+s];ids=p[:,0]*c[0]>0
      p[ids]=(p[ids]-c)@(gaze@Y(-np.sign(c[0])*1.6)).T+c
    elif w.startswith('teeth'):p[p[:,1]<j['eye.L'][1]-.06]+=V(0,-.028,-.023)*mouth[0]
    elif w.startswith('eyebrows'):p+=mat@morph
    p=p@RH.T+H[:,3]
   ob.update(p)
def mother(a,t,hip):
 breath=sin(3.21*t)*.4+pulse(t,27.17,27.58,27.62,28.33)
 down=pulse(t,26.86,27.78,28.37,29.61)+.55*ease(t,32.,33.)
 Q=Y(14);U=Q@X(7+2*down-1.9*breath+sin(t*2))
 head=Y(16+sin(t*2.63)*2-13*down)@X(-6+2*sin(t*4.23)+17*down-4*ease(t,30.36,31.71))@Z(-5+5*sin(t*1.2))
 def hands(s,k,H):
  w=V(.127*k,.107+.004*sin(3*t+k),.22+.012*sin(2*t+k))
  return hip+Q@w,Q@frame(V(-k,.3,0),V(-k*.25,-.33,1)),V(15,9,13,15,18)
 mouth=lip(t);mouth[0]+=.075*pulse(t,27.38,27.55,27.85,28.20)
 a.pose(hip,Q,U,head,hands,mouth,blink(t,[22.68,24.96,27.41,27.87,29.65,32.52]),.49+.33*ease(t,28.1,31.2),X(10*down-10)@Y(6+2*sin(3*t)))
