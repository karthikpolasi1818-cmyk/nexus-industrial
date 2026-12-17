"""CSV ingestion contract: equipment_id, cycle, observed_at, source, settings/sensors."""
import argparse
import csv
import os
import httpx
from nexus.data import SIGNALS
from nexus.config import ROOT
def main():
    p=argparse.ArgumentParser();p.add_argument("csv");p.add_argument("--url",default="http://localhost:8000");a=p.parse_args()
    with httpx.Client(base_url=a.url,timeout=60) as c,open(a.csv,encoding="utf-8-sig",newline="") as f:
        r=c.post("/api/v1/auth/login",json={"username":"admin","password":os.environ["NEXUS_ADMIN_PASSWORD"]});r.raise_for_status()
        c.headers["Authorization"]="Bearer "+r.json()["access_token"]
        accepted=rejected=0
        for line,row in enumerate(csv.DictReader(f),2):
            try:
                event={"event_id":f'{row["equipment_id"]}:{row["cycle"]}',"equipment_id":row["equipment_id"],"cycle":int(row["cycle"]),"observed_at":row["observed_at"],"source":row["source"],"signals":{s:float(row[s]) for s in SIGNALS}}
                r=c.post("/api/v1/telemetry",json=event);r.raise_for_status();accepted+=1
            except (KeyError,ValueError,httpx.HTTPError) as ex:
                rejected+=1;print("Rejected row",line,str(ex))
        print({"accepted_or_duplicate":accepted,"rejected":rejected})
if __name__=="__main__":main()
