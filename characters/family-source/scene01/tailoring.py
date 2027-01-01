import numpy as np
def fit_shirt(a):
 # Compress the bottom rows towards the seated waist; retain fixed neckline and sleeve binding.
 sel=(np.arange(len(a))>=886)&(a[:,1]<2.6)&(np.abs(a[:,0])<1.82)
 p=a[sel].copy()
 x,y,z=p.T
 k=np.clip((2.6-y)/3.,0.,1.)
 w=np.clip((z+.11)/.77,0.,1.)
 p[:,1]=y+1.66*k**1.31+w*k*(.06*np.cos(x*3.9)+.055*np.sin(x*6.1+.7)+.045*x*x)
 p[:,0]=x*(1.+k*.032)
 p[:,2]=z*(1.+.112*k)+w*k*(.051*np.cos(y*13.1-x*1.96)+.019*np.cos(y*9+x*2.38))
 a[sel]=p
 return sel
def fit_pants(p,pos,hip,U):
 # Restore the waist as a continuous ring and let the thigh weights take over below the crease.
 rest=pos[:886];x,y,z=rest.T
 k=np.clip((y+.163)/.175,0,1)
 k=k*k*(3-2*k)
 waist=rest.copy()
 m=np.clip(z/.066,0.,1.)
 waist[:,1]=.110+y*.60+.012*m+.011*(np.abs(x)/.135)**2
 waist[:,2]=z+.012*m+np.maximum(-y,0)*.51*m
 waist[:,0]*=.978
 p[:886]+=(waist@U.T+hip-p[:886])*k[:,None]
 front=p[:886]-hip
 t=np.exp(-((front[:,0]/.050)**2+(front[:,2]-.128)**2/.008))
 p[:886,1]+=t*np.maximum(.05-front[:,1],0)*.88
 p[:886,2]-=.008*t
 return p
