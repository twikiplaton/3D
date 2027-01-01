from draw import *
from room import box
import room, outside
from contextlib import contextmanager
from time import perf_counter
from collections import defaultdict
import sys,subprocess
D=Path('../build/n');OUT=Path('../review');lib=D/'props'
outside.B=lib
def paint(col,r=.71,k=0,tex=None):return tex,col,r,k
def model(r,name,mats,loc,s,angle=0,offset=None,flat=False):
 parts=outside.parse(name)
 if offset is None:
  p=np.concatenate([b[2] for b in parts]);offset=(p.max(0)+p.min(0))*.5;offset[1]=p[:,1].min()
 obs=[]
 for b,g,v,f,uv in parts:
  p=(v-offset)*s
  ob=Mesh(r,p@Y(angle).T+loc,f,uv,*mats[b if b in mats else '*'],flat=flat)
  obs.append((ob,p))
 return obs
def place(parts,p,Q):
 for ob,v in parts:ob.update(v@Q.T+p)
wood=paint((.79,.68,.56),.43,3,F/'grain.jpg')
dark=paint((.47,.35,.28),.41,3,F/'grain.jpg')
brass=paint((.89,.61,.33),.24,2)
fabric=paint((.465,.59,.52),.91,5,F/'rug.jpg')
ivory=paint((.82,.779,.695),.59)
black=paint((.082,.092,.099),.48,2)
carpet=paint((.42,.457,.543),.89,6,F/'rug.jpg')
wall=paint((.334,.463,.455),.875,7,F/'rug.jpg')
frag="""#version 330
in vec3 P,N;in vec2 st;out vec4 color;
uniform sampler2D tex, mirror;uniform sampler2DShadow sh;
uniform vec3 eye, lamp, tint, fill, back;uniform float rough;uniform int kind;uniform mat4 L;
uniform vec2 inv;
float sat(float x){return clamp(x,0.,1.);}
float hash(vec2 a){return fract(52.9819*fract(dot(a,vec2(.06711,.00584))));}
void main(){
 vec3 n=normalize(N);vec3 v=normalize(eye-P);if(dot(v,n)<0.)n=-n;
 if(kind==40){
  vec2 q=gl_FragCoord.xy*inv;
  color=vec4(texture(mirror,q).rgb*vec3(.875,.934,.951)+vec3(.009,.013,.018),1.);return;
 }
 vec4 tx=texture(tex,st);if(tx.a<.36)discard;
 vec3 c=tx.rgb*tint;
 vec3 V=normalize(lamp-P);float dd=dot(lamp-P,lamp-P);
 vec3 W=normalize(fill-P);vec3 rim=normalize(back-P);
 vec3 r=reflect(-v,n);
 float fres=pow(1.-sat(dot(n,v)),4.);
 float ro=rough;
 if(kind==3){
  vec3 g=texture(tex,vec2(P.x+.71*P.z,P.y+.32*P.z)*1.46).rgb;
  c=g*tint;
 }
 if(kind==4){color=vec4(vec3(3.1,1.67,.62)*(.48+.58*abs(n.x)+.18*n.z),1);return;}
 if(kind==5||kind==6||kind==7){
  float grain=texture(tex,vec2(P.x+.33*P.z,P.y-.71*P.z)*1.26).r;
  c=tint*(kind==7?.89+.14*grain:.61+.43*grain);
  if(kind==7)c*=.94+.035*cos(56.*P.x+32.*P.z);
 }
 if(kind==13 && (st.y>.593||st.x>.783)){
  float q=fract(st.y*14.);
  c=(vec3(.215,.392,.438)+vec3(.187,.162,.127)*smoothstep(.25,.28,q)*(1.-smoothstep(.325,.355,q)))*(.85+.19*texture(tex,vec2(.15,.20)+.092*fract(st*4.)).b);
 }else if(kind==13)c*=.78;
 if(kind==16&&P.y>.52){c=tint*(.87+.09*tx.b+.024*sin(st.y*444.));}
 if(kind==11)c=tint*(.15+.94*tx.r);
 if(kind==14)c=tint*(.76+.185*(1.-tx.a));
 if(kind==12){
  vec2 iris=st.x<.5?(st-vec2(.294,.296)):(st-vec2(.705,.704))*vec2(-1.,1.);
  float d=length(iris);float pupil=smoothstep(.048,.058,d);
  c=mix(c*.85,vec3(.044,.038,.028)+tx.rgb*vec3(.62,.67,.76)*pupil,1.-smoothstep(.11,.128,d));
 }
 c=c*c;
 vec4 q=L*vec4(P+n*.0026,1);vec3 uv=q.xyz/q.w*.5+.5;
 float shadow=1.;
 if(q.w>.01 && max(abs(uv.x-.5),abs(uv.y-.5))<.496){
  uv.z-=.00017/q.w;vec3 s=vec3(.00093,.0007,0.);
  shadow=.25*(texture(sh,uv+s)+texture(sh,uv-s)+texture(sh,uv+vec3(-s.y,s.x,0.))+texture(sh,uv+vec3(s.y,-s.x,0.)));
 }
 vec3 amber=vec3(1.0,.534,.257);vec3 dusk=vec3(.223,.448,.802);
 vec3 l1=amber*1.46/(.51+dd)*(.13+.87*shadow);
 float nl=dot(n,V);float nf=dot(n,W);
 float hair=(kind==11||kind==14)?.42:1.;
 vec3 incident=vec3(.118,.152,.193)*(.74+.32*n.y);
 float edge=pow(sat(dot(n,rim)),2.);
 if(kind==1){
  float under=.90+.10*n.y;float pore=hash(floor(st*2048.));
  c*=vec3(1.144,.997,.879)*(.942+.1*pore);
  incident+=l1*sat((nl+.36)/1.36)+dusk*.70*sat((nf+.20)/1.2)+vec3(.21,.183,.149)*sat(dot(n,v));
  color=vec4((c*incident*under+vec3(.011,.006,.005)*fres+.0019*pow(sat(dot(n,normalize(V+v))),9.))*vec3(.996,.978,.94)+edge*vec3(.116,.064,.045)*fres,1.);
  return;
 }
 incident+=l1*sat(nl)+dusk*.68*sat(nf)+vec3(.097,.087,.08)*sat(dot(n,v));
 incident+=edge*vec3(.115,.092,.096);
 vec3 rad=c*incident;
 if(kind==2 || kind==3 || kind==8 || kind==12){
  float ss=exp2(1.+7.6*(1.-ro));
  vec3 highlights=pow(sat(dot(n,normalize(V+v))),ss)*l1+pow(sat(dot(n,normalize(W+v))),ss)*dusk*.5;
  rad+=highlights*(kind==2?.58:.052)*(1.-ro);
  vec3 env=mix(vec3(.02,.019,.02),vec3(.21,.274,.36),sat(r.y+.33));
  env+=amber*2.2*smoothstep(.962-ro*.09,1.,dot(r,V))/(.54+dd);
  env+=dusk*smoothstep(.91,.975,dot(r,W));
  rad+=env*pow(1.-ro,1.8)*(kind==2?.58:.039+.47*fres);
 }
 if(kind==12){
  vec2 iris=st.x<.5?(st-vec2(.294,.296)):(st-vec2(.705,.704))*vec2(-1.,1.);
  rad+=vec3(.94,.84,.65)*(1.-smoothstep(.007,.02,length(iris-vec2(-.037,.042))));
  rad+=vec3(.22,.38,.51)*(1.-smoothstep(.002,.013,length(iris-vec2(.052,.021))));
 }
 if(kind==6)rad*=.8+.17*sin(64.*P.x);
 if(kind==11)rad+=.024*fres*amber+.007*pow(sat(dot(n,normalize(W+v))),12.);
 if(kind==19)rad*=.037;
 if(kind==21)rad=vec3(.099,.24,.434)*(.92+.18*sin(P.x*58.));
 color=vec4(rad,1.);
}"""
end="""#version 330
uniform sampler2D image1,depth;in vec2 co;out vec4 c;
uniform float seed,fade;
float z(vec2 u){return .045/(1.-.997*texture(depth,u).r);}
void main(){
 vec3 v=texture(image1,co).rgb;float dd=z(co);
 float ao=0.;vec2 o=vec2(.0022,.0007);
 for(int i=0;i<6;i++){
  float diff=dd-z(co+vec2(o.x*1.777,o.y));
  ao+=smoothstep(.002,.025,diff)*(1.-smoothstep(.04,.21,diff));
  o=mat2(-1.,.996,-.996,-1.)*o;
 }
 v*=1.-.079*ao;
 vec2 q=co-.5;v*=1.-.75*dot(q,q);
 v=v*(2.32*v+.195)/(v*(2.19*v+.704)+.212);
 float rain=fract(52.982*fract(dot(gl_FragCoord.xy+seed*47.,vec2(.06711,.00584))));
 c=vec4(fade*(sqrt(v)*vec3(.997,.995,.981)+vec3(.006,.01,.018)+.012*(rain-.5)),1.);
}"""
class Lens(Renderer):
 def __init__(self,w):
  c=self.c=gl.create_standalone_context(backend='egl');self.texcache={};self.objects=[]
  self.w=w;self.h=round(w*16/9);self.dim=(w,self.h)
  self.p=c.program(vertex_shader=vs,fragment_shader=frag)
  self.sp=c.program(vertex_shader=vs,fragment_shader="""#version 330
in vec2 st;uniform sampler2D tex;void main(){if(texture(tex,st).a<.38)discard;}""")
  self.p['sh'].value=1;self.p['mirror'].value=2;self.p['inv'].value=(1/w,1/self.h)
  self.post=c.program(vertex_shader="""#version 330
out vec2 co;void main(){co=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(co*2.-1.,0.,1.);}""",fragment_shader=end)
  self.post['depth'].value=1;self.quad=c.vertex_array(self.post,[])
  self.depth=c.depth_texture(self.dim);self.depth.compare_func=''
  self.col=c.texture(self.dim,4,dtype='f2')
  self.screen=c.framebuffer([self.col],self.depth)
  self.out=c.framebuffer([c.texture(self.dim,4)])
  self.mt=c.texture(self.dim,4,dtype='f2')
  self.mirror=c.framebuffer([self.mt],c.depth_renderbuffer(self.dim))
  self.dt=c.depth_texture((1280,1280));self.dt.repeat_x=self.dt.repeat_y=False
  self.shadowmap=c.framebuffer(depth_attachment=self.dt)
  self.static=[];self.cache={};self.last=None
 def lighting(self,lamp,fill,back,target):
  for k,v in zip(['lamp','fill','back'],[lamp,fill,back]):self.p[k].value=tuple(v)
  m=view(lamp,target,118,near=.088,far=10)
  put(self.sp,'MVP',m);put(self.p,'L',m)
 def shade(self,objs):
  self.c.enable_only(gl.DEPTH_TEST)
  self.shadowmap.use();self.shadowmap.clear(depth=1)
  for o in objs:
   if o.hide or o.kind in (4,40,21) or o.light:continue
   o.tex.use(0);o.svao.render()
  self.dt.use(1)
 def drawset(self,objs,pos,m):
  p=self.p;put(p,'MVP',m);p['eye'].value=tuple(pos)
  for o in objs:
   if o.hide:continue
   o.tex.use(0);p['kind'].value=o.kind;p['rough'].value=o.rough;p['tint'].value=o.tint;o.vao.render()
 def stage(self,key,buf,fixed,live,pos,m,clip=None):
  c=self.c;c.enable_only(gl.DEPTH_TEST)
  if key is not None and key in self.cache:
   c.copy_framebuffer(buf,self.cache[key]);buf.use()
  else:
   buf.use();buf.clear(.009,.015,.025,1,depth=1)
   self.drawset(fixed,pos,m)
   if key is not None:
    store=c.framebuffer([c.texture(self.dim,4,dtype='f2')],c.depth_texture(self.dim))
    c.copy_framebuffer(store,buf);self.cache[key]=store;buf.use()
  if clip is not None:c.scissor=clip
  self.drawset(live,pos,m)
  c.scissor=None
 def done(self,t,fade=1.):
  self.out.use();self.c.disable(gl.DEPTH_TEST);self.col.use(0);self.depth.use(1)
  self.post['seed'].value=t;self.post['fade'].value=fade;self.quad.render(vertices=3)
  return self.out.read(components=3,alignment=1)
def photo(s,t,name):
 start=perf_counter();data=s.render(t)
 im=Image.frombytes('RGB',s.r.dim,data).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
 im.save(name,quality=96);print(str(name),round(perf_counter()-start,2),flush=True)
def camera(pos,at,fov,roll=0):return view(pos,at,fov,9/16,Z(roll)@V(0,1,0),.045,15.)
