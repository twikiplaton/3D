from draw import *
from room import box
import time,sys,functools
from collections import defaultdict
from scipy.interpolate import PchipInterpolator
B=Path('../build/s02')
# The same buffers and camera convention are used across the two cuts.
shade='''#version 330
in vec3 P,N; in vec2 st;out vec4 color;
uniform sampler2D tex,overcast;uniform sampler2DShadow sh;
uniform mat4 L;uniform vec3 eye,tint,car;
uniform float rough,time;uniform int kind;
float sat(float x){return clamp(x,0.,1.);}
vec3 sky(vec3 d){
 d=normalize(d);
 vec2 texC=vec2(.617+atan(d.x,-d.z)*.15915494,.5-asin(clamp(d.y,-.99,.99))*.31831);
 vec3 hdr=texture(overcast,texC).rgb;
 vec3 c=hdr*vec3(.084,.107,.159);
 c=pow(c,vec3(1.25))*vec3(1.06,.977,1.08);
 return c;
}
float hash(vec2 v){return fract(52.982*fract(dot(v,vec2(.06711,.00584))));}
vec3 lamp(vec3 a,vec3 n,vec3 view,vec3 l,vec3 col,float r){
 float d=dot(l,l);l=normalize(l);
 float f=max(0.,dot(n,l));float hg=exp2(1.+8.2*(1.-r));
 return (a*(.066+.93*f)+((kind==13||kind==14||kind==15)?.0035:.023)*hg*pow(max(dot(n,normalize(l+view)),0.),hg)*min(1.,f*3.))*col/(d+.28);
}
void main(){
 vec3 n=normalize(N);vec3 v=normalize(eye-P);if(dot(n,v)<0.)n=-n;
 vec3 ref=reflect(-v,n);float r=rough;
 if(kind==30){color=vec4(sky(normalize(vec3(-v.x,-v.y*.79+.024,-v.z))),1);return;}
 vec4 m=texture(tex,st);if(m.a<.34)discard;
 vec3 a=tint*m.rgb;
 float x=P.x;float y=P.y;
 float z=P.z;vec3 amber=vec3(1.,.438,.159);
 if((kind==20||kind==21) && z< -2.95 && z> -6.8) {
   bool left=abs(x+1.44)<.688 && (abs(y-4.205)<.812||abs(y-1.647)<.812);
   bool right=(abs(x-2.28)<.677 || abs(x+4.02)<.672) && abs(y-4.235)<.786;
   if(left||right)discard;
 }
 if(kind==20){
  float q=fract(y*6.23);
  a*=.68+.28*smoothstep(.0,.09,q)+.12*q;
  a*=.88+.19*texture(tex,P.xy*.67).x;
 }
 if(kind==21){
  vec2 u=vec2(x+z,y)*vec2(3.43,10.45);u.x+=mod(floor(u.y),2.)*.5;
  a*=.7+.55*hash(floor(u));
  a*=.64+.63*texture(tex,P.xy*1.2).r;
  a=mix(vec3(.34,.35,.32),a,smoothstep(.013,.03,fract(u.x))*smoothstep(.044,.084,fract(u.y)));
 }
 if(kind==22){
  float h=fract(y*6.5);a*=.64+.48*smoothstep(.0,.20,h);
 }
 if(kind==23 || kind==41 || kind==33){
  vec3 off=P-car;
  if(kind==33 && off.x>1.5) {
   float ht=1.-smoothstep(.04,.24,abs(off.y+.112));
   color=vec4(vec3(1.,.89,.73)*(.3+2.4*ht)*(.73+.22*cos(187.*y)),1);return;
  }
  if(kind==33&&off.y<.022){color=vec4(vec3(.018,.024,.031),1);return;}
  float fres=pow(1.-sat(dot(n,v)),4.);
  vec3 env=sky(ref);
  float tree=1.-smoothstep(-.13,.075,ref.y-.097-.08*sin(ref.x*16.)-.028*sin(44.*ref.x+6.*y)-.024*cos(91.*ref.x+35.*ref.y));
  env=mix(env,vec3(.009,.018,.022),tree*.88);
  env+=amber*.68*pow(sat(dot(ref,normalize(vec3(-2.97,3.56,1.37)-P))),126.);
  float op=kind==33?.205:(kind==23?.086:.174);
  color=vec4(env*.815+vec3(.006,.016,.023),op+.40*fres);
  return;
 }
 if(kind==42){
  float f=pow(.5+.5*sin(P.x*59.+.38*cos(P.x*9.+P.y*3.1)+.17*sin(time*1.41)),.86);
  color=vec4(vec3(.48,.183,.057)*(.37+.64*f)*(.83+.19*hash(floor(P.xy*386.))),.932);
  return;
 }
 if(kind==43){color=vec4(vec3(1.,.453,.167)*(.78+.22*abs(n.y)),1);return;}
 if(kind==44){color=vec4(vec3(.035,.059,.08),1);return;}
 if(kind==24){color=vec4(amber*2.93,1);return;}
 if(kind==25){color=vec4(vec3(1.48,.033,.012)*(.82+.14*cos(y*245.)+.042*sin(x*152.))*(1.-.75*smoothstep(3.32,3.86,time)),1);return;}
 if(kind==26){color=vec4(vec3(2.9,2.6,1.98),1);return;}
 if(kind==28){a*=.85+.33*hash(floor(P.xz*53.));}
 if(kind==29){
  float h=texture(tex,P.xz*vec2(.101,.174)).r;
  float patches=texture(tex,P.xz*.056).r;
  float f=smoothstep(.64,.90,patches);
  n=normalize(vec3((h-.61)*.12,1.,(texture(tex,P.zx*.131).r-.6)*.11));
  ref=reflect(-v,n);
  a*=.59+.45*h;r=.38-.16*f;
 }
 a=a*a;
 vec3 l=normalize(vec3(-.61,.85,.32));vec4 pp=L*vec4(P+n*.012,1);
 vec3 q=pp.xyz/pp.w*.5+.5;
 float vis=1.;
 if(max(abs(q.x-.5),abs(q.y-.5))<.498){
  q.z-=.00045;
  vis=.25*(texture(sh,q+vec3(.0006,.0001,0))+texture(sh,q+vec3(-.0006,-.0001,0))+texture(sh,q+vec3(.0001,-.0006,0))+texture(sh,q+vec3(-.0001,.0006,0)));
 }
 float night=sat(.61+.4*n.y);
 vec3 c=a*(vec3(.115,.202,.349)*night+vec3(.16,.265,.38)*vis*max(0.,dot(l,n)));
 vec3 porch=vec3(.18,2.0,-2.46);
 vec3 light=vec3(-2.97,3.56,1.37);
 c+=lamp(a,n,v,porch-P,amber*2.32,r);
 c+=lamp(a,n,v,light-P,amber*2.71,r);
 c+=lamp(a,n,v,vec3(-1.45,4.17,-2.85)-P,amber*.39,r);
 c+=lamp(a,n,v,car+vec3(2.17,.63,.6)-P,vec3(1.,.86,.56)*1.61*smoothstep(1.68,2.11,x-car.x),r);
 c+=lamp(a,n,v,car+vec3(-2.25,.93,.59)-P,vec3(1.,.015,.002)*.76,r);
 if(kind==27 || kind==33 || kind==31 || kind==2 || kind==32){
  float fres=.054+.86*pow(1.-sat(dot(n,v)),4.);
  vec3 env=sky(ref)*smoothstep(-.12,.12,ref.y);
  env*=.66+.34*smoothstep(.26,.42,ref.y+.05*sin(ref.x*59.));
  env+=vec3(.42,.29,.107)*pow(sat(dot(normalize(light-P),ref)),49.);
  if(kind==27)c+=env*(.27+fres);
  if(kind==31)c=env*(.48+fres)+c*.18;
  if(kind==33){
   c=env*(.48+fres)+c*.18;
   vec3 off=P-car;
   if(off.x>1.50 && off.y>-.345){ c+=vec3(1.,.84,.64)*(.42+2.45*smoothstep(1.63,2.,off.x))*(.84+.16*sin(off.y*170.));}
   if(off.x>1.85 && off.y<-.35)c+=vec3(1.,.84,.64)*.68;
  }
  if(kind==32)c+=env*(.18+.66*fres);
  if(kind==2)c+=env*a*1.46;
 }
 if(kind==29){
  float wet=texture(tex,P.zx*vec2(.6,.12)).r;
  c+=sky(ref)*(.022+.17*wet);
  vec3 orig=P+ref*max(.0,(-2.98-P.z)/min(-.01,ref.z));
  float house=smoothstep(1.1,.02,abs(orig.x+1.44+.48*(wet-.54)))*smoothstep(2.1,.08,abs(orig.y-4.22));
  c+=amber*(.12*house*wet);
  c+=amber*.29*exp(-3.*abs(x-car.x-1.99))*exp(-2.14*abs(z-car.z-1.46))*wet;
  vec3 oc=P-car;
  float under=1.-smoothstep(.04,.78,max(abs(oc.x)-1.55,abs(oc.z)-.58));
  c*=1.-under*.87;
  float d=abs(oc.x+2.08-(z-car.z)*.25);
  c+=vec3(.62,.009,.006)*exp(-d*7.)*exp(-abs(oc.z-.71)*.61)*wet*wet;
 }
 if(kind==45||kind==46||kind==47||kind==48) {
  c+=lamp(a,n,v,car+vec3(.76,.42,-.22)-P,vec3(.81,.40,.19)*.28,r);
  c+=lamp(a,n,v,car+vec3(.28,.21,.65)-P,vec3(.31,.52,.72)*.16,r);
  c+=a*vec3(.14,.18,.27);
 }
 if(kind==1||kind==12||kind==13||kind==14||kind==15){
  c+=lamp(a,n,v,vec3(-.84,1.85,1.59)-P,vec3(1.,.623,.387)*1.13,r);
  c+=lamp(a,n,v,vec3(.82,2.75,-.43)-P,vec3(.43,.66,.96)*1.58,r);
  c+=a*vec3(.17,.22,.275);if(kind==12)c*=.43;
  if(kind==12)c+=vec3(.36,.32,.25)*pow(sat(dot(ref,normalize(vec3(-.19,.2,1)))),108.);
 }
 if(kind==45||kind==1){
  // A small diffuse wrap approximates scattered light at the edge of the cheek.
  bool seat=kind==45;
  vec3 off=seat?P-car:P;
  bool cap=seat?off.z>.0:x>.0;
  float h=seat?off.y:y-1.32;
  float shade=cap?1.-.56*smoothstep(.33,.476,h):1.;
  float neck=smoothstep(.198,.352,h);
  float jaw=1.-smoothstep(.295,.374,h);
  float face=smoothstep(.228,.341,h);
  vec3 front=seat?vec3(.97,.25,.1):vec3(0.,.33,1.);
  vec3 k=normalize(seat?vec3(.9,.61,-.57):vec3(-.68,.47,.71));
  vec3 fill=normalize(seat?vec3(.52,.18,.87):vec3(.52,.26,.55));
  float d1=sat((dot(n,k)+.25)/1.25);
  float d2=sat((dot(n,fill)+.18)/1.18);
  float pore=hash(floor(st*1710.));
  vec3 diffuse=a*vec3(1.11,.936,.848)*(.924+.147*pore);
  if(!cap)diffuse*=1.-.29*jaw*face*(.64+.69*hash(floor(st*2681.)));
  float under=1.-.38*sat(-n.y*2.);
  float litFace=mix(.46,1.,neck);
  vec3 key=vec3(.59,.36,.227)*d1*shade;
  vec3 second=vec3(.126,.21,.32)*d2;
  float rim=pow(1.-sat(dot(n,v)),3.);
  vec3 scatter=vec3(.029,.006,.004)*rim*sat(dot(k,-n));
  vec3 spec=.0034*pow(sat(dot(n,normalize(k+v))),8.)*vec3(1.,.79,.62);
  c=(diffuse*(vec3(.113,.151,.194)+key+second)*under*litFace+scatter+spec)*(.72+.28*shade);
  if(!seat)c*=vec3(.94,1.23,1.36);
 }
 if(kind==48)c=c*.38+vec3(.45,.56,.61)*pow(sat(dot(ref,normalize(vec3(.922,.22,.13)))),360.);
 if(kind==28)c*=.48;
 if(z< -3.28){
  c+=lamp(a,n,v,vec3(-1.87,4.06,-3.51)-P,amber*.69,r);
  c+=lamp(a,n,v,vec3(-1.04,1.74,-3.77)-P,amber*.61,r);
  c+=lamp(a,n,v,vec3(2.03,4.11,-4.56)-P,vec3(.31,.46,.70)*.36,r);
 }
 if(kind==27){
  c+=vec3(.43,.52,.61)*pow(sat(dot(ref,normalize(vec3(4.6,4.01,2.4)-P))),142.);
  c+=.37*sky(ref)*smoothstep(-.10,.43,ref.y);
 }
 
 float fog=smoothstep(12.,34.,distance(eye,P));
 if(z< -2.7 && y>2.9 && y<5.56 && abs(x+1.44)<1.31 && kind!=23){
  vec2 pt=vec2(abs(x+1.44),abs(y-4.205));
  float edge=min(abs(pt.x-.76),abs(pt.y-.888));
  c*=.73+.27*smoothstep(.01,.17,edge);
  c*=.90+.15*hash(floor(P.xy*278.));
 }
 c=mix(c,vec3(.032,.065,.103),fog*.31);
 color=vec4(c,1.);
}'''
post2='''#version 330
in vec2 co;out vec4 color;uniform sampler2D col;uniform float time;uniform vec3 halo;uniform vec3 halo2;
float glow(vec3 light){
 vec2 d=(co-light.xy)*vec2(.5625,1.);
 return min(1.,light.z)*(.008/(.004+dot(d,d)*12.)+.095*exp(-abs(d.y)*470.-abs(d.x)*8.));
}
void main(){
 vec3 c=texture(col,co).rgb;
 c+=vec3(.51,.244,.088)*glow(halo)+vec3(.57,.49,.32)*glow(halo2);
 vec2 q=co-.5;c*=max(.14,1.-dot(q,q)*1.04);
 c=c*(2.18*c+.15)/(c*(2.04*c+.69)+.204);
 c=sqrt(max(c,vec3(.0)));
 float grain=fract(52.982*fract(dot(gl_FragCoord.xy+time*51.,vec2(.06711,.00584))));
 color=vec4(c+vec3(.008,.013,.019)+.017*(grain-.5),1.);
}'''
class Night(Renderer):
 def __init__(self,w):
  super().__init__(w)
  c=self.c
  self.p=c.program(vertex_shader=vs,fragment_shader=shade)
  self.post=c.program(vertex_shader='''#version 330
out vec2 co;void main(){co=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(co*2.-1.,0.,1.);}''',fragment_shader=post2)
  self.quad=c.vertex_array(self.post,[])
  self.p['sh'].value=1
  self.env2=c.texture((2048,1024),3,Path('../build/hdr/sky.float').read_bytes(),dtype='f4')
  self.env2.build_mipmaps();self.env2.use(3);self.p['overcast'].value=3
  self.car=V(60,0,0)
  self.light=V(-2.97,3.56,1.37);self.other=V(0,0,0);self.glow=0
  self.lmat=view(V(-7,11,6),V(0,1.,-.5),62,near=2.,far=42.)
  put(self.p,'L',self.lmat)
 def paint(self,pos,at,fov,t,tilt=0):
  self.c.enable_only(gl.DEPTH_TEST)
  f,dt,_=self.shadows[1]
  f.use();f.clear(depth=1);put(self.sp,'MVP',self.lmat)
  for o in self.objects:
   if o.hide or o.skip or o.kind in [23,33,41]:continue
   o.tex.use(0);o.svao.render()
  dt.use(1)
  m=view(pos,at,fov,9/16,Z(tilt)@V(0,1,0),.03,95.)
  p=self.p
  self.screen.use();self.screen.clear(.03,.064,.103,1,depth=1)
  put(p,'MVP',m);p['eye'].value=tuple(pos);p['time'].value=t;p['car'].value=tuple(self.car)
  windows=[]
  for o in self.objects:
   if o.kind in [23,33,41,42]:windows.append(o);continue
   if o.hide:continue
   o.tex.use(0);p['kind'].value=o.kind;p['rough'].value=o.rough;p['tint'].value=o.tint;o.vao.render()
  self.c.enable(gl.BLEND);self.c.blend_func=gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA
  for o in sorted(windows,key=lambda o:-np.linalg.norm(o.data[:,:3].mean(0)-pos)):
   if o.hide:continue
   o.tex.use(0);p['kind'].value=o.kind;p['rough'].value=o.rough;p['tint'].value=o.tint;o.vao.render()
  self.c.disable(gl.BLEND)
  self.out.use();self.c.disable(gl.DEPTH_TEST);self.col.use(0)
  self.post['time'].value=t
  for key,point,level in [('halo',self.light,.68),('halo2',self.other,self.glow)]:
   q=m@np.r_[point,1.]
   self.post[key].value=(q[0]/q[3]*.5+.5,q[1]/q[3]*.5+.5,level if q[3]>.0 else .0)
  self.quad.render(vertices=3)
  return self.out.read(components=3,alignment=1)
