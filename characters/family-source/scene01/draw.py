import numpy as np, moderngl as gl
from pathlib import Path
from PIL import Image
from math import cos,sin,radians,pi,tan
F=Path('../build/s01')
V=lambda *x:np.array(x,dtype=float)
def unit(x):return x/max(1e-10,np.linalg.norm(x))
def X(d):
 a=radians(d);c,s=cos(a),sin(a);return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def Y(d):
 a=radians(d);c,s=cos(a),sin(a);return np.array([[c,0,s],[0,1,0],[-s,0,c]])
def Z(d):
 a=radians(d);c,s=cos(a),sin(a);return np.array([[c,-s,0],[s,c,0],[0,0,1]])
def view(pos,at,fov,aspect=1.,up=V(0,1,0),near=.024,far=9):
 z=unit(pos-at);x=unit(np.cross(up,z));y=np.cross(z,x)
 m=np.eye(4);m[:3,:3]=np.array([x,y,z]);m[:3,3]=-m[:3,:3]@pos
 k=1/tan(radians(.5*fov));return np.array([[k/aspect,0,0,0],[0,k,0,0],[0,0,(far+near)/(near-far),2*near*far/(near-far)],[0,0,-1,0]])@m
def put(p,key,M):p[key].write(np.ascontiguousarray(M.T,'f').tobytes())
def normals(v,f):
 a,b,c=v[f[:,0]],v[f[:,1]],v[f[:,2]]
 n=np.cross(b-a,c-a)
 i=f.T.ravel()
 s=np.stack([np.bincount(i,np.tile(x,3),minlength=len(v)) for x in n.T],-1)
 return s/np.sqrt((s*s).sum(1,keepdims=True)+1.e-23)
