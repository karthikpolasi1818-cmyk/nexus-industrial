"""Inference and decision support; no hardware actuation."""
import json
import numpy as np
import pandas as pd
from .data import SIGNALS,FEATURES,features

def predict(bundle, history):
    frame=pd.DataFrame(history)
    frame["unit"]=1
    x=features(frame).iloc[[-1]]
    model=bundle["rul"]; classifier=bundle["classifier"]
    rul=max(0,float(model.predict(x)[0]))
    probability=float(classifier.predict_proba(x)[0,1])
    sensor=frame[SIGNALS].iloc[[-1]]
    anomaly=bool(bundle["anomaly"].predict(sensor)[0]==-1)
    score=float(-bundle["anomaly"].decision_function(sensor)[0])
    z=((sensor.iloc[0]-bundle["ref"])/bundle["scale"]).abs().sort_values(ascending=False)
    risk="critical" if probability>=.7 or rul<=10 else "at-risk" if probability>=.35 or rul<=30 or anomaly else "healthy"
    # Counterfactual perturbation relative to the training median (not SHAP).
    candidates={}
    for name in SIGNALS:
        copy=x.copy()
        cols=[f for f in FEATURES if f.startswith(name+"_")]
        copy.loc[:,cols]=bundle["feature_reference"][cols].to_numpy()
        candidates[name]=float(model.predict(copy)[0]-rul)
    contributions=sorted(candidates.items(),key=lambda item:abs(item[1]),reverse=True)[:5]
    band=bundle["interval"]
    recent=frame.tail(10)
    # Naive carry-forward and drift projection in observed cycle units.
    slope=(recent["sensor_2"].iloc[-1]-recent["sensor_2"].iloc[0])/max(1,len(recent)-1)
    future=[{"step":i,"naive":float(recent["sensor_2"].iloc[-1]),"linear":float(recent["sensor_2"].iloc[-1]+slope*i)} for i in range(1,6)]
    health=float(np.clip(100*(1-probability),0,100))
    return {"rul_cycles":round(rul,2),"rul_band":[round(max(0,rul-band),2),round(rul+band,2)],
            "failure_probability":round(probability,5),"horizon_cycles":30,"health":round(health,1),
            "risk":risk,"anomaly":anomaly,"anomaly_score":score,"top_anomaly_signals":z.head(5).to_dict(),
            "contributions":[{"signal":k,"rul_change_if_reference":round(v,3)} for k,v in contributions],
            "forecast_sensor_2":future,"explanation":"Counterfactual feature substitution is association, not physical cause or SHAP.",
            "model_version":bundle["report"]["version"],"dataset":bundle["report"]["dataset"]}

def recommendation(pred,criticality):
    priority="urgent" if pred["risk"]=="critical" else "planned" if pred["risk"]=="at-risk" else "monitor"
    if criticality>=4 and priority=="planned": priority="urgent"
    downtime={"urgent":4,"planned":2,"monitor":0}[priority]
    cost=downtime*1500
    return {"priority":priority,"inspection_signals":list(pred["top_anomaly_signals"])[:3],
            "suggested_window_cycles":max(0,int(pred["rul_band"][0])-10),
            "estimated_downtime_hours":downtime,"illustrative_cost_inr":cost,
            "reason":f'{pred["risk"]}; model estimates {pred["rul_cycles"]} cycles RUL and {pred["failure_probability"]:.1%} risk within 30 cycles.',
            "assumptions":"Illustrative cost of INR 1500 per hour, no parts included; inspect with engineer; not validated safety advice.",
            "human_approval_required":True}

def scenario(pred,load,temperature,intervention):
    # Pure illustrative simulated state progression; never writes to equipment.
    rate=max(.25,1+(load-1)*.8+temperature*.015)
    initial=max(0,pred["rul_cycles"]+(25 if intervention else 0))
    return {"assumption":"Illustrative heuristic; load/temperature are hypothetical, not calibrated C-MAPSS physics.",
            "forecast":[{"step":i,"estimated_cycles":round(max(0,initial-rate*i),2)} for i in range(0,31,5)],
            "controls_equipment":False}
