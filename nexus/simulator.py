"""Replay original simulation or actual FD001 test trajectories over authenticated REST."""
import argparse
import os
import time
import uuid
from datetime import datetime,timezone
import httpx
from .data import synthetic, load_cmapss, SIGNALS
from .config import ROOT

def replay(args):
    src=synthetic(args.units,args.seed) if args.dataset=="demo" else load_cmapss(ROOT/"data/cmapss/test_FD001.txt")
    src=src[src.unit.isin(src.unit.unique()[:args.units])]
    run=args.run_id or uuid.uuid4().hex[:8]
    mqtt_client=None
    if args.mqtt:
        import paho.mqtt.client as mqtt
        mqtt_client=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        mqtt_client.connect(os.getenv("NEXUS_MQTT","localhost"),1883)
        mqtt_client.loop_start()
    with httpx.Client(base_url=args.url,timeout=60) as client:
        if not mqtt_client:
            r=client.post("/api/v1/auth/login",json={"username":"admin","password":os.environ["NEXUS_ADMIN_PASSWORD"]});r.raise_for_status()
            client.headers["Authorization"]="Bearer "+r.json()["access_token"]
        ids=src.unit.unique()
        # Send each cycle for multiple machines, optionally replaying only initial N events.
        for cycle in sorted(src.cycle.unique()):
            if args.cycles and cycle>args.cycles:break
            for _,row in src[src.cycle==cycle].iterrows():
                eid=f"{args.dataset}-{run}-{int(row.unit):03d}"
                payload={"event_id":f"{eid}:{int(row.cycle)}","equipment_id":eid,"cycle":int(row.cycle),
                         "source":args.dataset,"observed_at":datetime.now(timezone.utc).isoformat(),
                         "signals":{s:float(row[s]) for s in SIGNALS}}
                if mqtt_client:
                    import json
                    result=mqtt_client.publish("nexus/telemetry",json.dumps(payload),qos=1)
                    result.wait_for_publish(timeout=10)
                    if not result.is_published():raise RuntimeError("MQTT publication not confirmed")
                    print(eid,cycle,"published",flush=True)
                    continue
                for attempt in range(3):
                    try:
                        response=client.post("/api/v1/telemetry",json=payload)
                        response.raise_for_status();break
                    except (httpx.TransportError,httpx.HTTPStatusError) as e:
                        if isinstance(e,httpx.HTTPStatusError) and e.response.status_code<500:raise
                        if attempt==2:raise
                        time.sleep(2**attempt)
                pred=response.json().get("prediction",{})
                print(eid,cycle,pred.get("risk","duplicate"),pred.get("rul_cycles"),flush=True)
            time.sleep(args.delay)
    if mqtt_client:
        mqtt_client.disconnect();mqtt_client.loop_stop()
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--dataset",choices=["demo","cmapss"],default="demo")
    p.add_argument("--units",type=int,default=5)
    p.add_argument("--cycles",type=int,default=0)
    p.add_argument("--seed",type=int,default=909)
    p.add_argument("--delay",type=float,default=.5)
    p.add_argument("--url",default="http://localhost:8000")
    p.add_argument("--run-id")
    p.add_argument("--mqtt",action="store_true")
    replay(p.parse_args())
