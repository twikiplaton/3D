"""Prepare original Vorontsov variants from MakeHuman hm08 and proxy data."""
from pathlib import Path
import numpy as np
import json,re
ROOT=Path(__file__).resolve().parent
LIB=ROOT.parent/'scratch'
MH=LIB/'mh/makehuman/data'
EX=LIB/'assets/base'
TEX=LIB/'tex'
RIG=json.loads((MH/'rigs/default.mhskel').read_text())
WEIGHTS=json.loads((MH/'rigs/default_weights.mhw').read_text())['weights']
tpaths={x.stem:x for x in (MH/'targets').glob('*/*.target')}
tpaths.update({x.stem:x for x in (MH/'targets/expression/units/caucasian').glob('*.target')})
def readobj(path,body=False):
    v=[];vt=[];fs=[];uv=[];group=''
    for l in path.open(encoding='utf8',errors='replace'):
        l=l.strip()
        if l.startswith('v '):v.append([float(x) for x in l.split()[1:4]])
        if l.startswith('vt '):vt.append([float(x) for x in l.split()[1:3]])
        if l.startswith('g '):group=l.split()[1]
        if l.startswith('f ') and (not body or group=='body'):
            face=[p.split('/') for p in l.split()[1:]]
            fs.append([int(z[0])-1 for z in face])
            uv.append([vt[int(z[1])-1] for z in face])
    return np.array(v,dtype=float),fs,uv
BASE,faces,uvs=readobj(MH/'3dobjs/base.obj',True)
def target(v,name,w):
    if name.startswith('*'):
        for side in ['l-','r-']:target(v,side+name[1:],w)
        return
    if abs(w)<1e-6:return
    data=np.loadtxt(tpaths[name],ndmin=2)
    if len(data):v[data[:,0].astype(int)]+=data[:,1:]*w
def deform(ID):
    m=ID[1]=='1'; a=ID[0]=='A'
    v=BASE.copy()
    target(v,'caucasian-male-young',1)
    target(v,'universal-male-young-maxmuscle-averageweight',.3 if m else .09)
    target(v,'universal-male-young-averagemuscle-minweight',.1 if m else .28)
    common={'*ear-scale-decr':.16,'*ear-wing-decr':.23,'mouth-scale-horiz-incr':.12,'neck-scale-horiz-incr':.06 if m else 0,'*eye-bag-incr':.21 if m else .08,'nose-scale-vert-incr':.12,'eyebrows-trans-down':.08 if m else .02,'mouth-upperlip-height-decr':.2,'mouth-lowerlip-height-decr':.13,'*eye-scale-incr':.14 if m else .22,'*cheek-bones-incr':.18 if m else .10,'head-age-incr':.1 if m else 0,'mouth-angles-up':.07 if m else 0,'eyebrows-left-down':.22 if m else .12,'eyebrows-right-down':.08 if m else .18,'eyebrows-right-extern-up':.14 if m else 0,'eyebrows-left-inner-up':0 if m else .12,'eye-right-slit':.11 if m else 0,'eye-left-slit':.12 if m else 0}
    profiles={
    'A1':{'head-square':.48,'head-rectangular':.25,'chin-width-incr':.32,'chin-cleft-incr':.32,'chin-prominent-incr':.24,'nose-curve-convex':.21,'nose-hump-incr':.12,'nose-point-down':.14,'nose-width1-incr':.14,'*eye-corner2-up':.16,'eyebrows-angle-down':.20,'forehead-temple-decr':.20,'*cheek-volume-decr':.15,'chin-bones-incr':.22,'mouth-compression':.16},
    'A2':{'head-square':.20,'head-oval':.37,'chin-width-incr':.06,'chin-cleft-incr':.35,'chin-prominent-incr':.07,'nose-curve-convex':.20,'nose-point-down':.05,'nose-width1-incr':.08,'*eye-corner2-up':.12,'eyebrows-angle-down':.10,'*cheek-volume-incr':.13,'mouth-parling':.09,'mouth-lowerlip-volume-incr':.14},
    'B1':{'head-diamond':.15,'head-rectangular':.27,'chin-height-incr':.27,'chin-width-decr':.13,'chin-prominent-incr':.2,'nose-scale-horiz-decr':.17,'nose-scale-depth-incr':.26,'nose-greek-incr':.23,'*eye-trans-in':.1,'*eye-corner1-down':.12,'*cheek-volume-decr':.09,'mouth-scale-horiz-incr':.20,'mouth-dimples-in':.33,'forehead-trans-backward':.10,'eyebrows-angle-up':.13,'mouth-retraction':.08},
    'B2':{'head-invertedtriangular':.26,'head-oval':.12,'head-round':.38,'head-fat-incr':.12,'chin-height-incr':.10,'chin-width-decr':.20,'nose-greek-incr':.22,'nose-scale-horiz-decr':.13,'nose-scale-depth-incr':.09,'nose-point-up':.26,'*eye-corner1-down':.29,'*eye-trans-in':.09,'*eye-height2-incr':.12,'mouth-scale-horiz-incr':.21,'mouth-dimples-in':.26,'eyebrows-angle-up':.12,'mouth-parling':.055,'*cheek-trans-up':.21}}
    for n,k in {**common,**profiles[ID]}.items():target(v,n,k)
    return v
