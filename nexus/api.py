from contextlib import asynccontextmanager
from datetime import datetime, timezone, timedelta
from typing import Literal
import asyncio
import csv
import hmac
import io
import json
import math
import os
import secrets
import time
import joblib
import jwt
from fastapi import FastAPI, Depends, HTTPException, WebSocket, WebSocketDisconnect, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, PlainTextResponse, HTMLResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, ConfigDict, Field, field_validator
from . import config,db
from .data import SIGNALS
from .engine import predict,recommendation,scenario

def now():return datetime.now(timezone.utc).isoformat()
bundle=None
stats={"http_requests":0,"http_errors":0,"ingested":0,"prediction_seconds_sum":0.0}
auth=HTTPBearer(auto_error=False)

@asynccontextmanager
async def lifespan(app):
    global bundle
    if len(config.SECRET)<32:raise RuntimeError("Set NEXUS_SECRET to at least 32 random characters")
    if len(os.getenv("NEXUS_ADMIN_PASSWORD",""))<12 or len(os.getenv("NEXUS_VIEWER_PASSWORD",""))<12:
        raise RuntimeError("Set strong NEXUS_ADMIN_PASSWORD and NEXUS_VIEWER_PASSWORD")
    db.init()
    bundle=joblib.load(config.ARTIFACT) if config.ARTIFACT.is_file() else None
    yield
    bundle=None

app=FastAPI(title="NEXUS INDUSTRIAL",version="1.0.0",lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=[config.ORIGIN],allow_credentials=False,allow_methods=["GET","POST"],allow_headers=["Authorization","Content-Type"])

@app.middleware("http")
async def count(request:Request,call_next):
    stats["http_requests"]+=1
    response=await call_next(request)
    if response.status_code>=400:stats["http_errors"]+=1
    return response

def decode(token):
    try:
        data=jwt.decode(token,config.SECRET,algorithms=["HS256"],options={"require":["exp","sub","role"]})
        if data["role"] not in {"admin","viewer"}:raise ValueError("Role")
        return data
    except (jwt.PyJWTError,ValueError,KeyError):
        raise HTTPException(401,"Invalid or expired token")
def user(cred:HTTPAuthorizationCredentials|None=Depends(auth)):
    if cred is None:raise HTTPException(401,"Bearer token required")
    return decode(cred.credentials)
def admin(u=Depends(user)):
    if u["role"]!="admin":raise HTTPException(403,"Admin role required")
    return u

class Login(BaseModel):
    username:Literal["admin","viewer"]
    password:str=Field(min_length=1,max_length=256)
attempts={}
@app.post("/api/v1/auth/login")
def login(body:Login,request:Request):
    key=request.client.host if request.client else "unknown"
    t=time.monotonic()
    # Per-process sliding-window limit.
    if len(attempts)>10000:
        for k in list(attempts):
            if not attempts[k] or t-attempts[k][-1]>60:attempts.pop(k,None)
        if len(attempts)>10000:raise HTTPException(429,"Try again later")
    times=[i for i in attempts.get(key,[]) if t-i<60]
    if len(times)>=8:raise HTTPException(429,"Try again later")
    attempts[key]=times+[t]
    expected=os.getenv(f"NEXUS_{body.username.upper()}_PASSWORD","")
    if not hmac.compare_digest(expected.encode(),body.password.encode()):raise HTTPException(401,"Invalid credentials")
    token=jwt.encode({"sub":body.username,"role":body.username,"exp":datetime.now(timezone.utc)+timedelta(hours=2)},config.SECRET,algorithm="HS256")
    return {"access_token":token,"token_type":"bearer","expires_in":7200}

