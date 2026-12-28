import csv
from pathlib import Path
from openpyxl import Workbook

folder = Path(__file__).resolve().parents[1]/"sample-data"
folder.mkdir(exist_ok=True)
rows = [["Start Date","End Date","Campaign Name","Ad Group Name","Targeting","Match Type",
         "Customer Search Term","Currency","Impressions","Clicks","Spend",
         "7 Day Total Sales","7 Day Total Orders (#)"]]
for term, impressions, clicks, spend, sales, orders in [
    ("blue insulated mug",1240,58,35.42,199.95,5),
    ("coffee tumbler",810,23,19.80,0,0),
    ("travel cup",650,17,9.22,39.99,1),
    ("ceramic mug",540,28,22.10,0,0),
    ("steel mug",126,0,0,0,0)]:
    rows.append(["2026-01-01","2026-01-07","Demo · Drinkware","Mugs","mug","BROAD",
                 term,"USD",impressions,clicks,spend,sales,orders])
with (folder/"Demo.csv").open("w",newline="",encoding="utf-8-sig") as f:
    csv.writer(f).writerows(rows)
book = Workbook()
for row in rows:
    book.active.append(row)
book.save(folder/"Demo.xlsx")

