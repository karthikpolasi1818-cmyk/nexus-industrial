"""Controlled serial HTTP workload. Does not claim production throughput."""
import argparse
import json
import os
import time
import uuid
from datetime import datetime,timezone
import httpx
import numpy as np
from nexus.data import synthetic,SIGNALS
from nexus.config import ROOT
def main():
    p=argparse.ArgumentParser();p.add_argument("--units",type=int,default=5);p.add_argument("--cycles",type=int,default=10);p.add_argument("--url",default="http://localhost:8000");a=p.parse_args()
    if not 1<=a.units<=100 or not 1<=a.cycles<=100:raise ValueError("Workload bounds exceeded")
    id=uuid.uuid4().hex[:6];data=synthetic(a.units,999);data=data[data.cycle<=a.cycles];durations=[];errors=0
    with httpx.Client(base_url=a.url,timeout=60) as c:
        login=c.post("/api/v1/auth/login",json={"username":"admin","password":os.environ["NEXUS_ADMIN_PASSWORD"]});login.raise_for_status();c.headers["Authorization"]="Bearer "+login.json()["access_token"]
        start=time.perf_counter()
        for _,row in data.iterrows():
            eid=f"bench-{id}-{int(row.unit)}";e={"event_id":eid+":"+str(int(row.cycle)),"equipment_id":eid,"source":"demo","cycle":int(row.cycle),"observed_at":datetime.now(timezone.utc).isoformat(),"signals":{s:float(row[s]) for s in SIGNALS}}
            ts=time.perf_counter()
            try:
                r=c.post("/api/v1/telemetry",json=e);r.raise_for_status();durations.append(time.perf_counter()-ts)
            except httpx.HTTPError:errors+=1
        elapsed=time.perf_counter()-start
    report={"scenario":"serial HTTP demo ingestion, persisted events","units":a.units,"cycles":a.cycles,"successes":len(durations),"errors":errors,"events_per_second":len(durations)/elapsed,
            "p50_ms":float(np.quantile(durations,.5)*1000) if durations else None,"p95_ms":float(np.quantile(durations,.95)*1000) if durations else None}
    print(json.dumps(report,indent=2));(ROOT/"data/benchmark.json").write_text(json.dumps(report,indent=2))
if __name__=="__main__":main()
