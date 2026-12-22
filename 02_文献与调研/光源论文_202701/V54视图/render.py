def offset(i):
 z=[0,-68,145,48,24,78,108,-25,-133,213,213][i] if i<=10 else 78 if i<=24 else [177,230,272][(i-25)%3] if i<=36 else 330 if i==37 else 78 if i<=39 else 213 if i<=41 else 140
 return (0,(-35 if i==42 else 35 if i==43 else 0),z)
import sys,numpy as np,os
from PIL import Image
sys.path.insert(0,'.renderlib')
import mitsuba as mi
mi.set_variant('scalar_rgb')
T=mi.ScalarTransform4f
def rgb(v):return dict(type='rgb',value=v)
def render(mode,w,h,spp):
 assembly=mode=='assembly'
 D={'type':'scene','integrator':{'type':'path','max_depth':6},'sky':{'type':'constant','radiance':rgb([.39,.42,.47])}}
 for j,vec in enumerate([[-.8,.4,-1],[-.3,-1,-.1],[.2,.1,1]]):
  D['key'+str(j)]=dict(type='directional',direction=vec,irradiance=rgb([[1.6,1.55,1.48],[1.3,1.45,1.65],[1.,.96,.89]][j]))
 points=[]
 for i in range(44):
  a=np.load(f'oc{i}.npz');v=a['v'];f=a['f']
  if os.path.exists('mapped.npz'):
   m=np.load('mapped.npz');v=m[f'v{i}'];f=m[f'f{i}']
  if not assembly:v=v+offset(i)
  points.append(v)
  color=['e5e9ed','687f93','8999a9','c1cbd3','94dceb','eaeff2','528894','8196a6','8ad7ec','006659','ede8d8'][i] if i<11 else 'eea932' if i<25 else '8192a3' if i<37 else '344962' if i==37 else 'efe5cc' if i<42 else 'cf681b'
  c=(np.array(list(bytes.fromhex(color)))/255)**2.2
  mat=mi.load_dict(dict(type='roughplastic',alpha=.27,diffuse_reflectance=rgb(c.tolist())))
  prop=mi.Properties();prop['bsdf']=mat
  mesh=mi.Mesh('mesh'+str(i),len(v),len(f),prop)
  pm=mi.traverse(mesh);pm['vertex_positions']=v.astype('f').ravel();pm['faces']=f.astype('uint32').ravel();pm.update()
  D['m'+str(i)]=mesh
 view=np.array([.88,-.45,-.50]);view/=np.linalg.norm(view)
 up=np.array([0,0,1.]) if assembly else np.array([.45,.88,0.])
 right=np.cross(view,up);right/=np.linalg.norm(right);up=np.cross(right,view)
 P=np.vstack(points)
 u=P@right;z=P@up
 mid=right*(u.min()+u.max())/2+up*(z.min()+z.max())/2
 scale=max(np.ptp(u),np.ptp(z)*w/h)*.54
 D['sensor']=dict(type='orthographic',to_world=T.look_at(origin=(mid+view*800).tolist(),target=mid.tolist(),up=up.tolist())@T.scale([scale,scale,1]),film=dict(type='hdrfilm',width=w,height=h,pixel_format='rgba'),sampler=dict(type='independent',sample_count=spp))
 D['integrator']['hide_emitters']=True
 scene=mi.load_dict(D);img=np.array(mi.render(scene))
 a=img[:,:,3:];pix=np.clip(img[:,:,:3]+(1-a),0,1)
 Image.fromarray(np.uint8(pix**(1/2.2)*255)).save(mode+'.png')
n=int(sys.argv[1]);spp=int(sys.argv[2])
render('assembly',420*n,580*n,spp)
render('explosion',1520*n,390*n,spp)

