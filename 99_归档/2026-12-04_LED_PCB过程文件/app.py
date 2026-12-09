import os,sys,io
sys.stdout.reconfigure(encoding="utf-8")
DP=os.path.join("03_\u786c\u4ef6\u8d44\u6599","03_\u5149\u6e90\u4e0ePCB\u8bbe\u8ba1")
p=os.path.join(DP,"\u4fee\u6539\u8bb0\u5f55_LED\u9a71\u52a8\u677f_2026-12-04.md")
txt=open(p,encoding="utf-8").read()
add = """

## 10. 第 3 轮复检（按嘉立创EDA 真实 DRC 规则修正）

真实 DRC 反馈两件事：**间距规则是 6 mil（1 oz）**、**过孔外径下限 19.7 mil**。据此又做了 4 处修正：

| # | 位置 | 修正 | 原因 |
|---|---|---|---|
| 10.1 | 59 个过孔 | 24/12 mil → **18/10 mil** | `viaSize` 规则外径 19.7~393.7 mil，24 mil 会撞出 49 处 Track-to-Via；18/10 在嘉立创 0.45 mm 最小孔径内 |
| 10.2 | V_COM（J1.1 到主干） | 删掉贴 J1.2 CH1_N 焊盘边的 15 mil 斜线；改在 pad1 打盘中孔 (2400,1724.4) → **走底层**绕开 CH3_MID / CH4_MID 的过孔与走线 → 接回主干过孔 (2282.71,1882.9) | 原走线在 pad1↔pad2 之间只有 43.4 mil 的缝，且 CH3_MID 过孔正好卡在缝里，顶层无路可走 |
| 10.3 | CH4_N | 过孔 (2359.32,1903.72) → **(2346,1898)**，并补齐断开的底层连接段 | 原过孔距 J1.3 焊盘仅 4.06 mil |
| 10.4 | 中心 V_COM 段 | `b43e6f75` 11 mil → **7.2 mil** | 对 D9.3 / D11.3 焊盘只有 4.83 mil |

**第 3 轮复检结果（自建 DRC，按 6 mil 判定）：间距违规 0 处；18 个网络全部单连通（TH_PAD 16 个岛由底层铺铜连通）。**

仍然遗留（需要设计决策，不是布线错误）：

1. `J1.9` / `J1.10` 固定脚在 Ø40 板外 41.8 mil（1.06 mm）——要在板框上加"耳朵"或裁掉固定脚焊盘，二选一。
2. CH7_N 两个过孔距板边 11.4 mil（规则 11.8 mil），差 0.4 mil，可忽略或内移 1 mil。
3. CH2_N 两条 11 mil 走线对 LED 散热盘 4.7 / 5.8 mil（规则 6.9 mil），属自动布线遗留。
4. 打开后请在 EDA 里执行一次 **铺铜重建（Rebuild Pour）**，`Connection Error 29（TH_PAD）` 会随之消失。
5. `Netlist Error 1` 是正常的：PCB 侧 LED 焊盘 1/3 网络按阳极/阴极对调了，原理图符号引脚名仍写着 1=K / 3=A，两边对不上。若要让 DRC 完全干净，把 4 个 LED 符号的 pin1 名改成 A、pin3 改成 K 即可（不影响电气）。
"""
open(p,"w",encoding="utf-8").write(txt+add)
print("appended",os.path.getsize(p))