class Event(BaseModel):
    model_config=ConfigDict(extra="forbid")
    event_id:str=Field(min_length=1,max_length=100,pattern=r"^[A-Za-z0-9_.:-]+$")
    equipment_id:str=Field(min_length=1,max_length=80,pattern=r"^[A-Za-z0-9_.:-]+$")
    source:Literal["demo","cmapss"]
    cycle:int=Field(ge=1,le=10000)
    observed_at:datetime
    signals:dict[str,float]
    @field_validator("signals")
    @classmethod
    def signal_schema(cls,value):
        if set(value)!=set(SIGNALS) or not all(math.isfinite(v) and abs(v)<1e10 for v in value.values()):
            raise ValueError("Expect 3 settings and 21 finite C-MAPSS schema sensors")
        return value
    @field_validator("observed_at")
    @classmethod
    def time_valid(cls,v):
        if v.tzinfo is None or v>datetime.now(timezone.utc)+timedelta(minutes=5):raise ValueError("Timestamp must be timezone-aware and not substantially in future")
        return v.astimezone(timezone.utc)

@app.get("/health")
def health():return {"status":"alive"}
@app.get("/ready")
def ready():
    with db.connect() as c:c.execute("SELECT 1")
    if bundle is None:raise HTTPException(503,"Train a model then restart")
    return {"status":"ready","dataset":bundle["report"]["dataset"]}

@app.get("/metrics", response_class=PlainTextResponse)
def metrics():

    names = {
        "http_requests": "nexus_http_requests_total",
        "http_errors": "nexus_http_errors_total",
        "ingested": "nexus_ingested_total",
        "prediction_seconds_sum": "nexus_prediction_seconds_total"
    }

    lines = []

    for key, name in names.items():
        lines.append(f"# TYPE {name} counter")
        lines.append(f"{name} {stats[key]}")

    # Maintain compatibility with older tools.
    for key, value in stats.items():
        lines.append(f"nexus_{key} {value}")

    return "\n".join(lines) + "\n"


def ingest(event:Event,actor:str):
    if bundle is None:raise HTTPException(503,"Model unavailable")
    if event.source!=bundle["report"]["dataset"]:raise HTTPException(409,"Source does not match model domain; train matching artifact")
    with db.connect() as c:
        c.execute("BEGIN IMMEDIATE")
        duplicate=c.execute("SELECT * FROM telemetry WHERE event_id=?",(event.event_id,)).fetchone()
        if duplicate:
            if (duplicate["equipment_id"],duplicate["cycle"],json.loads(duplicate["signals"]),duplicate["observed_at"]) != (event.equipment_id,event.cycle,event.signals,event.observed_at.isoformat()):
                raise HTTPException(409,"Event ID reused with different payload")
            return {"status":"duplicate"}
        e=c.execute("SELECT * FROM equipment WHERE id=?",(event.equipment_id,)).fetchone()
        if e and e["source"]!=event.source:raise HTTPException(409,"Equipment source conflict")
        latest=c.execute("SELECT MAX(cycle) FROM telemetry WHERE equipment_id=?",(event.equipment_id,)).fetchone()[0]
        if latest is not None and event.cycle<=latest:raise HTTPException(409,"Cycle must increase")
        c.execute("INSERT OR IGNORE INTO equipment(id,source,label) VALUES(?,?,?)",(event.equipment_id,event.source,"Turbofan "+event.equipment_id))
        c.execute("INSERT INTO telemetry VALUES(?,?,?,?,?)",(event.event_id,event.equipment_id,event.cycle,event.observed_at.isoformat(),json.dumps(event.signals)))
        rows=c.execute("SELECT cycle, signals FROM telemetry WHERE equipment_id=? ORDER BY cycle",(event.equipment_id,)).fetchall()
        history=[{"cycle":row["cycle"],**json.loads(row["signals"])} for row in rows]
        t=time.perf_counter(); result=predict(bundle,history)
        stats["prediction_seconds_sum"]+=time.perf_counter()-t
        c.execute("INSERT INTO predictions VALUES(?,?,?)",(event.event_id,result["model_version"],json.dumps(result)))
        stats["ingested"]+=1
        return {"status":"accepted","prediction":result}

