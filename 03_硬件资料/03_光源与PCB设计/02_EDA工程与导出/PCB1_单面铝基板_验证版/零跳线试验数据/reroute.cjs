const fs=require('fs'),pads=require('./led.json'),S=+process.argv[2],C=Math.ceil(900/S),N=2*C+1,M=N*N,idx=(x,y)=>Math.round(x/S)+C+N*(Math.round(y/S)+C),xy=i=>[(i%N-C)*S,(Math.floor(i/N)-C)*S]
let nets={},bits={},base=new Int32Array(M),obs=base
let seed=317,rand=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296)
for(let i=0;i<M;i++)if(Math.hypot(...xy(i))>854)base[i]=-1
const mode=process.argv[4]
if(mode=="compact"){
 let tp=require("./tp.json"),seen=new Set(["TH_PAD"])
 for(let p of tp.reverse())if(!seen.has(p[0])){seen.add(p[0]);pads.push(p)}
}
if(mode=="tp")pads.push(...require("./tp.json"))
for(let [n,x,y,w,h,u,v,name] of pads){
 if(n!='hole')(nets[n]??=[]).push(idx(x,y))
 let b=n=='hole'?-1:(bits[n]??=1<<Object.keys(bits).length)
 for(let a=-Math.ceil(95/S);a<=Math.ceil(95/S);a++)for(let j=-Math.ceil(95/S);j<=Math.ceil(95/S);j++){
 let i=idx(x,y)+a+j*N,[X,Y]=xy(i);X-=x;Y-=y
 let dist=n=='hole'?Math.hypot(X,Y)-55:name=='TP'?Math.hypot(X,Y)-17:Math.hypot(Math.max(0,Math.abs(X*u+Y*v)-w),Math.max(0,Math.abs(Y*u-X*v)-h))
 if(dist<(n=='hole'?28:Math.hypot(6,S*.708)+.04))base[i]|=b
 }
}
let near=[],dirs=[1,-1,N,-N,N+1,N-1,1-N,-1-N],Q=new Int32Array(M),prev=new Int32Array(M),tag=new Int32Array(M),it=0
for(let x=-10;x<=10;x++)for(let y=-10;y<=10;y++)if(Math.hypot(x*S,y*S)<Math.hypot(8,S*.708)+.01)near.push(x+y*N)
function bfs(src,targets,b){
 let l=0,h=0;it++
 for(let i of src){Q[h++]=i;prev[i]=-1;tag[i]=it}
 for(let i of targets)tag[i]=-it
 while(l<h){
 let i=Q[l++],k=i-prev[i]
 for(let a=-1;a<8;a++){
 if(a<0&&prev[i]==-1)continue
 let j=i+(a<0?k:dirs[a]);if(tag[j]==it||(obs[j]&~b))continue
 if(tag[j]==-it){let p=[j];while(i!=-1){p.push(i);i=prev[i]}return p}
 tag[j]=it;prev[j]=i;Q[h++]=j
 }
 }
}
let best=99,stats={}
function shuffle(a){for(let i=a.length-1;i>0;i--){let j=Math.floor(rand()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a}

let globalBest
for(let trial=0;trial<+process.argv[3];trial++){
 let prevResult,local=999
 for(let t=0;t<16;t++){
 obs=base.slice();let routes=[],open={},count=0
 let order=shuffle(Object.keys(nets))
 if(!t&&trial%2==0)order.sort((a,b)=>nets[b].length-nets[a].length)
 let retained=new Set()
 if(t){
 let old=prevResult
 for(let n of order)if(rand()<(old.open[n]?.21:.76))retained.add(n)
 for(let [n,p] of old.routes)if(retained.has(n)){
 routes.push([n,p])
 for(let i of p)for(let j of near)obs[i+j]|=bits[n]
 }
 for(let n of retained)if(old.open[n]){open[n]=old.open[n];count+=open[n]}
 order=order.filter(n=>!retained.has(n))
 if(t%3)order.sort((a,b)=>(old.open[b]||0)-(old.open[a]||0))
 }
 shuffle(dirs)
 for(let n of order){
 let rem=shuffle(nets[n].slice()),b=bits[n]
 while(rem.length){
 let tree=[rem.shift()]
 while(rem.length){
 let p=bfs(tree,rem,b);if(!p)break
 rem.splice(rem.indexOf(p[0]),1);tree.push(...p)
 for(let i of p)for(let j of near)obs[i+j]|=b
 routes.push([n,p])
 }
 if(rem.length){open[n]=(open[n]||0)+1;count++}
 }
 }
 stats[count]=(stats[count]||0)+1
 if(count<=local){prevResult={open,routes};local=count}
 if(count<best){best=count;globalBest={S,t,trial,open,routes:routes.map(([n,p])=>[n,p.filter((v,i)=>!i||i==p.length-1||v-p[i-1]!=p[i+1]-v).map(xy)])};console.log(mode,S,trial,t,best)}
 }
}
fs.writeFileSync('results_'+mode+S+'.json',JSON.stringify({...globalBest,stats}))
console.log(stats)
