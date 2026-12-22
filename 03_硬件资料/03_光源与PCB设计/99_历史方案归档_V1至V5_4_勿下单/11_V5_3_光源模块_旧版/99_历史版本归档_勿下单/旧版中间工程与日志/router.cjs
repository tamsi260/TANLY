const fs=require('fs'),N=341,M=N*N,S=.2,C=160,ix=(x,y)=>Math.round(x/S)+C+(Math.round(y/S)+C)*N,pt=i=>[(i%N-C)/5,(Math.floor(i%M/N)-C)/5],b=new Int32Array(2*M),v=new Int32Array(M),nets={},bits={},input=require('./in.json')
for(let i=0;i<M;i++){
 let [x,y]=pt(i),r=Math.hypot(x,y)
 if(x<0||r<16.25||x< -25.2||r>27.1&&!(Math.abs(x)<9&&Math.abs(y)<30)&&!(x>23&&x<34&&Math.abs(y)<10)||Math.hypot(Math.abs(x)-18.102,Math.abs(y)-18.102)<3.4)b[i]=b[i+M]=v[i]=-1
}
for(let [n,X,Y,w,h,terminal] of input){
 let bit=bits[n]??=1<<Object.keys(bits).length
 if(terminal)(nets[n]??=[]).push(ix(X,Y))
 for(let a=-16;a<=16;a++)for(let j=-16;j<=16;j++){
 let i=ix(X,Y)+a+N*j,[x,y]=pt(i),d=Math.hypot(Math.max(0,Math.abs(x-X)-w),Math.max(0,Math.abs(y-Y)-h))
 if(d<.48)b[i]|=bit;if(d<.78)v[i]=-1
 }
}
let dirs=[1,-1,N,-N,N+1,N-1,1-N,-1-N],D=new Int32Array(2*M),prev=D.slice(),obs,via
function route(src,target,bit){
 D.fill(1e9);let q=[],left=0
 function put(j,d,i){if(D[j]<=d)return;D[j]=d;prev[j]=i;(q[d]??=[]).push(j);left++}
 for(let i of src)put(i,0,-1)
 for(let d=0;left&&d<20000;d++){
 let l=q[d];if(!l)continue
 while(l.length){let i=l.pop();left--;if(D[i]!=d)continue
 if(target.has(i)){let p=[];while(i!=-1){p.push(i);i=prev[i]}return p}
 for(let a=0;a<8;a++){let k=dirs[a],j=i+k;if(!(obs[j]&~bit))put(j,d+(a<4?10:14)+(i-prev[i]==k?0:18),i)}
 if(!via[i%M])put(i<M?i+M:i-M,d+260,i)
 }
 }
}
function block(i,bit,hole=false){
 for(let x=-5;x<=5;x++)for(let y=-5;y<=5;y++){
 let d=x*x+y*y,j=i+x+N*y
 if(d<(hole?17:10)){obs[j]|=bit;if(hole)obs[j+M]|=bit}
 if(d<(hole?30:17))via[j%M]=-1
 }
}
let best=9999
for(let trial=0;trial<50;trial++){
 obs=b.slice();via=v.slice();let paths=[],holes=[],fail=[]
 let order=Object.keys(nets).sort(()=>Math.random()-.5)
 order.sort((a,b)=>(b=='V_COM')-(a=='V_COM'))
 for(let n of order){
 let tar=new Set(nets[n]),tree=[nets[n][0]];tar.delete(tree[0])
 while(tar.size){
 let p=route(tree,tar,bits[n]);if(!p){fail.push(n);break}
 tar.delete(p[0]);tree.push(...p)
 for(let j=0;j<p.length;j++){
 let i=p[j];block(i,bits[n])
 if(j&&Math.abs(i-p[j-1])==M){holes.push([n,...pt(i)]);block(i%M,bits[n],true)}
 }
 paths.push([n,p.filter((i,j)=>!j||j==p.length-1||i-p[j-1]!=p[j+1]-i).map(i=>[...pt(i),1+Math.floor(i/M)])])
 }
 }
 let score=1000*fail.length+holes.length
 if(score<best){best=score;console.log(score,fail);fs.writeFileSync('route.json',JSON.stringify({holes,paths,fail}))}
}
