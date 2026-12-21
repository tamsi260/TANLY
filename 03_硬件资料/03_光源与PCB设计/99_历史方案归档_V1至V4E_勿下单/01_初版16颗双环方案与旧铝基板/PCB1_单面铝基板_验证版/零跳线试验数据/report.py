import json,math,pathlib
def data(f):return json.load(open(f+'.json'))
pads=data('led');tp=data('tp')
sel={}
for p in tp[::-1]:
 if p[0]!='TH_PAD':sel.setdefault(p[0],p)
assert len(sel)==17
s="""<!doctype html><meta charset=utf-8><title>PCB1 · 单面布线可行性试验</title><style>
body{background:#f3f6f7;color:#183540;font:16px/1.65 system-ui;max-width:1100px;margin:auto;padding:24px}b{color:#aa391c}section{display:flex;gap:22px;flex-wrap:wrap;align-items:center;background:white;padding:16px;margin:20px 0;border-radius:18px}svg{width:min(100%,575px);border-radius:12px;background:#0c303c}article{flex:1;min-width:260px}button{padding:7px;margin:3px;border-radius:6px;background:#fff0e6;border:0;color:#8f300e;cursor:pointer}button:hover{background:#fcd391}.off{opacity:.12}a{color:#126973}</style>
<h1>PCB1 单面零跳线布线试验</h1>
<b>未得到全连通方案。以下为搜索记录，不可制板。</b>
<p>固定原板框、4 个安装孔、16 颗 LED 和接口的 58 个焊盘，保留原来的 18 个网络。禁止跨层、过孔、跳线及额外元件。按 4 mil 线宽和 4 mil 线距尝试，约为 0.102 mm，接近<a href="https://www.jlc.com/portal/q7i27793.html">嘉立创公布的单面铝基板极限</a>。尚未验证载流、温升和机械装配。</p>
<p>图为各组搜索中的较优样本。橙色表示未完成的网络，绿色表示搜索已连通的网络。点击网络可单独查看焊盘和走线。数字是路由器还需合并的分支数，不代表最少跳线数。未画出跳线。</p>"""
for mode,title,added,total in [('compact','精简为 17 个测试点',list(sel.values()),352),('tp','保留验证版 56 个测点及跳线焊盘',tp,256),('free','对照组 · 暂不增加测试点',[],352)]:
 r=data('results_'+mode+'3');op=r['open']
 assert len(r['routes'])+sum(op.values())==40+len(added)
 s+='<section><svg viewBox="-900 -900 1800 1800"><circle r="885.83" fill="#103c47" stroke="#76a6a6" stroke-width="4"/><g transform="scale(1 -1)">'
 def color(n):return '#ff995e' if n in op else '#6bd1ae'
 for n,L in r['routes']:
  pts=' '.join('%g,%g'%tuple(p) for p in L)
  s+=f'<polyline data-n="{n}" points="{pts}" fill="none" stroke="{color(n)}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/>'
 for n,x,y,w,h,u,v,ref,num in pads+added:
  if n=='hole':s+=f'<circle cx="{x}" cy="{y}" r="53.15" fill="#f3f6f7"/>'
  elif ref=='TP':s+=f'<circle data-n="{n}" cx="{x}" cy="{y}" r="17" fill="{color(n)}" stroke="white" stroke-width="2"/>'
  else:s+=f'<rect data-n="{n}" transform="translate({x} {y}) rotate({math.degrees(math.atan2(v,u))})" x="{-w}" y="{-h}" width="{2*w}" height="{2*h}" fill="{color(n)}"/>'
 s+=f'</g></svg><article><h2>{title}</h2><p>{total} 次布线或局部重布，最好仍缺 <b>{sum(op.values())} 处连接</b>，涉及 {len(op)} 个网络。</p>'
 for n in sorted(op):s+=f"""<button onclick="pick(this,'{n}')">{n} × {op[n]}</button>"""
 s+="""<button onclick="pick(this,'')">全部显示</button></article></section>"""
s+="""<h3>试验边界</h3><p>使用 2 或 3 mil 网格和八方向搜索。前 96 次为不同顺序的初步搜索，最少剩 14 处。随后进行了 960 次布线或局部拆线重布，包含复用旧路径的迭代，非独立样本。56 点组只用 3 mil 网格。不同组布局和搜索预算不同，不宜据此判断增加测试点必然导致多少处断路。前版人工引线加外围布线的 20 根跳线方案仍单独保留。</p><p>这里按路由器记录统计，未对试验样本执行 EDA DRC，也没有穷举连续平面内的线路。若必须零跳线，应优先向板厂确认单侧双层线路金属基板的层间互连工艺，再按其约束设计。</p>
<script>function pick(b,n){b.closest('section').querySelectorAll('[data-n]').forEach(p=>p.classList.toggle('off',!!n&&p.dataset.n!=n))}</script>"""
pathlib.Path('../单面零跳线试验.html').write_text(s,encoding='utf-8')
print(len(s),s.count('<svg'))