vs='''#version 330
uniform mat4 MVP; in vec3 vert, norm; in vec2 uv; out vec3 P,N; out vec2 st;
void main(){P=vert;N=norm;st=uv;gl_Position=MVP*vec4(vert,1);}'''
fs='''#version 330
in vec3 P,N; in vec2 st;out vec4 color;
uniform sampler2D tex;uniform sampler2DShadow sh,sh2;uniform samplerCube env;
uniform mat4 L1,L2;uniform vec3 eye,tint,lamp;uniform float rough;uniform int kind,probe;
float sat(float a){return clamp(a,0.,1.);}
float shadow(sampler2DShadow s,vec4 p,float bias){
 vec3 t=p.xyz/p.w*.5+.5; if(p.w<0.||max(abs(t.x-.5),abs(t.y-.5))>.498)return 1.;
 t.z-=bias/p.w;
 vec3 off=vec3(.00065,.00065,0.);
 return (texture(s,t+off)+texture(s,t-off)+texture(s,t+vec3(off.x,-off.y,0.))+texture(s,t+vec3(-off.x,off.y,0.)))*.25;
}
vec3 lit(vec3 a,vec3 n,vec3 v,vec3 l,vec3 energy,float r,float m) {
 float nl=dot(n,l); vec3 h=normalize(l+v);float nh=sat(dot(n,h));
 float sp=exp2(1.5+8.*(1.-r));
 float spec=pow(nh,sp)*(.028*sp+.45)*sat(nl*3.);
 vec3 f=mix(vec3(.13),a,m);
 vec3 dif=a*max(0.,nl)*(1.-m);
 if(kind==1)dif=a*(max(nl,0.)*.74+.26*max(0.,.68*nl+.32))+a*vec3(.11,.015,.005)*sat(-nl);
 return energy*(dif+f*spec);
}
void main(){
 vec4 samp=texture(tex,st);
 if(samp.a<.32)discard;
 vec3 a=samp.rgb*tint;
 vec2 iris=st.x<.5?(st-vec2(.294,.296)):(st-vec2(.705,.704))*vec2(-1.,1.);
 if(kind==12) {
  float d=length(iris);
  float pup=smoothstep(.046,.058,d);
  float ring=1.-smoothstep(.110,.125,d);
  a=mix(a*.91,vec3(.052,.037,.033)+samp.rgb*vec3(.64,.65,.68)*pup,ring);
 }
 if(kind==13){
  vec2 thread=st*vec2(901.,1451.);
  float texel=.969+.021*sin(thread.x*6.283)*sin(thread.y*6.283);
  if(st.y>.593 || st.x>.783){
   vec3 base=vec3(.225,.405,.457);
   float sy=fract(st.y*14.0);
   float band=smoothstep(.25,.28,sy)*(1.-smoothstep(.325,.355,sy));
   a=base*(1.02+.13*texture(tex,vec2(.062,.794)+st*.03).r)+vec3(.24,.18,.13)*band;
   a*=.83+.22*texture(tex,vec2(.228+.08*st.x,.189+.16*st.y)).b;
  }else{a=samp.rgb*vec3(.74,.78,.76);}
  a*=texel*(.92+.135*texture(tex,vec2(.13,.185)+.135*fract(st*4.)).b);
 }
 if(kind==14) a=vec3(.363,.254,.193)*(.95+.4*(1.-samp.a));
 if(kind==11) a=vec3(.244,.166,.103)*(.41+1.32*samp.r+.17*samp.g);
 vec3 v=normalize(eye-P); vec3 n=normalize(N);
 if(dot(n,v)<0.)n=-n;
 if(kind==3){a=texture(tex,vec2(P.x+.8*P.z,P.y+.25*P.z)).rgb*tint;} if(kind==7){a=texture(tex,P.xz*.79).rgb*tint;}float r=rough,m=kind==2? .92:0.;
 if(kind==4){color=vec4(vec3(3.1,1.57,.54)*(1.1-abs(n.y)*.48),1);return;}
 if(kind==6){vec2 pt=fract(P.xy*4.)-.5;float d=length(pt);float mark=smoothstep(.08,.07,abs(pt.x)*.7+abs(pt.y));a*=1.-.11*mark;}
 if(kind==7){vec2 pt=P.xz+vec2(.04,-.42);float d=length(pt);a*=1.-.5*smoothstep(.030,.024,abs(d-.68)); a*=1.-.3*smoothstep(.008,.005,abs(d-.625));}
 if(kind==3){r+=.17*(samp.r-.5);}
 if(kind==5){a*=.92+.08*cos(930.*P.y)*cos(1060.*P.x);}
 a=a*a;
 vec3 l=lamp-P;float d=dot(l,l);l=normalize(l);
 vec3 k=normalize(vec3(1.34,1.7,1.28)-P);
 float vis=shadow(sh,L1*vec4(P+n*.0019,1),.00016);
 float vc=shadow(sh2,L2*vec4(P+n*.0016,1),.000095);
 float room=smoothstep(-.75,-.365,P.z)*.97+.03;
 float ground=smoothstep(-.018,.125,P.y)*.62+.38;
 vec3 ambient=vec3(.105,.146,.21)*(.76+.32*n.y)+vec3(.08,.034,.014)*sat(-n.x);
 vec3 rad=a*ambient*ground;
 rad+=lit(a,n,v,l,vec3(1.,.493,.192)*(.41/(.08+d))*(.06+.94*vis),r,m);
 rad+=lit(a,n,v,k,vec3(.116,.237,.397)*(.24+.76*vc),r,m);
 rad+=lit(a,n,v,normalize(vec3(-.26,.51,1.)),vec3(.20,.181,.15),max(.53,r),m);
 vec3 refl=reflect(-v,n);
 float f=.028+.62*pow(1.-sat(dot(n,v)),5.);
 if(probe==0 && (kind==2||kind==3||kind==8||kind==1)){
  vec3 reflColor=textureLod(env,refl,r*6.5).rgb;
  reflColor+=vec3(1.9,1.17,.54)*smoothstep(.986-r*.13,1.,dot(refl,l))/(.46+d);
  reflColor+=vec3(.54,.78,1.0)*smoothstep(.95-r*.1,1.,dot(refl,k));
  rad+=reflColor*mix(vec3(f),.94*a+.15,m)*pow(1.-r,1.5);
 }
 if(kind==8){rad+=vec3(1.,.81,.54)*pow(sat(dot(refl,l)),260.)*3.+vec3(.78,.9,1.)*pow(sat(dot(refl,k)),340.)*2.;}
 if(kind==9)room=.002;
 if(kind==12){
  rad*=1.01;
  rad+=vec3(1.32,1.12,.91)*(1.-smoothstep(.011,.024,length(iris-vec2(-.037,.033))));
  rad+=vec3(.50,.63,.72)*(1.-smoothstep(.006,.015,length(iris-vec2(.045,.016))));
 }
 if(kind==10)room*=smoothstep(-.557,-.365,P.z);
 if(kind==1)rad*=vec3(1.2,.935,.80);
 rad*=room;
 if(kind==10)rad*=vec3(.46,.74,1.);
 color=vec4(rad,1.);
}'''
post='''#version 330
in vec2 co;out vec4 color;uniform sampler2D col,dep;uniform vec2 pix;uniform float time,fade;
float z(vec2 uv){return .024/(1.-.9973333*texture(dep,uv).r);}
void main(){
 float depth=z(co);
 vec3 c=texture(col,co).rgb;
 float occ=0.;vec2 off=vec2(.0037,0.);
 vec3 blur=vec3(0.);
 for(int i=0;i<10;i++){
  vec2 xy=off*vec2(1.7778,1.);
  float d=depth-z(co+xy);
  occ+=smoothstep(.0012,.023,d)*(1.-smoothstep(.035,.19,d));
  blur+=max(texture(col,co+xy*1.3).rgb-vec3(.83),vec3(0.));
  off=mat2(-.854,.784,-.784,-.854)*off;
 }
 c*=1.-occ*.068;
 c+=.028*blur;
 vec2 q=co-.5;float fadeEdge=1.-.80*dot(q,q);
 c*=max(.18,fadeEdge)*.78;
 c=c*(2.10*c+.18)/(c*(2.02*c+.70)+.208);
 c=sqrt(max(c,vec3(0.)));
 float grain=fract(52.982*fract(dot(gl_FragCoord.xy+time*51.,vec2(.06711,.00584))));
 color=vec4((c*vec3(.978,.988,1.)+vec3(.009,.012,.019)+.017*(grain-.5))*fade,1.);
}'''
class Renderer:
 def __init__(self,width=540):
  self.w=width;self.h=round(width*16/9)
  c=self.c=gl.create_standalone_context(backend='egl');self.objects=[];self.texcache={}
  self.p=c.program(vertex_shader=vs,fragment_shader=fs)
  self.sp=c.program(vertex_shader=vs,fragment_shader='''#version 330
in vec2 st;uniform sampler2D tex;void main(){if(texture(tex,st).a<.32)discard;}''')
  self.post=c.program(vertex_shader='''#version 330
out vec2 co;void main(){co=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(co*2.-1.,0.,1.);}''',fragment_shader=post)
  self.quad=c.vertex_array(self.post,[])
  self.dim=(self.w,self.h)
  self.col=c.texture(self.dim,4,dtype='f2');self.dep=c.depth_texture(self.dim);self.dep.compare_func=''
  self.col.repeat_x=self.col.repeat_y=self.dep.repeat_x=self.dep.repeat_y=False
  self.screen=c.framebuffer([self.col],self.dep)
  self.out=c.framebuffer([c.texture(self.dim,4)])
  self.lamp=V(-.418,.789,-.125)
  self.env=c.texture_cube((256,256),4,dtype='f2')
  self.pb=c.framebuffer([c.texture((256,256),4,dtype='f2')],c.depth_renderbuffer((256,256)))
  self.shadows=[]
  for i,(pos,at,fov,d) in enumerate([(self.lamp,V(.21,.51,-.04),132,1536),(V(1.34,1.7,1.28),V(-.04,.39,.08),58,2048)]):
   dt=c.depth_texture((d,d));dt.repeat_x=dt.repeat_y=False
   mat=view(pos,at,fov,near=.06)
   self.shadows.append((c.framebuffer(depth_attachment=dt),dt,mat))
   put(self.p,'L'+str(i+1),mat)
   self.p[['sh','sh2'][i]].value=i+1
  self.p['lamp'].value=tuple(self.lamp);self.p['env'].value=3
  self.post['dep'].value=1
  self.init=False
 def texture(self,path):
  if path not in self.texcache:
   im=Image.open(path).convert('RGBA').transpose(Image.Transpose.FLIP_TOP_BOTTOM) if path else Image.new('RGBA',(1,1),'white')
   tex=self.c.texture(im.size,4,im.tobytes());tex.build_mipmaps(); self.texcache[path]=tex
  return self.texcache[path]
 def shadow(self):
  self.c.enable_only(gl.DEPTH_TEST)
  for i,(buf,tex,mat) in enumerate(self.shadows):
   buf.use();buf.clear(depth=1);put(self.sp,'MVP',mat)
   for o in self.objects:
    if o.kind==4 or o.hide or (i==0 and o.light):continue
    o.tex.use(0);o.svao.render()
   tex.use(i+1)
 def draw(self,buf,pos,mvp,probe=False):
  buf.use();buf.clear(.006,.008,.013,1,depth=1)
  p=self.p;put(p,'MVP',mvp);p['eye'].value=tuple(pos);p['probe'].value=int(probe)
  for o in self.objects:
   if o.hide or (probe and o.skip):continue
   o.tex.use(0);p['kind'].value=o.kind;p['rough'].value=o.rough;p['tint'].value=o.tint;o.vao.render()
 def render(self,pos,at,fov,up,t,fade=1):
  self.shadow()
  if not self.init:
   orig=V(.18,.78,-.31)
   for i,(di,upv) in enumerate([((1,0,0),(0,-1,0)),((-1,0,0),(0,-1,0)),((0,1,0),(0,0,1)),((0,-1,0),(0,0,-1)),((0,0,1),(0,-1,0)),((0,0,-1),(0,-1,0))]):
    self.draw(self.pb,orig,view(orig,orig+di,90,1,V(*upv)),True)
    self.env.write(i,self.pb.read(components=4,dtype='f2'))
   self.env.build_mipmaps();self.env.use(3);self.init=True
  self.draw(self.screen,pos,view(pos,at,fov,self.w/self.h,up))
  self.out.use();self.c.disable(gl.DEPTH_TEST);self.col.use(0);self.dep.use(1);self.post['time'].value=t;self.post['fade'].value=fade;self.quad.render(vertices=3)
  return self.out.read(components=3,alignment=1)