@functools.lru_cache(None)
def parse(name):
 d=B/name
 v=[];st=[];b='';g='';groups=defaultdict(list);ix=0
 for s in (d/(name+'.obj')).read_text(errors='ignore').splitlines():
  l=s.split()
  if not l:continue
  if l[0]=='v':v.append(list(map(float,l[1:4])))
  if l[0]=='vt':st.append(list(map(float,l[1:3])))
  if l[0]=='o':
   if l[1].startswith('textCurve'):ix+=1
   g=ix if l[1].startswith(('Wheel','textCurve')) else 0
  if l[0]=='usemtl':b=l[1]
  if l[0]=='f':
   p=[a.split('/') for a in l[1:]]
   groups[b,g].append(([int(a[0])-1 for a in p],[st[int(a[1])-1] if len(a)>1 and a[1] else (0,0) for a in p]))
 data=[]
 for (b,g),items in groups.items():
  ids,uv=zip(*items)
  sub=np.unique(np.concatenate(ids));index=dict(zip(sub,range(len(sub))))
  data.append((b,g,np.array(v)[sub],[[index[k] for k in face] for face in ids],uv))
 return data
def obj(r,name,mats,loc,sz=1,ori=np.eye(3),pivot=V(0,0,0),flat=False):
 obs=[]
 for b,g,v,f,uv in parse(name):
  p=(v-pivot)*sz
  ob=Mesh(r,p@ori.T+loc,f,uv,*mats[b if b in mats else '*'],flat=flat)
  obs.append((ob,p,g))
 return obs
