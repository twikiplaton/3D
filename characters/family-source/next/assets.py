from people import *
from vorontsov import RIG
import json,struct,io
savepath=Path('../casting')
class Bundle:
 def __init__(self):
  self.data=bytearray()
  self.g=dict(asset={'version':'2.0','generator':'Delo001'},nodes=[],meshes=[],buffers=[],bufferViews=[],accessors=[],materials=[],scenes=[dict(nodes=[])],scene=0)
 def add(self,key,a):
  t=self.g.setdefault(key,[]);t.append(a);return len(t)-1
 def binary(self,b):
  i=self.add('bufferViews',dict(buffer=0,byteOffset=len(self.data),byteLength=len(b)))
  self.data.extend(b);self.data.extend(b'\0'*(-len(b)%4));return i
 def arr(self,a,dt='f',pos=False):
  a=np.ascontiguousarray(a,dtype=dt)
  d=dict(bufferView=self.binary(a.tobytes()),componentType={'f':5126,'H':5123,'I':5125}[dt],type={1:'SCALAR',2:'VEC2',3:'VEC3',4:'VEC4',16:'MAT4'}[a.shape[1] if a.ndim>1 else 1],count=len(a))
  if pos:d.update(min=a.min(0).tolist(),max=a.max(0).tolist())
  return self.add('accessors',d)
 def save(self,p):
  self.g['buffers']=[dict(byteLength=len(self.data))]
  g=json.dumps(self.g,separators=(',',':')).encode();g+=b' '*(-len(g)%4)
  p.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(g)+len(self.data),len(g),b'JSON')+g+struct.pack('<I4s',len(self.data),b'BIN\0')+self.data)
  print(p,p.stat().st_size,flush=True)
 def geom(self,name,pos,norm,uv,ix,c,rough,tex=None,jw=None,morph=None,glass=False):
  pbr=dict(baseColorFactor=np.r_[np.clip(c,0,1),.28 if glass else 1.].tolist(),metallicFactor=.04,roughnessFactor=rough)
  attr=dict(POSITION=self.arr(pos,pos=True),NORMAL=self.arr(norm))
  mat=dict(name=name,pbrMetallicRoughness=pbr,doubleSided=True)
  if glass:mat.update(alphaMode='BLEND')
  if tex:
   im=Image.open(tex);alpha='A' in im.getbands() and im.getchannel('A').getextrema()[0]<125
   buf=io.BytesIO()
   if alpha:im.info.clear();im.save(buf,'PNG');mat.update(alphaMode='MASK',alphaCutoff=.39)
   else:im.convert('RGB').save(buf,'JPEG',quality=96,subsampling=0)
   mat_id=self.add('images',dict(bufferView=self.binary(buf.getvalue()),mimeType='image/png' if alpha else 'image/jpeg'))
   pbr['baseColorTexture']=dict(index=self.add('textures',dict(source=mat_id)))
   attr.update(TEXCOORD_0=self.arr(uv*V(1,-1)+V(0,1)))
  if jw:attr.update(JOINTS_0=self.arr(jw[0],'H'),WEIGHTS_0=self.arr(jw[1]))
  pr=dict(attributes=attr,indices=self.arr(ix.ravel(),'I'),material=self.add('materials',mat))
  m=dict(name=name,primitives=[pr])
  if morph is not None:
   pr['targets']=[dict(POSITION=self.arr(p,pos=True)) for p in morph]
   m.update(weights=[0]*len(morph),extras=dict(targetNames=['Open','Purse','Wide','Close','Blink','Worry','Frown']))
  n=dict(name=name,mesh=self.add('meshes',m))
  if jw:n.update(skin=0)
  self.g['scenes'][0]['nodes'].append(self.add('nodes',n))
def character(kid):
 r=Lens(128);a=Family(r,kid,False);b=Bundle()
 J=a.j;dn=V(0,-a.parts[1][1][:,1].min(),0)
 bones=RIG['bones'];inv=[]
 allnames=names+[n for n in bones if n not in names]
 for n in allnames[len(names):]:J[n]=joint(body(kid),n)*a.sc
 for n in allnames:
  p=bones[n]['parent'];tr=J[n]-J[p] if p else J[n]+dn
  ch=[allnames.index(i) for i in allnames if bones[i]['parent']==n]
  idx=b.add('nodes',dict(name=n,translation=tr.tolist(),**({'children':ch} if ch else {})))
  if not p:b.g['scenes'][0]['nodes'].append(idx)
  m=np.eye(4);m[3,:3]=-J[n]-dn;inv.append(m.ravel())
 b.add('skins',dict(joints=list(range(len(allnames))),inverseBindMatrices=b.arr(np.array(inv))))
 textures={v:k for k,v in r.texcache.items()}
 for num,(ob,p,w,mat) in enumerate(a.parts):
  tex=textures[ob.tex];color=np.array(ob.tint)**2
  if num==0:
   p=a.stencil@p;w=a.stencil@w
   if kid:
    raw=np.array(Image.open(tex).convert('RGB'))
    h,width=raw.shape[:2];y,x=np.ogrid[:h,:width]
    v=1-y/h;mask=(v>.593)|(x/width>.783)
    stripe=((v*14)%1>.269)&((v*14)%1<.34)
    shade=np.clip(.9+.1*raw[:,:,2:3]/255.,0.,1.)
    dye=(np.array([55,100,112])+np.array([48,41,32])*stripe[...,None])*shade
    cloth=np.where(mask[...,None],dye,raw*.73)
   else:
    y,x=np.ogrid[:2048,:2048]
    cloth=np.clip((.915+.023*np.sin(y*1.187)+.025*np.cos(x*1.53))[...,None]*np.array([115,59,49]),0.,255.)
   tex=D/('knit'+str(num)+str(kid)+'.png');Image.fromarray(cloth.astype('uint8')).save(tex);color=np.ones(3)
  if isinstance(w,str):
   weights=np.zeros((len(p),len(names)))
   for i in range(len(p)):
    bone='eye.'+('L' if p[i,0]>0 else 'R') if num==2 else 'head'
    weights[i,indices[bone]]=1
  else:weights=w.toarray()
  if kid and num:
   wt=sum(weights[:,indices[n]] for n in names if n.startswith(('head','jaw','eye','oris','oculi','levat','orbicu','spe','riso','tongue')))
   p=p+(p-J['head'])*V(.14,.115,.105)*wt[:,None]
  ix,first,rev=np.unique(np.column_stack((ob.ix,ob.data[:,6:8])),axis=0,return_index=True,return_inverse=True)
  j=ob.ix[first];weights=weights[j]
  jj=np.argsort(-weights,axis=1)[:,:4];ww=np.maximum(0,np.take_along_axis(weights,jj,axis=1))
  ww[ww.sum(1)==0,0]=1;ww/=ww.sum(1,keepdims=True);jj[ww<1e-8]=0
  norm=normals(p,ob.idx)[j];norm[np.linalg.norm(norm,axis=1)<.5]=V(0,1,0)
  b.geom(['Clothing','Face','Eyes','Hair','Brows','Teeth'][num],p[j]+dn,norm,ix[:,1:],rev,color,ob.rough,tex,(jj,ww),a.morph[:,j] if num==1 else None)
 b.save(savepath/('Artem.glb' if kid else 'Mother.glb'))
if __name__=='__main__':
 character(True);character(False)
