from acting import *
def safe(j,side,o,e,w,strength=1):
 # Preserve roll about the palm axis, limit wrist flexion, keep the four metacarpals rigid.
 d=unit(w-e);a=o[:,1]
 theta=np.degrees(np.arccos(np.clip(a@d,-1,1)))
 if theta<14:return o
 target=14+12*np.tanh((theta-14)/12)
 return rotmix(o,swing(a,d)@o,strength*(theta-target)/theta)
