import csv
import re
from io import BytesIO, StringIO
from typing import Literal

from fastapi import HTTPException, Response
from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

Format = Literal["csv", "xlsx"]
METRICS = ["Spend","Sales","Clicks","Orders","Impressions","ACOS (%)","ROAS","CTR (%)","CPC"]


def values(row):
    return [row[k] for k in ("spend","sales","clicks","orders","impressions","acos","roas","ctr","cpc")]


def clean(value):
    if not isinstance(value,str):
        return value
    value = re.sub(r"[\x00-\x1f\ufeff]", " ", value)
    if value.lstrip().startswith(("=", "+", "-", "@", "＝", "＋", "－", "＠")):
        return "'" + value
    return value


def download(kind, fmt, columns, rows, segment):
    currency, window = segment.split("-")
    header = ["Currency","Attribution days",*columns]
    def records():
        for row in rows:
            yield [currency,int(window) or "Unspecified",*map(clean,row)]

    if fmt=="csv":
        buffer=StringIO(newline="")
        writer=csv.writer(buffer,quoting=csv.QUOTE_NONNUMERIC)
        writer.writerow(header)
        writer.writerows(records())
        content=buffer.getvalue().encode("utf-8-sig")
        mime="text/csv"
    else:
        book=Workbook(write_only=True)
        sheet=book.create_sheet(kind.title())
        sheet.freeze_panes="C2"
        cells=[]
        for i,label in enumerate(header,1):
            sheet.column_dimensions[get_column_letter(i)].width=max(17,len(label)+5,32 if i in (3,4,5) else 0)
            cell=WriteOnlyCell(sheet,value=label)
            cell.fill=PatternFill("solid",fgColor="075C52")
            cell.font=Font(bold=True,color="FFFFFF")
            cells.append(cell)
        sheet.append(cells)
        count=1
        for record in records():
            sheet.append(record)
            count+=1
        sheet.auto_filter.ref=f"A1:{get_column_letter(len(header))}{count}"
        buffer=BytesIO()
        book.save(buffer)
        content=buffer.getvalue()
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    return Response(content,media_type=mime,headers={
        "Content-Disposition":f'attachment; filename="PPC-{kind}-{segment}.{fmt}"',
        "X-Content-Type-Options":"nosniff"})


def dashboard_export(result,fmt):
    def rows():
        yield ["Total","","","",*values(result["totals"])]
        for p in result["periods"]:
            yield ["Period","",p["start"],p["end"],*values(p)]
        for t in result["terms"]:
            yield ["Top spend",t["term"],"","",*values(t)]
    return download("analytics",fmt,["Section","Search term","Start","End",*METRICS],rows(),result["selected"])


def suggestion_rows(rows,clicks,spend,group):
    for row in rows:
        action = ("Review product exclusion" if re.fullmatch(r"b[a-z0-9]{9}",row["keyword"],re.I)
                  else "Consider negative exact")
        yield [row["keyword"],row["campaign"],row["ad_group"],action,row["clicks"],row["spend"],
               "No orders or sales",clicks,spend,group["first"],group["last"]]

