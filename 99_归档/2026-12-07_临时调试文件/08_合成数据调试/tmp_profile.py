# -*- coding: utf-8 -*-
"""临时：单视场性能剖析。"""
import sys, zipfile, cProfile, pstats, io
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import gen_7ch_from_cccid as G

cfg = G.Cfg()
chans = G.load_channels(cfg)
cfg.z_lo = min(c.z_center for c in chans)
cfg.z_hi = max(c.z_center for c in chans)
scache = {}

zp = G.DATASET_DIR / "CCCID_V2_HSIL.zip"
fields = G.collect_fields(zp)[:2]

pr = cProfile.Profile()
pr.enable()
with zipfile.ZipFile(zp) as zf:
    for (cls, case, x, y), names in fields:
        G.process_field(zf, names, cfg, chans, scache, "hybrid")
pr.disable()
s = io.StringIO()
pstats.Stats(pr, stream=s).sort_stats("cumulative").print_stats(18)
print(s.getvalue())
