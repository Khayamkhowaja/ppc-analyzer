from . import exports
from decimal import Decimal
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy import text
from .reports import seller, database
from .preferences import preferences

router = APIRouter()


@router.get("/api/recommendations")
def recommendations(segment: str = "", clicks: int | None = Query(None, ge=1),
                    spend: Decimal | None = Query(None, ge=0),
                    page: int = Query(1,ge=1), export: exports.Format | None = None, owner=Depends(seller), db=Depends(database)):
    defaults=preferences(db)
    if clicks is None:
        clicks=defaults["clicks"]
    if spend is None:
        spend=Decimal(str(defaults["spend"]))
    groups = db.execute(text("""
        SELECT currency, attribution, min(start_date) AS first, max(end_date) AS last
        FROM search_terms WHERE owner_id=:owner GROUP BY currency, attribution
        ORDER BY last DESC, currency, attribution
    """),dict(owner=owner)).mappings()
    options = {f"{g['currency']}-{g['attribution']}":dict(g) for g in groups}
    if not options:
        if export:
            raise HTTPException(404,"No reports available.")
        return {"options":{}}
    segment = segment or next(iter(options))
    if segment not in options:
        raise HTTPException(400,"Invalid reporting group")
    group = options[segment]
    params = dict(owner=owner,cur=group["currency"],window=group["attribution"],
                  clicks=clicks,spend=spend,offset=(page-1)*25)
    # A negative exact term affects the entire ad group, including other targets.
    base = """
        WITH candidates AS (
          SELECT campaign,ad_group,lower(trim(term)) AS keyword,
                 sum(clicks) AS clicks,sum(spend) AS spend
          FROM search_terms WHERE owner_id=:owner AND currency=:cur AND attribution=:window
          GROUP BY campaign,ad_group,lower(trim(term))
          HAVING sum(orders)=0 AND sum(sales)=0 AND sum(spend)>0
        ), flagged AS (
          SELECT * FROM candidates WHERE clicks>=:clicks AND spend>=:spend
        )
    """
    summary = db.execute(text(base+"""
        SELECT (SELECT coalesce(sum(spend),0) FROM candidates) AS wasted,
               coalesce(sum(spend),0) AS potential,count(*) AS total FROM flagged
    """),params).mappings().one()
    params.update(limit=None if export else 25,offset=0 if export else params["offset"])
    rows = db.execute(text(base+"""
        SELECT * FROM flagged ORDER BY spend DESC,campaign,ad_group,keyword
        LIMIT :limit OFFSET :offset
    """),params).mappings()
    if export:
        return exports.download("recommendations",export,
            ["Search term","Campaign","Ad group","Review action","Clicks","Spend","Reason",
             "Minimum clicks","Minimum spend","Start","End"],
            exports.suggestion_rows(rows,clicks,spend,group),segment)
    return dict(options=options,segment=segment,clicks=clicks,spend=float(spend),
                wasted=float(summary["wasted"]),potential=float(summary["potential"]),
                total=summary["total"],items=[dict(keyword=r["keyword"],campaign=r["campaign"],
                ad_group=r["ad_group"],clicks=int(r["clicks"]),spend=float(r["spend"])) for r in rows])