@app.post("/api/v1/telemetry")
def telemetry(body:Event,u=Depends(admin)):return ingest(body,u["sub"])
@app.post("/api/v1/telemetry/batch")
def batch(body:list[Event],u=Depends(admin)):
    if not 1<=len(body)<=100:raise HTTPException(422,"Batch must have 1–100 events")
    result=[]
    for event in body:
        try:result.append({"event_id":event.event_id,**ingest(event,u["sub"])})
        except HTTPException as e:result.append({"event_id":event.event_id,"status":"rejected","code":e.status_code,"detail":e.detail})
    return result

def fleet():
    query="""SELECT e.*,t.cycle,t.observed_at,t.signals,p.result FROM equipment e
    LEFT JOIN telemetry t ON t.event_id=(SELECT event_id FROM telemetry WHERE equipment_id=e.id ORDER BY cycle DESC LIMIT 1)
    LEFT JOIN predictions p ON p.event_id=t.event_id ORDER BY e.id"""
    with db.connect() as c: rows=c.execute(query).fetchall()
    return [{**dict(r),"signals":json.loads(r["signals"]) if r["signals"] else {},
             "result":json.loads(r["result"]) if r["result"] else None} for r in rows]
def find(eid):
    for e in fleet():
        if e["id"]==eid:return e
    raise HTTPException(404,"Equipment not found")

@app.get("/api/v1/equipment")
def equipments(limit:int=100,offset:int=0,u=Depends(user)):
    if not 1<=limit<=500 or offset<0:raise HTTPException(422,"Invalid pagination")
    return fleet()[offset:offset+limit]
@app.get("/api/v1/equipment/{eid}")
def equipment(eid:str,u=Depends(user)):return find(eid)
@app.get("/api/v1/equipment/{eid}/history")
def history(eid:str,limit:int=100,u=Depends(user)):
    if not 1<=limit<=1000:raise HTTPException(422,"Invalid limit")
    find(eid)
    with db.connect() as c:rows=c.execute("""SELECT t.cycle,t.observed_at,t.signals,p.result FROM telemetry t
    JOIN predictions p ON p.event_id=t.event_id WHERE equipment_id=? ORDER BY cycle DESC LIMIT ?""",(eid,limit)).fetchall()
    return [{**dict(r),"signals":json.loads(r["signals"]),"result":json.loads(r["result"])} for r in reversed(rows)]
@app.get("/api/v1/summary")
def summary(u=Depends(user)):
    items=[i for i in fleet() if i["result"]]
    with db.connect() as c:pending=c.execute("SELECT COUNT(*) FROM maintenance WHERE state='pending'").fetchone()[0]
    return {"equipment":len(items),"healthy":sum(i["result"]["risk"]=="healthy" for i in items),
            "at_risk":sum(i["result"]["risk"]=="at-risk" for i in items),"critical":sum(i["result"]["risk"]=="critical" for i in items),
            "active_anomalies":sum(i["result"]["anomaly"] for i in items),"pending_maintenance":pending,
            "illustrative_downtime_hours":sum(recommendation(i["result"],i["criticality"])["estimated_downtime_hours"] for i in items)}
@app.get("/api/v1/alerts")
def alerts(u=Depends(user)):return [i for i in fleet() if i["result"] and (i["result"]["risk"]!="healthy" or i["result"]["anomaly"])]
@app.get("/api/v1/models")
def models(u=Depends(user)):
    if bundle is None:raise HTTPException(503,"No model")
    return bundle["report"]
@app.get("/api/v1/drift")
def drift(u=Depends(user)):
    if not bundle:raise HTTPException(503,"No model")
    rows=fleet()
    if not rows:return {"sample_count":0,"signals":{}}
    import pandas as pd
    frame=pd.DataFrame([r["signals"] for r in rows if r["result"]])
    scores=((frame.mean()-bundle["ref"])/bundle["scale"]).abs().to_dict()
    return {"sample_count":len(frame),"signals":scores,"note":"Deviation from early-life training median; degradation is confounded with drift."}
