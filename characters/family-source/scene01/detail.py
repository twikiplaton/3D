from draw import *
from scipy.sparse import csr_matrix,eye,vstack
from scipy.spatial import cKDTree
def refine(v,f,u):
 # Linear subdivision stencil for per-frame cloth smoothing.
 f=np.asarray(f);u=np.array(u);nf=len(f);nv=len(v)
 e0=np.stack([f,np.roll(f,-1,1)],axis=2)
 e,idx,n=np.unique(np.sort(e0.reshape(-1,2),axis=1),axis=0,return_inverse=True,return_counts=True)
 idx=idx.reshape(-1,4);ne=len(e)
 def link(i,j,size):
  x=csr_matrix((np.ones(i.size),(i.ravel(),j.ravel())),shape=size)
  return x.multiply(1./np.maximum(x.sum(1),1)).tocsr()
 F=link(np.repeat(np.arange(nf),4),f,(nf,nv))
 E=link(np.repeat(np.arange(ne),2),e,(ne,nv))
 EF=link(idx,np.repeat(np.arange(nf),4),(ne,nf))
 VF=link(f,np.repeat(np.arange(nf),4),(nv,nf))
 VE=link(e,np.repeat(np.arange(ne),2),(nv,ne))
 d=np.maximum(np.bincount(e.ravel(),minlength=nv),1)[:,None]
 hard=np.zeros((nv,1));hard[e[n<2].ravel()]=1
 vert=eye(nv,format='csr')
 vert=vert+(VF@F+2*VE@E-3*vert).multiply((1-hard)/d)
 edges=E+((EF@F)-E).multiply(.5*(n[:,None]==2))
 st=vstack([vert,edges,F],format='csr')
 faces2=np.stack([f,idx+nv,np.repeat(np.arange(nf)[:,None],4,1)+nv+ne,np.roll(idx,1,1)+nv],-1)
 u2=np.stack([u,(u+np.roll(u,-1,1))*.5,np.repeat(u.mean(1,keepdims=True),4,1),(u+np.roll(u,1,1))*.5],2)
 return st,faces2.reshape(-1,4),u2.reshape(-1,4,2)
def strands(r,v,f):
 rng=np.random.default_rng(760)
 tri=np.asarray(f)[:,[0,1,2]]
 nm=normals(v,tri)
 p=v[tri]
 area=np.linalg.norm(np.cross(p[:,0]-p[:,1],p[:,0]-p[:,2]),axis=-1)
 choose=rng.choice(len(p),4000,p=area/area.sum())
 w=rng.dirichlet([1,1,1],size=len(choose))
 start=(p[choose]*w[:,:,None]).sum(1)
 nr=start-V(0,.526,.063)
 def normal(x):return x/(np.linalg.norm(x,axis=1,keepdims=True)+1.e-9)
 nr=normal(nr)
 flow=V(.46,-1,.12)+rng.standard_normal((len(w),3))*.28
 flow=normal(flow-nr*(flow*nr).sum(1,keepdims=True))
 side=normal(np.cross(flow,nr))
 length=rng.uniform(.007,.024,(len(w),1))
 height=rng.uniform(.001,.0032,(len(w),1))
 thick=rng.uniform(.00013,.00043,(len(w),1))
 verts=[]
 for a in [0,.32,.68,1]:
  cen=start+flow*(a*length)+nr*(height*(sin(pi*a)*1.15-.38+.28*a))
  h=thick*side*(1.-a*a*.96)
  verts.extend([cen-h,cen+h])
 p=np.stack(verts,axis=1).reshape(-1,3)
 f=(np.arange(len(w))[:,None,None]*8+np.array([[0,1,3,2],[2,3,5,4],[4,5,7,6]])).reshape(-1,4)
 ob=Mesh(r,p,f,np.zeros((len(f),4,2)),None,(.19,.127,.086),.71,11)
 ob.skip=True
 return ob,p
