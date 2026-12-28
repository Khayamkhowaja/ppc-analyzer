"""Exercise the configured maximum import size using isolated PostgreSQL tables."""
import sys
from time import perf_counter
from pathlib import Path

sys.path.insert(0,"tests")
from conftest import clients, settings


def run():
    fixture=clients.__wrapped__()
    _,seller,password=next(fixture)
    try:
        assert seller.post("/api/login",json=dict(email="seller@example.com",password=password)).is_success
        header,row,*_= (Path("../sample-data/Demo.csv").read_bytes().splitlines())
        count=int(settings["MAX_REPORT_ROWS"])
        data=b"\n".join([header]+[row.replace(b"blue insulated mug",f"sample {i}".encode()) for i in range(count)])
        start=perf_counter()
        r=seller.post("/api/uploads",files={"file":("sample.csv",data)})
        assert r.json().get("rows")==count,r.text[:150]
        print(count,"rows imported in",round(perf_counter()-start,2),"seconds")
        for view in ("analytics","terms","recommendations","terms?export=csv"):
            start=perf_counter()
            r=seller.get("/api/"+view)
            assert r.is_success
            if view=="terms":
                assert r.json()["total"]==count
            if "csv" in view:
                assert len(r.content.splitlines())==count+1
            print(view,round(perf_counter()-start,3),"seconds")
    finally:
        fixture.close()


if __name__=="__main__":
    run()

