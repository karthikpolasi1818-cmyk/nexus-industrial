"use client";
import {useState,useEffect,useCallback} from "react";
import Twin from "./Twin";
import Chart from "./TrendChart";
const API=process.env.NEXT_PUBLIC_API_URL||"http://localhost:8000";
type Prediction={rul_cycles:number;rul_band:number[];failure_probability:number;health:number;risk:string;anomaly:boolean;anomaly_score:number;contributions:{signal:string;rul_change_if_reference:number}[];top_anomaly_signals:Record<string,number>;forecast_sensor_2:{step:number;naive:number;linear:number}[];model_version:string;dataset:string;explanation:string}
type Equipment={id:string;label:string;source:string;cycle:number;criticality:number;signals:Record<string,number>;result:Prediction}
type Hist={cycle:number;signals:Record<string,number>;result:Prediction}
type Schedule={id:number;equipment_id:string;state:string;priority:string;recommendation:{reason:string;estimated_downtime_hours:number;illustrative_cost_inr:number}}
type Summary=Record<string,number>;
const tabs=["Command center","Equipment fleet","Live telemetry","Failure prediction","RUL analytics","Anomalies","Digital twin","Maintenance planner","Alerts","Explainable AI","Model performance","AI copilot","Reports","System administration"];
function fmt(v:number|undefined,d=1){return typeof v==="number"?v.toFixed(d):"—"}
export default function Page(){
 const [token,setToken]=useState("");const [role,setRole]=useState("admin");const [password,setPassword]=useState("");const [error,setError]=useState("");const [status,setStatus]=useState("Offline");
 const [tab,setTab]=useState(tabs[0]);const [fleet,setFleet]=useState<Equipment[]>([]);const [summary,setSummary]=useState<Summary>({});const [selected,setSelected]=useState("");const [hist,setHist]=useState<Hist[]>([]);const [schedule,setSchedule]=useState<Schedule[]>([]);const [model,setModel]=useState<Record<string,unknown>>({});const [drift,setDrift]=useState<Record<string,unknown>>({});
 const [question,setQuestion]=useState("Which equipment has the highest risk?");const [copilot,setCopilot]=useState<Record<string,unknown>|null>(null);const [localLLM,setLocalLLM]=useState(false);const [loading,setLoading]=useState(false);const [signal,setSignal]=useState("sensor_2");const [load,setLoad]=useState(1);const [temp,setTemp]=useState(0);const [intervention,setIntervention]=useState(false);const [scenario,setScenario]=useState<{forecast:{step:number;estimated_cycles:number}[];assumption:string}|null>(null);
 const request=useCallback(async(path:string,method="GET",body?:unknown)=>{const r=await fetch(API+path,{method,headers:{"Authorization":"Bearer "+token,"Content-Type":"application/json"},body:body===undefined?undefined:JSON.stringify(body)});if(!r.ok){const data=await r.json().catch(()=>({detail:r.statusText}));throw new Error(typeof data.detail==="string"?data.detail:JSON.stringify(data.detail))}return r.json()},[token]);
 const refresh=useCallback(async()=>{try{const [f,s,m,p,d]=await Promise.all([request("/api/v1/equipment"),request("/api/v1/summary"),request("/api/v1/models"),request("/api/v1/maintenance"),request("/api/v1/drift")]);setFleet(f);setSummary(s);setModel(m);setSchedule(p);setDrift(d);setError("")}catch(e){setError(String(e))}},[request]);
 useEffect(()=>{if(!token)return;let closed=false;let ws:WebSocket;let retry:number;const connect=()=>{ws=new WebSocket(API.replace(/^http/,"ws")+"/ws/live");ws.onopen=()=>{setStatus("Live");ws.send(token)};ws.onmessage=e=>{try{setFleet(JSON.parse(e.data))}catch{}};ws.onerror=()=>setStatus("Reconnecting");ws.onclose=()=>{setStatus("Reconnecting");if(!closed)retry=window.setTimeout(connect,3000)}};connect();void refresh();const timer=window.setInterval(refresh,5000);return()=>{closed=true;clearTimeout(retry);clearInterval(timer);ws?.close()}},[token,refresh]);
 const equipment=fleet.find(e=>e.id===selected)||fleet[0];const eid=equipment?.id||"";
 useEffect(()=>{setHist([]);setScenario(null);if(!eid||!token)return;let active=true;const fn=()=>request("/api/v1/equipment/"+encodeURIComponent(eid)+"/history?limit=150").then(x=>{if(active)setHist(x)}).catch(e=>{if(active)setError(String(e))});void fn();const timer=window.setInterval(fn,3000);return()=>{active=false;clearInterval(timer)}},[eid,token,request]);
 async function login(e:React.FormEvent){e.preventDefault();setLoading(true);try{const r=await fetch(API+"/api/v1/auth/login",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({username:role,password})});if(!r.ok)throw new Error("Login failed. Check server and password.");const j=await r.json();setToken(j.access_token);setPassword("");setError("")}catch(e){setError(String(e))}finally{setLoading(false)}}
 async function action(path:string,body?:unknown){try{setError("");const r=await request(path,"POST",body);await refresh();return r}catch(e){setError(String(e));return null}}
 async function report(){try{const r=await fetch(API+"/api/v1/reports/fleet.csv",{headers:{Authorization:"Bearer "+token}});if(!r.ok)throw new Error("Report unavailable");const url=URL.createObjectURL(await r.blob());const a=document.createElement("a");a.href=url;a.download="fleet.csv";a.click();URL.revokeObjectURL(url)}catch(e){setError(String(e))}}
 const p=equipment?.result;
 const filtered=tab==="Anomalies"?fleet.filter(e=>e.result.anomaly):tab==="Alerts"?fleet.filter(e=>e.result.risk!=="healthy"):fleet;
 if(!token)return <main className="login"><form onSubmit={login} className="panel"><div className="brand"><span className="mark">N</span><div>NEXUS INDUSTRIAL<small>OPERATIONS PLATFORM</small></div></div><h1>Sign in</h1><label>Role<select value={role} onChange={e=>setRole(e.target.value)}><option>admin</option><option>viewer</option></select></label><label>Password<input type="password" required value={password} onChange={e=>setPassword(e.target.value)}/></label><button disabled={loading}>{loading?"Connecting…":"Access command center"}</button>{error&&<p className="error">{error}</p>}<p className="sub">Local demonstration. Use the password generated by setup.ps1.</p></form></main>
 return <div className="shell"><aside><div className="brand"><span className="mark">N</span><div>NEXUS<small>INDUSTRIAL AI</small></div></div><nav>{tabs.map((t,i)=><button key={t} className={t===tab?"active":""} onClick={()=>setTab(t)}><span className="navicon">{["▦","▤","∿","◇","◷","⚠","⬡","▣","◉","⌁","▥","✦","▧","⚙"][i]}</span>{t}</button>)}</nav><div className="asidefoot">LOCAL ENGINEERING DEMO</div></aside><main className="main"><header><div><div className="eyebrow">OPERATIONS / {tab.toUpperCase()}</div><h1>{tab}</h1></div><div className="header-actions"><span className="live"><i/>{status}</span><button className="secondary" onClick={()=>{setToken("");setFleet([]);setSummary({});setHist([])}}>Sign out</button></div></header>
 <div className="notice">Model domain: <b>{String(model.dataset||"not loaded").toUpperCase()}</b> · Decision support only. No equipment control.</div>{error&&<p className="error">{error}</p>}
 {["Command center","Equipment fleet","Failure prediction","RUL analytics","Anomalies","Alerts"].includes(tab)&&<>
 {tab==="Command center"&&<div className="kpis">{[["Equipment","equipment"],["Healthy","healthy"],["At risk","at_risk"],["Critical","critical"],["Anomalies","active_anomalies"],["Pending work","pending_maintenance"]].map(([label,key])=><div className="panel kpi" key={key}><span>{label}</span><strong>{summary[key]??"—"}</strong></div>)}</div>}
 <div className="panel"><div className="panelhead"><h2>Fleet condition</h2><span className="sub">{filtered.length} assets</span></div><div className="tablewrap"><table><thead><tr><th>Equipment</th><th>Cycle</th><th>Health</th><th>30-cycle risk</th><th>RUL cycles</th><th>State</th></tr></thead><tbody>{filtered.map(e=><tr key={e.id} onClick={()=>setSelected(e.id)} className={eid===e.id?"selected":""}><td><button className="link" onClick={()=>setSelected(e.id)}>{e.id}</button><small>{e.source}</small></td><td>{e.cycle}</td><td><div className="track"><div style={{width:e.result.health+"%",background:e.result.health>65?"#47d6b2":"#f4ae64"}}/></div>{fmt(e.result.health,0)}%</td><td>{fmt(e.result.failure_probability*100)}%</td><td>{fmt(e.result.rul_cycles)}</td><td><span className={"risk "+e.result.risk}>{e.result.risk}</span></td></tr>)}</tbody></table></div>{!filtered.length&&<p className="sub">No matching assets. Start the sensor simulator.</p>}</div></>}
 {["Command center","Live telemetry","Digital twin","Explainable AI","Failure prediction","RUL analytics","Maintenance planner"].includes(tab)&&<div className="panel"><div className="panelhead"><h2>Asset detail</h2><select value={eid} onChange={e=>setSelected(e.target.value)}>{fleet.map(e=><option key={e.id}>{e.id}</option>)}</select></div>{!p?<p className="sub">Waiting for telemetry.</p>:<>
 <div className="detailgrid"><div><span className="sub">Remaining useful life</span><div className="big">{fmt(p.rul_cycles)} <small>cycles</small></div><span className="sub">Empirical band: {p.rul_band.map(v=>fmt(v)).join(" – ")}</span></div><div><span className="sub">Failure probability (30 cycles)</span><div className="big">{fmt(p.failure_probability*100)}%</div></div><div><span className="sub">Health score (risk proxy)</span><div className="big">{fmt(p.health)}%</div></div></div>
 {tab!=="Explainable AI"&&<div className="split"><div><div className="panelhead"><h3>Signal history</h3><select value={signal} onChange={e=>setSignal(e.target.value)}>{Object.keys(equipment.signals).map(s=><option key={s}>{s}</option>)}</select></div><Chart values={hist.map(h=>h.signals[signal])} cycles={hist.map(h=>h.cycle)} label={signal} unit="native units"/><p className="sub">Latest: {fmt(equipment.signals[signal],3)} · Source-native units</p></div><Twin health={p.health}/></div>}
 
{(tab==="Failure prediction" || tab==="RUL analytics") && (
  <div className="trend-grid">

    <Chart
      values={hist.map(h=>h.result.rul_cycles)}
      cycles={hist.map(h=>h.cycle)}
      label="Remaining useful life"
      unit="cycles"
      color="#53dfbd"
      minY={0}
    />

    <Chart
      values={hist.map(h=>h.result.failure_probability*100)}
      cycles={hist.map(h=>h.cycle)}
      label="Failure probability ? 30-cycle horizon"
      unit="%"
      color="#ff7585"
      minY={0}
      maxY={100}
    />

    <Chart
      values={hist.map(h=>h.result.health)}
      cycles={hist.map(h=>h.cycle)}
      label="Equipment health ? risk proxy"
      unit="%"
      color="#f4bf65"
      minY={0}
      maxY={100}
    />

    <Chart
      values={hist.map(h=>h.result.anomaly_score)}
      cycles={hist.map(h=>h.cycle)}
      label="Anomaly score"
      color="#79aaf5"
    />

  </div>
)}
{tab==="Live telemetry"&&<><h3>Next five cycles · sensor_2</h3><Chart values={p.forecast_sensor_2.map(x=>x.linear)}/><p className="sub">Illustrative linear drift projection, compared with naive carry-forward.</p></>}
 {tab==="Digital twin"&&<div className="scenario"><label>Relative load {load.toFixed(2)}<input type="range" min=".5" max="1.5" step=".05" value={load} onChange={e=>setLoad(+e.target.value)}/></label><label>Hypothetical temperature change {temp}°C<input type="range" min="-20" max="30" value={temp} onChange={e=>setTemp(+e.target.value)}/></label><label><input type="checkbox" checked={intervention} onChange={e=>setIntervention(e.target.checked)}/> Simulate maintenance intervention</label><button onClick={async()=>setScenario(await action("/api/v1/twin/"+eid+"/scenario",{load,temperature_delta:temp,intervention}))}>Run scenario</button>{scenario&&<><Chart values={scenario.forecast.map(s=>s.estimated_cycles)}/><p className="sub">{scenario.assumption}</p></>}</div>}
 {tab==="Explainable AI"&&<><p className="sub">{p.explanation}</p>{p.contributions.map(c=><div className="explain" key={c.signal}><span>{c.signal}</span><div className="track"><div style={{width:Math.min(100,Math.abs(c.rul_change_if_reference)*4)+"%"}}/></div><b>{fmt(c.rul_change_if_reference,2)} cycles</b></div>)}</>}
 {tab==="Maintenance planner"&&role==="admin"&&<button onClick={()=>action("/api/v1/maintenance/"+eid)}>Create maintenance proposal</button>}
 </>}</div>}
 {tab==="Maintenance planner"&&<div className="panel"><h2>Review queue</h2>{schedule.map(s=><article className="proposal" key={s.id}><h3>{s.equipment_id} · {s.priority} · {s.state}</h3><p>{s.recommendation.reason}</p><p className="sub">Illustrative downtime {s.recommendation.estimated_downtime_hours}h · ₹{s.recommendation.illustrative_cost_inr}</p>{s.state==="pending"&&role==="admin"&&<div className="header-actions"><button onClick={()=>action("/api/v1/maintenance/"+s.id+"/decision",{state:"approved"})}>Approve proposal</button><button className="secondary" onClick={()=>action("/api/v1/maintenance/"+s.id+"/decision",{state:"declined"})}>Decline</button></div>}</article>)}{!schedule.length&&<p className="sub">No proposals.</p>}</div>}
 {tab==="Model performance"&&<div className="panel"><h2>Measured evaluation</h2><pre>{JSON.stringify(model,null,2)}</pre></div>}
 {tab==="AI copilot"&&<div className="panel"><h2>Evidence-based assistant</h2><label>Question<input value={question} onChange={e=>setQuestion(e.target.value)} maxLength={500}/></label><label><input type="checkbox" checked={localLLM} onChange={e=>setLocalLLM(e.target.checked)}/> Use local Ollama for intent classification</label><button onClick={async()=>setCopilot(await action("/api/v1/copilot",{question,use_ollama:localLLM}))}>Retrieve evidence</button>{copilot&&<pre>{JSON.stringify(copilot,null,2)}</pre>}</div>}
 {tab==="Reports"&&<div className="panel"><h2>Fleet condition report</h2><button onClick={report}>Download CSV</button></div>}
 {tab==="System administration"&&<div className="panel"><h2>Model and drift diagnostics</h2><p className="sub">Current session: {role} · API {API} · WebSocket {status}</p><pre>{JSON.stringify(drift,null,2)}</pre></div>}
 <footer>NEXUS INDUSTRIAL • Simulation and research workflow • Human approval required</footer></main></div>
}
