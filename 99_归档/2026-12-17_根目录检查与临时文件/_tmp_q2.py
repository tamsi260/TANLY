import json,sys
sys.stdout.reconfigure(encoding="utf-8")
G=json.load(open(r"E:\比赛\挑战杯\99_归档\2026-12-15_根目录临时调试文件\_tmp_chk\cb3_geom.json",encoding="utf-8"))
for p in G["pads"]:
    if p["des"] in ("J_MCU_L","J_MCU_R"):
        print(p["des"],p["num"],p["net"],round(p["y"],0),round(p["x"],0))
