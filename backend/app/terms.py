from . import exports
from datetime import date
from decimal import Decimal
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text

from .analytics import fields, metrics
from .auth import database
from .reports import seller

router = APIRouter()
dimensions = ("term", "campaign", "ad_group", "match_type", "targeting")
sorts = {k:k for k in dimensions + fields}
sorts.update(acos="spend/nullif(sales,0)", roas="sales/nullif(spend,0)",
             ctr="clicks/nullif(impressions,0)", cpc="spend/nullif(clicks,0)")


@router.get("/api/terms")
def terms(q: str = "", campaign: str = "", match: str = "", segment: str = "",
          start: date | None = None, end: date | None = None,
          minimum: Decimal = Query(0, ge=0), orders: Literal["all","zero","positive"]="all",
          sort: str = "spend", direction: Literal["asc","desc"]="desc",
          page: int = Query(1,ge=1,le=1000000), size: int = Query(25,ge=1,le=100),
          export: exports.Format | None = None, owner=Depends(seller), db=Depends(database)):
    if sort not in sorts or (start and end and start>end):
        raise HTTPException(400,"Check the sort column and date range.")
    groups = db.execute(text("""
        SELECT currency, attribution, array_agg(DISTINCT campaign ORDER BY campaign) campaigns,
               array_agg(DISTINCT match_type ORDER BY match_type) matches
        FROM search_terms WHERE owner_id=:owner GROUP BY currency, attribution
        ORDER BY max(end_date) DESC, currency, attribution
    """),dict(owner=owner)).mappings()
    options = {f"{g['currency']}-{g['attribution']}":dict(g) for g in groups}
    if not options:
        if export:
            raise HTTPException(404,"No reports available.")
        return dict(options={},items=[],total=0)
    segment = segment or next(iter(options))
    if segment not in options:
        raise HTTPException(400,"Unknown report group.")
    group = options[segment]
    params = dict(owner=owner,currency=group["currency"],window=group["attribution"],
                  q=q.strip(),minimum=minimum,limit=size,offset=(page-1)*size)
    filters = ["owner_id=:owner","currency=:currency","attribution=:window",
               "strpos(lower(term),lower(:q))>0"]
    for name,value,condition in [("campaign",campaign,"campaign=:campaign"),
                                 ("match",match,"match_type=:match"),
                                 ("start",start,"start_date>=:start"),("end",end,"end_date<=:end")]:
        if value:
            params[name]=value
            filters.append(condition)
    dims = ",".join(dimensions)
    sums = ",".join(f"sum({k}) AS {k}" for k in fields)
    condition = {"zero":"AND sum(orders)=0","positive":"AND sum(orders)>0","all":""}[orders]
    query = f"""SELECT {dims},{sums} FROM search_terms WHERE {' AND '.join(filters)}
                GROUP BY {dims} HAVING sum(spend)>=:minimum {condition}"""
    total = db.scalar(text(f"SELECT count(*) FROM ({query}) grouped"),params)
    if export:
        params.update(limit=None,offset=0)
    rows = db.execute(text(f"""SELECT * FROM ({query}) grouped
        ORDER BY {sorts[sort]} {direction} NULLS LAST,{dims} LIMIT :limit OFFSET :offset"""),
        params).mappings()
    if export:
        records = ([*[r[k] for k in dimensions],*exports.values(metrics(r))] for r in rows)
        return exports.download("terms",export,["Search term","Campaign","Ad group","Match type",
                                "Targeting",*exports.METRICS],records,segment)
    return dict(options=options,segment=segment,total=total,
                items=[dict(**{k:r[k] for k in dimensions},**metrics(r)) for r in rows])

