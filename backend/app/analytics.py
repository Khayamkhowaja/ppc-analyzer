from . import exports
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text

from .auth import database
from .reports import seller

router = APIRouter()
fields = ("spend", "sales", "clicks", "orders", "impressions")


def metrics(row):
    def ratio(a, b, scale=1):
        if not row[b]:
            return None
        value = Decimal(row[a]) * scale / row[b]
        return float(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))

    return dict(spend=float(row["spend"]), sales=float(row["sales"]),
                clicks=int(row["clicks"]), orders=int(row["orders"]),
                impressions=int(row["impressions"]), acos=ratio("spend","sales",100),
                roas=ratio("sales","spend"), ctr=ratio("clicks","impressions",100),
                cpc=ratio("spend","clicks"))


@router.get("/api/analytics")
def analytics(start: date | None = None, end: date | None = None,
              segment: str | None = None, export: exports.Format | None = None, owner=Depends(seller), db=Depends(database)):
    if start and end and start > end:
        raise HTTPException(400, "Choose an end date on or after the start date.")
    options = db.execute(text("""
        SELECT currency, attribution, min(start_date) AS first, max(end_date) AS last
        FROM search_terms WHERE owner_id=:owner GROUP BY currency, attribution
        ORDER BY last DESC, currency, attribution
    """), {"owner":owner}).mappings().all()
    if not options:
        if export:
            raise HTTPException(404,"No reports available.")
        return {"options":[]}
    groups = {f"{r['currency']}-{r['attribution']}":dict(r) for r in options}
    selected = segment or next(iter(groups))
    if selected not in groups:
        raise HTTPException(400, "Unknown reporting group.")
    group = groups[selected]
    params = dict(owner=owner, currency=group["currency"], window=group["attribution"],
                  start=start or group["first"], end=end or group["last"])
    where = """ FROM search_terms WHERE owner_id=:owner AND currency=:currency
                AND attribution=:window AND start_date>=:start AND end_date<=:end """
    sums = ", ".join(f"sum({key}) AS {key}" for key in fields)
    periods = db.execute(text("SELECT start_date,end_date,"+sums+where+
                              "GROUP BY start_date,end_date ORDER BY start_date,end_date"),params).mappings().all()
    totals = {k:sum(p[k] for p in periods) for k in fields}
    terms = db.execute(text("SELECT term,"+sums+where+
                            "GROUP BY term ORDER BY spend DESC,term LIMIT 5"),params).mappings()
    result = dict(options=[dict(key=k,**v) for k,v in groups.items()], selected=selected,
                totals=metrics(totals), periods=[dict(start=p["start_date"],end=p["end_date"],
                **metrics(p)) for p in periods], terms=[dict(term=t["term"],**metrics(t)) for t in terms])
    return exports.dashboard_export(result,export) if export else result