class Mesh:
 def __init__(self,r,v,faces,uv,tex=None,tint=(1,1,1),rough=.7,kind=0,flat=False):
  self.hide=False;self.tex=r.texture(tex);self.tint=tuple(tint);self.rough=rough;self.kind=kind;self.light=False;self.skip=False
  f=[];st=[]
  for p,u in zip(faces,uv):
   for i in range(1,len(p)-1):f.append((p[0],p[i],p[i+1]));st.extend((u[0],u[i],u[i+1]))
  self.idx=np.array(f,np.int32);self.ix=self.idx.ravel();self.data=np.empty((len(st),8),'f');self.data[:,6:]=np.array(st)
  c=r.c;self.b=c.buffer(reserve=self.data.nbytes,dynamic=True)
  self.vao=c.vertex_array(r.p,[(self.b,'3f 3f 2f','vert','norm','uv')]);self.svao=c.vertex_array(r.sp,[(self.b,'3f 12x 2f','vert','uv')])
  self.flat=flat;self.update(v);r.objects.append(self)
 def update(self,v):
  self.data[:,:3]=v[self.ix]
  if self.flat:
   a,b,c=self.data[:,:3].reshape(-1,3,3).transpose(1,0,2);self.data[:,3:6]=np.repeat(np.cross(b-a,c-a),3,axis=0)
  else:self.data[:,3:6]=normals(v,self.idx)[self.ix]
  self.b.write(self.data)