def paint(c,r=.73,k=0,tex=None):return (tex,c,r,k)
stone=paint((.50,.487,.459))
timber=paint((.218,.229,.216),.65)
white=paint((.737,.732,.706),.50)
nightglass=paint((.14,.16,.17),.16,31)
slate=paint((.27,.262,.265),.74,22,F/'rug.jpg')
steel=paint((.25,.27,.26),.26,2)
glow=paint((1,1,1),.4,24)
def enable(items,visible=True):
 for o in items:o.hide=not visible
def pt(m):return np.array(m,float)
class House:
 def __init__(self,r):
  self.r=r
  siding=paint((.515,.557,.532),.82,20,F/'rug.jpg')
  brick=paint((.62,.305,.188),.83,21,F/'rug.jpg')
  def block(x,y,z,w,h,d,m=white,rot=np.eye(3)):
   return box(r,(x,y,z),(w,h,d),m,rot)
  ground=block(0,-.09,6,46,.18,36,paint((.28,.297,.30),.31,29,F/'rug.jpg'))
  block(0,.033,-1.64,40,.07,6.2,paint((.15,.216,.15),.85,0,F/'rug.jpg'))
  block(0,.091,1.73,40,.13,.98,stone)
  for j in range(-11,12):block(j*1.2,.157,1.73,.012,.003,.96,timber)
  block(.17,.083,-1.25,1.61,.049,5.25,stone)
  block(3.87,.091,-1.4,4.80,.06,5.4,stone)
  block(-.1,1.458,-6.78,9.34,2.78,6.35,brick)
  block(-.1,4.248,-6.78,9.37,2.81,6.44,siding)
  block(-.1,2.878,-6.775,9.60,.174,6.57,white)
  block(-.1,5.73,-6.8,10.36,.26,7.88,timber)
  block(-.1,5.607,-6.8,10.4,.105,7.90,white)
  for s in [-1,1]:block(-.1,6.55,-6.8+s*1.91,10.2,.228,4.28,slate,X(s*21.8))
  block(-1.44,2.88,-4.43,3.35,5.50,2.65,siding)
  block(-1.44,1.38,-4.41,3.4,2.61,2.74,brick)
  for s in [-1,1]:
   block(-1.44+s*1.659,4.25,-3.08,.145,2.89,.129,white)
   block(-1.44+s*1.015,6.364,-5.56,2.774,.21,5.61,slate,Z(-s*39))
   block(-1.44+s*1.015,6.36,-2.731,2.784,.175,.130,white,Z(-s*39))
  v=np.array([[-3.23,5.49,-3.10],[.35,5.49,-3.1],[-1.44,7.126,-3.1]])
  Mesh(r,v,[[0,1,2]],[[(0,0),(1,0),(.5,1)]],*siding,flat=True)
  for j in range(5):block(-1.44,6.048+.066*j,-3.061,.53,.036,.085,timber)
  for s in [-1,1]:
   block(-1.44+s*1.069,4.205,-3.0,.401,1.855,.092,timber)
   for k in range(19):block(-1.44+s*1.069,3.401+k*.089,-2.938,.348,.067,.037,paint((.216,.244,.232)),X(-14))
   for k in [-1,1]:block(-1.44+s*1.069+.197*k,4.205,-2.913,.037,1.876,.039,timber)
  block(-1.44,2.83,-3.061,3.52,.209,.316,white)
  block(-1.44,.35,-3.073,3.5,.45,.215,stone)
  for x,y,z,on in [(-1.44,4.205,-3.014,True),(-1.44,1.647,-2.969,False),(2.28,4.235,-3.51,False),(-4.02,4.235,-3.51,False)]:
   obj(r,'window_2x3_regular',{'*':white,'Glass':paint((.9,.7,.4),.27,23) if on else paint((.5,.5,.5),.18,41)},V(x,y,z),V(.0138,.00845,.009),pivot=V(-29.8,0,0),flat=True)
   block(x,y,z-2.62,2.40,2.67,.06,paint((.33,.32,.26)))
   block(x,y+.855,z-1.57,1.49,.082,2.54,paint((.29,.267,.208)))
   block(x,y-.849,z-1.61,1.49,.093,2.65,timber)
   for s in [-1,1]:
    block(x+s*.818,y,z-1.646,.092,1.83,2.64,paint((.49,.422,.339)))
    block(x+.774*s,y,z+.05,.085,1.835,.124,white)
    block(x,y+.881*s,z+.063,1.68,.107,.168,white)
   block(x,y-.951,z+.102,1.933,.103,.25,stone)
   block(x,y,z+.165,.046,1.682,.046,white)
   for s in [-1,1]:block(x,y+.267*s,z+.165,1.524,.038,.04,white)
  from room import obj as prop
  def lamp(x,y,z,sz):
   prop(r,'desklamp',{'Material':paint((.65,.49,.25),.24,2),'Material.002':paint((.92,.83,.64),.46,43)},V(x,y,z),sz)
  for x in [-1.973,-.893]:
   block(x,4.201,-3.185,.374,1.69,.049,paint((1,1,1),.82,42))
  block(-1.52,3.465,-3.63,1.18,.188,.54,timber)
  lamp(-1.706,3.565,-3.56,.0144)
  prop(r,'teddyBear',{'teddy':paint((.84,.72,.612),.89,0,F/'furn/teddyBear/teddy.jpg'),'eyes':steel},V(-1.231,3.68,-3.419),.0154,-21)
  for i in range(4):block(-1.339,3.58+i*.042,-3.78,.237,.039,.197,paint((.34,.28+i*.07,.235)),Y(10*i))
  block(-1.323,1.033,-3.836,1.418,.294,.594,paint((.41,.246,.124)))
  lamp(-.999,1.182,-3.667,.0159)
  block(-1.88,1.53,-3.99,.759,1.42,.445,timber)
  for i in range(3):
   block(-1.86,1.117+.407*i,-3.748,.695,.037,.235,white)
   for a in range(8):
    h=.249+.073*cos(i*5+a*3)
    block(-2.139+.064*a,1.14+.407*i+h*.5,-3.691,.061,h,.151,paint((.32+.18*cos(a*.6),.22+.12*cos(i+a),.214+.14*sin(a*2.))))
  block(2.28,3.54,-4.17,1.38,.33,.56,timber)
  for x in [2.09,2.56,-4.016]:
   block(x,4.286,-4.94,.375,.571,.043,paint((.75,.64,.394)))
   block(x,4.29,-4.901,.309,.489,.036,paint((.21,.25,.231)))
  for i in range(3):block(2.239,3.755+.089*i,-4.074,.366,.078,.225,timber,Y(i*13))
  block(1.,1.27,-3.54,1.34,2.342,.20,white)
  block(1.,1.24,-3.401,1.09,2.23,.121,paint((.141,.190,.173),.34,32))
  for x in [.746,1.256]:
   for y in [.78,1.832]:block(x,y,-3.33,.411,.849,.043,timber if y<1 else nightglass)
  for i in range(3):block(1.0,.123+i*.112,-2.37-i*.198,2.18-i*.075,.155,1.17,stone)
  for x in [.168,1.841]:
   block(x,1.483,-2.34,.143,2.397,.153,white)
   block(x,.582,-2.34,.315,.673,.311,brick)
   block(x,.924,-2.34,.355,.128,.331,stone)
  block(.179,2.00,-2.433,.178,.233,.153,glow)
  block(1.14,2.705,-2.93,2.389,.23,1.98,timber,X(-9.1))
  block(1.14,2.546,-1.964,2.409,.164,.102,white)
  block(4.03,1.485,-5.16,4.424,2.78,5.14,siding)
  obj(r,'garage-door',{'*':white,'glass':nightglass},V(4.03,1.422,-2.52),.01065,flat=True)
  block(4.03,2.836,-4.75,4.936,.222,5.93,slate)
  for x in (-5.036,-6.484,-7.932,-9.38,7.12):
   obj(r,'privacyFence2',{'*':timber},V(x,1.001,.122),1.79,pivot=V(-.78,-.06,0))
  obj(r,'mofx_mailbox',{'*':timber,'Metal':steel,'Flag':paint((.7,.11,.07))},V(-.724,.09,.905),.015,Y(17))
  obj(r,'classic-lamppost',{'*':steel,'Glass':glow},V(-2.97,.12,1.37),.196)
  self.globe=block(-2.97,3.61,1.37,.222,.315,.224,glow)
  self.trees=[]
  for x,z,sz,theta in [(-4.122,-.544,.738,1.3),(4.63,1.3,.79,42)]:
   obs=obj(r,'quakingAspen',{'*':timber,'leaves':paint((.261,.415,.246),.88,28)},V(x,0,z),sz,Y(theta),flat=True)
   for o,_,_ in obs:self.trees.append(o);o.skip=True
  block(-18.71,11,2.9,.01,45,66,paint((1,1,1),.8,30)).skip=True
  for i in range(7):
   x=-6.91-i*1.716
   y=3.068+1.03*sin(i*6.839)
   block(x,y*.5,-9.28,2.4,y,5.91,paint((.22,.243,.262)))
   block(x,y+.016,-9.28,2.8,.281,6.39,slate)
   for q in [0,1]:block(x-.36+q*.74,y-.74,-6.299,.38,.724,.078,paint((1.,.72,.41),.44,43 if (i+q)%3==0 else 44))
  block(0,13,-32,94,48,.14,paint((1,1,1),.8,30)).skip=True
  self.house=list(r.objects)
  self.car=obj(r,'fordFocus',{'*':paint((.128,.138,.16),.48),'black_rubber':paint((.13,.138,.14),.79),'chrome':paint((.8,.8,.82),.18,2),'glass':paint((.08,.14,.175),.18,33),'chrome_dark':steel,'chrome_matte':paint((.53,.55,.57),.33,2),'carPaint':paint((.165,.265,.34),.208,27),'glass_red':paint((1,0,0),.16,25),'white':white},V(0,0,0),.01)
  self.basics=[]
  for ob,p,g in self.car:
   org=V((.856 if g>2 else -.856),-.529,1.284 if g in (1,4) else -1.479) if g else V(0,0,0)
   self.basics.append((ob,ob.data[:,:3].copy()-org,ob.data[:,3:6].copy(),org,g))
  for s in []:
   for front in [True,False]:
    o=block(.701*s,-.175 if front else .046,2.014 if front else -2.029,.327,.115 if front else .183,.114,paint((1.,1.,1.),.135,26 if front else 25),Y(26*s*(1 if front else -1)))
    self.basics.append((o,o.data[:,:3].copy(),o.data[:,3:6].copy(),V(0,0,0),0))
  from cast import Reporter
  for mark in (True,False):
   actor=Reporter(r,mark);actor.seated()
   for ob,_,_,_ in actor.objs:
    ob.kind=45 if ob.kind==1 else 46 if ob.kind==13 else 48 if ob.kind==12 else 47
    self.basics.append((ob,ob.data[:,:3].copy(),ob.data[:,3:6].copy(),V(0,0,0),0))
  self.on=True
 def render(self,t):
  r=self.r
  if t<4.5:
   u=1 if t<0 else min(1,t/3.52);delta=1-(1-u)**1.75
   p=V(-7.67+delta*7.59,.881,3.633-.354*delta)
   rot=Y(100.-delta*7.6)
   r.car=p
   for ob,pts,n,org,g in self.basics:
    m=rot@X(1291*delta) if g else rot
    ob.data[:,:3]=pts@m.T+rot@org+p
    ob.data[:,3:6]=n@m.T;ob.b.write(ob.data)
   r.other=p+rot@V(-.70,-.17,2.01);r.glow=.21
   if t<0 or t>=3.4666:
    ds=max(0,t-3.466)
    r.glow=0
    return r.paint(p+V(3.22-.19*ds,.533+.023*ds,.82-.15*ds),p+V(0,.258,.0),40.,3.32+ds)
   return r.paint(V(8.1-1.13*delta,1.093+.101*t,14.15-.08*t),V(-1.55-.34*delta,2.89-.44*delta,-.74),43.99+.18*t,t,-.42+.62*delta)
  if self.on:
   for ob,*_ in self.basics:ob.hide=True
   self.on=False;r.car=V(60,0,0)
   enable(self.trees,False)
   for o in self.house:
    if o.data[:,0].min()>-.46 or o.data[:,1].max()<2.67 or o.data[:,0].max()< -2.99:o.hide=True
  u=np.clip((t-7.24)/3.51,0.,1.)
  r.light=V(-1.709,4.029,-3.56);r.glow=0
  return r.paint(V(-.037-.53*u,1.932+.50*u,4.05-1.41*u),V(-1.44+.019*sin(t*2.2),4.127+.069*u,-3.),37.8-7.5*u,t,.44-.35*u)
if __name__=='__main__':
 r=Night(int(sys.argv[1]));a=House(r)
 for arg in sys.argv[2:]:
  t=time.time();d=a.render(float(arg));print(arg,time.time()-t,flush=True)
  Image.frombytes('RGB',r.dim,d).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(B/('s'+arg+'.jpg'),quality=95)
