"""First pass only. Assumed diffuse walls and PCB, point LEDs, no diffuser or rod.
z=0 is the exit. Radius of the optical volume is min(R, a + k*z).
Photon losses include BOTH absorption and transmission. No external library beyond NumPy.
"""
from design import out,table
import numpy as np
def run(label,h,ztop,a,R,r,offset,wall,pcb,seed=1234,n=100000):
    rng=np.random.default_rng(seed)
    def sample(normal):
        # cosine-law hemisphere in the wall's local basis
        aux=np.zeros_like(normal);aux[:,0]=1
        aux[abs(normal[:,0])>.9]=[0,1,0]
        u=np.cross(normal,aux)
        u/=np.linalg.norm(u,axis=1)[:,None]
        v=np.cross(normal,u)
        q=rng.random(len(normal));t=rng.uniform(0,np.pi*2,len(normal))
        return normal*np.sqrt(1-q[:,None])+np.sqrt(q[:,None])*(u*np.cos(t[:,None])+v*np.sin(t[:,None]))
    p=np.tile([float(r),0.,h-offset],(n,1))
    d=sample(np.tile([0.,0.,-1.],(n,1)))
    k=(R-a)/ztop
    direct=low=total=wloss=bloss=0
    with np.errstate(invalid='ignore',divide='ignore'):
        for step in range(500):
            if not len(p):break
            x,y,z=p.T;dx,dy,dz=d.T
            # positive intersection with end plane, upper cylinder, cone
            tplane=np.where(dz>0,(h-z)/dz,-z/dz)
            A=dx*dx+dy*dy;B=x*dx+y*dy;C=x*x+y*y
            tcyl=(-B+np.sqrt(np.maximum(0,B*B-A*(C-R*R))))/A
            aa=A-k*k*dz*dz;bb=B-(a+k*z)*k*dz;cc=C-(a+k*z)**2
            disc=bb*bb-aa*cc
            tcone=(-bb+np.sqrt(np.maximum(0,disc)))/aa
            tcone=np.where((disc>=0)&(tcone>1e-8),tcone,np.inf)
            t=np.minimum(np.minimum(tplane,tcyl),tcone)
            assert np.min(t)>-1e-6
            p=p+t[:,None]*d
            assert np.max(np.hypot(p[:,0],p[:,1])-np.minimum(R,a+k*p[:,2]))<1e-5
            escape=(t==tplane)&(dz<0);back=(t==tplane)&~escape
            if step==0:direct=int(escape.sum())
            total+=int(escape.sum())
            low+=int((escape&(dz<-np.cos(np.radians(15)))).sum())
            norm=-p.copy()
            norm[:,2]=np.where(t==tcyl,0,k*(a+k*p[:,2]))
            norm[back]=[0,0,-1]
            lost=(rng.random(len(p))>np.where(back,pcb,wall))&~escape
            bloss+=int((lost&back).sum());wloss+=int((lost&~back).sum())
            keep=~(lost|escape);p=p[keep];norm=norm[keep]
            norm/=np.linalg.norm(norm,axis=1)[:,None]
            d=sample(norm)
    assert total+wloss+bloss+len(p)==n
    return [label,wall,pcb,n]+[round(100*i/n,3) for i in (direct,total,low,wloss,bloss,len(p))]
if __name__=='__main__':
    rows=[]
    for wall in (.90,.95,.98):
        for label,v in [('旧内环',(7.95,5.74,3.04845,7.684,2.35,.8)),('旧外环',(7.95,5.74,3.04845,7.684,5.65,.8)),('新版单环',(15.95,8.95,3,13.5,9.2,1.35))]:
            row=run(label,*v,wall,.78);print(row,flush=True);rows.append(row)
    for pcb in (.85,.92,.96):
        rows.append(run('新版单环',15.95,8.95,3,13.5,9.2,1.35,.95,pcb))
    table('光线估算_无扩散片.csv',['结构','假设白壁反射率','假设板面反射率','样本数','直达占发射%','到喉口含直达%','其中15度内占发射%','腔壁损失含吸收透射%','板面损失%','未收敛%'],rows)