@app.get("/api/v1/maintenance")
def maintenance(u=Depends(user)):
    with db.connect() as c:rows=c.execute("SELECT * FROM maintenance ORDER BY id DESC").fetchall()
    return [{**dict(r),"recommendation":json.loads(r["recommendation"])} for r in rows]
@app.post("/api/v1/maintenance/{eid}")
def create_maintenance(eid:str,u=Depends(admin)):
    e=find(eid); rec=recommendation(e["result"],e["criticality"])
    with db.connect() as c:
        existing=c.execute("SELECT id FROM maintenance WHERE equipment_id=? AND state='pending'",(eid,)).fetchone()
        if existing:raise HTTPException(409,"Pending proposal exists")
        cur=c.execute("INSERT INTO maintenance(equipment_id,created_at,priority,recommendation) VALUES(?,?,?,?)",(eid,now(),rec["priority"],json.dumps(rec)))
        c.execute("INSERT INTO audit(actor,action,created_at) VALUES(?,?,?)",(u["sub"],f"proposal:{cur.lastrowid}",now()))
        return {"id":cur.lastrowid,**rec}
class Decision(BaseModel):state:Literal["approved","declined"]
@app.post("/api/v1/maintenance/{mid}/decision")
def decide(mid:int,body:Decision,u=Depends(admin)):
    with db.connect() as c:
        cur=c.execute("UPDATE maintenance SET state=?,reviewer=?,reviewed_at=? WHERE id=? AND state='pending'",(body.state,u["sub"],now(),mid))
        if cur.rowcount!=1:raise HTTPException(409,"No pending proposal")
        c.execute("INSERT INTO audit(actor,action,created_at) VALUES(?,?,?)",(u["sub"],f"{body.state}:{mid}",now()))
    return {"state":body.state,"physical_action":False}
class Scenario(BaseModel):
    load:float=Field(ge=.5,le=1.5)
    temperature_delta:float=Field(ge=-20,le=30)
    intervention:bool=False
@app.post("/api/v1/twin/{eid}/scenario")
def what_if(eid:str,body:Scenario,u=Depends(user)):
    return scenario(find(eid)["result"],body.load,body.temperature_delta,body.intervention)
@app.get("/api/v1/reports/fleet.csv")
def report(u=Depends(user)):
    out=io.StringIO();writer=csv.writer(out)
    writer.writerow(["equipment","source","cycle","rul_cycles","risk","failure_probability","anomaly"])
    for e in fleet():
        p=e["result"]
        if p:writer.writerow([e["id"],e["source"],e["cycle"],p["rul_cycles"],p["risk"],p["failure_probability"],p["anomaly"]])
    return StreamingResponse(iter([out.getvalue()]),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=fleet.csv"})
@app.websocket("/ws/live")
async def live(ws:WebSocket):
    await ws.accept()
    try:
        token=await asyncio.wait_for(ws.receive_text(),timeout=5)
        identity=decode(token)
        while time.time()<identity["exp"]:
            await ws.send_json(await asyncio.to_thread(fleet))
            await asyncio.sleep(2)
    except (WebSocketDisconnect,HTTPException,asyncio.TimeoutError):
        pass
    finally:
        try:await ws.close()
        except (RuntimeError,WebSocketDisconnect):pass

class CopilotQuery(BaseModel):
    question:str=Field(min_length=1,max_length=500)
    equipment_id:str|None=Field(default=None,max_length=80)
    use_ollama:bool=False

@app.post("/api/v1/copilot")
def copilot(body:CopilotQuery,u=Depends(user)):
    from .copilot import route,answer
    return answer(route(body.question,body.use_ollama),fleet(),maintenance(u),body.equipment_id)
