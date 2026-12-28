"""English Sponsored Products search term reports. Preserve money as Decimal."""
import csv
from functools import lru_cache
import hashlib
import io
import json
import re
from datetime import date, datetime
from decimal import Decimal
from zipfile import ZipFile

from openpyxl import load_workbook

from .database import settings

MAX_ROWS = int(settings["MAX_REPORT_ROWS"])


class InvalidReport(ValueError):
    pass


def fingerprint(values):
    return hashlib.sha256(json.dumps(values, default=str, sort_keys=True).encode()).hexdigest()


def records(data, extension):
    if extension == "csv":
        yield from csv.reader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
        return
    if extension != "xlsx":
        raise InvalidReport("Choose a CSV or XLSX file.")
    with ZipFile(io.BytesIO(data)) as archive:
        if len(archive.filelist)>500 or sum(f.file_size for f in archive.filelist)>50_000_000:
            raise InvalidReport("Workbook is too large. Export a smaller report.")
    book = load_workbook(io.BytesIO(data), read_only=True, keep_links=False)
    try:
        if len(book.worksheets)!=1:
            raise InvalidReport("Upload a workbook containing one sheet.")
        sheet = book.worksheets[0]
        sheet.reset_dimensions()
        for row in sheet.iter_rows():
            if any(c.data_type in ("f","e") for c in row):
                raise InvalidReport("Replace formulas and Excel errors with values.")
            yield [c.value for c in row]
    finally:
        book.close()


@lru_cache(maxsize=512)
def day(value):
    if isinstance(value, datetime):
        return value.date()
    for fmt in ("%Y-%m-%d","%m/%d/%Y","%b %d, %Y","%d-%b-%y","%d-%b-%Y","%b %d %Y"):
        try:
            return datetime.strptime(str(value).strip(), fmt).date()
        except ValueError:
            continue
    raise InvalidReport("Use YYYY-MM-DD or MM/DD/YYYY dates.")


def number(value, field, currency):
    raw = str(value).strip()
    money = field in ("sales","spend")
    if money and currency=="USD":
        raw = raw.removeprefix("$").strip()
    if not re.fullmatch(r"(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?",raw):
        raise InvalidReport(f"Invalid {field}. Use nonnegative numbers.")
    n = Decimal(raw.replace(",",""))
    if n>=10**12 or n.as_tuple().exponent < -6 or (not money and n!=int(n)):
        raise InvalidReport(f"Invalid precision or range for {field}.")
    return n.quantize(Decimal("0.000001")) if money else int(n)


def columns(header):
    names = [" ".join(str(v or "").lower().split()) for v in header]
    def find(*aliases, required=True):
        indices = [i for i,h in enumerate(names) if h in aliases]
        if len(indices)>1:
            raise InvalidReport("Ambiguous column: "+aliases[0])
        if indices:
            return indices[0]
        if required:
            raise InvalidReport("Missing column: "+aliases[0])
    cols = dict(campaign=find("campaign name","campaign"), ad_group=find("ad group name","ad group"),
                term=find("customer search term","search term"), targeting=find("targeting",required=False),
                match_type=find("match type",required=False), currency=find("currency",required=False),
                start_date=find("start date","date"), end_date=find("end date",required="date" not in names),
                impressions=find("impressions"), clicks=find("clicks"), spend=find("spend","cost"))
    for window in (7,14,30,1,0):
        prefix = f"{window} day " if window else ""
        sales = find(prefix+"total sales",prefix+"sales",required=False)
        orders = find(prefix+"total orders (#)",prefix+"total orders",prefix+"orders",required=False)
        if sales is not None and orders is not None:
            return dict(cols,sales=sales,orders=orders), window
    raise InvalidReport("Provide matching sales and orders columns, e.g. 7 Day Total Sales and 7 Day Total Orders (#).")


def parse(data, extension):
    stream = records(data,extension)
    header = next(stream,[])
    if not header or len(header)>150:
        raise InvalidReport("Expected a header with 1–150 columns.")
    cols, window = columns(header)
    rows = []
    for line, values in enumerate(stream,2):
        if line>MAX_ROWS+1:
            raise InvalidReport(f"Limit is {MAX_ROWS:,} rows.")
        if not any(v is not None and str(v).strip() for v in values):
            continue
        if extension == 'xlsx' and len(values)<len(header):
            values += [None]*(len(header)-len(values))
        if len(values)!=len(header):
            raise InvalidReport(f"Row {line}: column count differs from header.")
        raw = {k:values[i] if i is not None else None for k,i in cols.items()}
        try:
            row = {k:str(raw[k] if raw[k] is not None else "").strip() for k in
                   ("campaign","ad_group","term","targeting","match_type")}
            for k,v in row.items():
                if (not v and k in ("campaign","ad_group","term")) or len(v)>1000 or "\x00" in v:
                    raise InvalidReport(f"Missing or invalid {k}.")
            currency = str(raw["currency"] or settings["DEFAULT_CURRENCY"]).strip().upper()
            if not re.fullmatch("[A-Z]{3}",currency):
                raise InvalidReport("Use a three-letter currency code.")
            row["currency"] = currency
            row["identity_key"] = fingerprint([v.casefold() for v in row.values()])
            row["attribution"] = window
            row["start_date"] = day(raw["start_date"])
            row["end_date"] = day(raw["end_date"]) if cols["end_date"] is not None else row["start_date"]
            if row["end_date"]<row["start_date"]:
                raise InvalidReport("End date precedes start date.")
            for field in ("impressions","clicks","orders","sales","spend"):
                row[field] = number(raw[field],field,currency)
        except InvalidReport as exc:
            raise InvalidReport(f"Row {line}: {exc}") from exc
        rows.append(row)
    if not rows:
        raise InvalidReport("No report rows found.")
    return rows