def proxy(v,part):
    p=(MH if part.startswith('eyes') else EX)/part
    p=p/p.name
    orig,fs,uv=readobj(p.with_suffix('.obj'))
    raw=p.with_suffix('.mhclo').read_text()
    scale=np.ones(3)
    for axis,l,h,val in re.findall(r'([xyz])_scale\s+(\d+)\s+(\d+)\s+([.\d]+)',raw):
        ax='xyz'.index(axis);scale[ax]=abs(v[int(l),ax]-v[int(h),ax])/float(val)
    lines=re.split(r'\nverts *\d*\s*\n',raw,1)[1].splitlines()
    rem=set()
    if 'delete_verts' in raw:
        for x,y in re.findall(r'(\d+)(?:\s*-\s*(\d+))?',raw.split('delete_verts')[1]):
            rem.update(range(int(x),int(y or x)+1))
    vv=[];refs=[]
    for l in lines:
        s=l.split()
        if len(vv)==len(orig):break
        if not s or not s[0].isnumeric():continue
        if len(s)==1:
            vv.append(v[int(s[0])]);refs.append([(int(s[0]),1.)])
        else:
            inds=list(map(int,s[:3]));w=list(map(float,s[3:6]));d=np.array(list(map(float,s[6:9])))
            vv.append(np.dot(w,v[inds])+d*scale)
            refs.append(list(zip(inds,w)))
    assert len(vv)==len(orig),(part,len(vv),len(orig))
    return np.array(vv),fs,uv,rem,refs
def joint(v,name,end='head'):
    key=RIG['bones'][name][end]
    return v[RIG['joints'][key]].mean(axis=0)
def local(v):
    return v[..., [0,2,1]]*np.array([1,-1,1])
def centered(ID):
    v=deform(ID);c=(joint(v,'eye.L')+joint(v,'eye.R'))/2
    return v-c
if __name__=='__main__':
    v=centered('A1');print(v.shape,len(faces),max(max(f) for f in faces))
    for i,j in [(5399,11998),(962,5320),(791,881)]:print(BASE[i]-BASE[j],v[i]-v[j])
    for n in ('eye.L','head','neck03','jaw','upperarm01.L','lowerarm01.L','wrist.L'):print(n,joint(v,n),joint(v,n,'tail'))
    for n in ('eyes/high-poly','eyebrows/eyebrow009','eyelashes/eyelashes01','hair/short01','clothes/male_casualsuit05'):
        a=proxy(v,n)[0];print(n,a.shape,a.min(0),a.max(0))
    b=v[:max(max(f) for f in faces)+1]
    print('top',b[b[:,1].argmax()])
    for y in np.arange(-1.5,1.27,.1):
        sel=b[abs(b[:,1]-y)<.066]
        if len(sel):print(round(y,2),np.round([sel[:,0].max(),sel[:,2].min(),sel[:,2].max()],3))
