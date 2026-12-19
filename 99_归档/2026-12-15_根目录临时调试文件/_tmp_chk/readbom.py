import sys
sys.path.insert(0,r"E:\比赛\挑战杯\_tmp_chk\xldeps")
import xlrd
sys.stdout.reconfigure(encoding="utf-8")
b=xlrd.open_workbook(r"E:\Downloads\BOM_13892515A_Y9.xls")
print("sheets:",b.sheet_names())
for sn in b.sheet_names():
    s=b.sheet_by_name(sn)
    print("=== sheet",sn,"rows",s.nrows,"cols",s.ncols)
    for i in range(s.nrows):
        print(i,"|".join(str(s.cell_value(i,j)) for j in range(s.ncols)))
