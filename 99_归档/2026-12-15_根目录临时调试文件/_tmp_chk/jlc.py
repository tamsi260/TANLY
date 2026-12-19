import zipfile,sys
sys.stdout.reconfigure(encoding="utf-8")
p=r"E:\比赛\挑战杯\03_硬件资料\03_光源与PCB设计\02_EDA工程与导出\Altium_LED驱动板-3_2026-12-05.zip"
z=zipfile.ZipFile(p)
for i in z.infolist(): print(i.filename, i.file_size)
print("--- BOM/CPL xlsx ---")
import openpyxl
for f in ["光源板_Board1_BOM_JLC.xlsx","光源板_Board1_CPL_JLC.xlsx"]:
    fp=r"E:\比赛\挑战杯\03_硬件资料\03_光源与PCB设计\02_EDA工程与导出\\"+f
    wb=openpyxl.load_workbook(fp,data_only=True)
    for ws in wb:
        print("##",f,ws.title,ws.max_row,ws.max_column)
        for row in ws.iter_rows(values_only=True):
            print("  ",row)
