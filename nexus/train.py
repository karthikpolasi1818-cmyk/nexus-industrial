"""Group-disjoint training, validation selection, untouched testing."""
import argparse
import json
import hashlib
import time
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
from sklearn.ensemble import HistGradientBoostingRegressor, HistGradientBoostingClassifier, IsolationForest, RandomForestClassifier
from sklearn.linear_model import Ridge, LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    mean_absolute_error, mean_squared_error, r2_score, average_precision_score, roc_auc_score,
    precision_score, recall_score, f1_score, confusion_matrix, brier_score_loss
)
from .data import load_cmapss, synthetic, features, target, FEATURES, SIGNALS
from .config import ROOT, ARTIFACT


def regression(y, p):
    d = np.asarray(p) - np.asarray(y)
    nasa = np.expm1(np.where(d < 0, -d/13, d/10))
    return {"mae": float(mean_absolute_error(y,p)), "rmse": float(np.sqrt(mean_squared_error(y,p))),
            "r2": float(r2_score(y,p)), "nasa_score": float(nasa.sum())}


def classification(y, p):
    z = np.asarray(p) >= .5
    tn, fp, fn, tp = confusion_matrix(y,z,labels=[0,1]).ravel()
    return {"precision":float(precision_score(y,z,zero_division=0)),
            "recall":float(recall_score(y,z,zero_division=0)),
            "f1":float(f1_score(y,z,zero_division=0)),
            "pr_auc":float(average_precision_score(y,p)),
            "roc_auc":float(roc_auc_score(y,p)) if len(np.unique(y)) > 1 else None,
            "brier":float(brier_score_loss(y,p)),
            "confusion_matrix":[[int(tn),int(fp)],[int(fn),int(tp)]],
            "false_alarm_rate":float(fp/max(1,fp+tn))}


def fit_regressors(seed, x, y):
    models={"ridge":make_pipeline(StandardScaler(),Ridge(alpha=15)),
            "hist_gradient_boosting":HistGradientBoostingRegressor(max_iter=80,max_leaf_nodes=15,random_state=seed)}
    try:
        from xgboost import XGBRegressor
        models["xgboost"]=XGBRegressor(n_estimators=100,max_depth=4,learning_rate=.07,n_jobs=2,random_state=seed)
    except ImportError:
        pass
    return {k:m.fit(x,y) for k,m in models.items()}


def fit_classifiers(seed,x,y):
    models={"logistic":make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000)),
            "random_forest":RandomForestClassifier(n_estimators=80,max_depth=10,n_jobs=2,random_state=seed),
            "hist_gradient_boosting":HistGradientBoostingClassifier(max_iter=80,max_leaf_nodes=15,random_state=seed)}
    try:
        from xgboost import XGBClassifier
        models["xgboost"]=XGBClassifier(n_estimators=100,max_depth=4,learning_rate=.07,n_jobs=2,random_state=seed)
    except ImportError:
        pass
    return {k:m.fit(x,y) for k,m in models.items()}


def split_groups(df, seed):
    ids=np.random.default_rng(seed).permutation(df.unit.unique())
    a,b=int(len(ids)*.65),int(len(ids)*.83)
    if min(a,b-a,len(ids)-b)<2: raise ValueError("Need at least twelve engine IDs")
    return ids[:a],ids[a:b],ids[b:]


def cap_positive(model,x):
    return np.maximum(0,model.predict(x))


def train(mode="demo", seed=42, artifact=ARTIFACT):
    t=time.perf_counter()
    if mode=="demo":
        df=synthetic(60,seed); external=None
    else:
        folder=ROOT/"data/cmapss"
        df=load_cmapss(folder/"train_FD001.txt")
        test=load_cmapss(folder/"test_FD001.txt")
        truth=pd.read_csv(folder/"RUL_FD001.txt",sep=r"\s+",header=None).iloc[:,0]
        ids=sorted(test.unit.unique())
        if len(ids)!=len(truth): raise ValueError("Test RUL count mismatch")
        external=(test,dict(zip(ids,truth)))
    train_ids,val_ids,test_ids=split_groups(df,seed)
    x=features(df); y=target(df)
    mt,mv,ms=[df.unit.isin(ids) for ids in (train_ids,val_ids,test_ids)]
    regressors=fit_regressors(seed,x[mt],y[mt])
    classifiers=fit_classifiers(seed,x[mt],(y[mt]<=30).astype(int))
    prior=float(y[mt].mean())
    val_reg={k:regression(y[mv],cap_positive(m,x[mv])) for k,m in regressors.items()}
    val_reg["constant_baseline"]=regression(y[mv],np.repeat(prior,mv.sum()))
    val_cls={k:classification(y[mv]<=30,m.predict_proba(x[mv])[:,1]) for k,m in classifiers.items()}
    rk=min(regressors,key=lambda k:val_reg[k]["mae"])
    ck=max(classifiers,key=lambda k:val_cls[k]["pr_auc"])
    reg,clf=regressors[rk],classifiers[ck]
    error=np.abs(y[mv]-cap_positive(reg,x[mv]))
    interval=float(np.quantile(error,.90,method="higher"))
    pred=cap_positive(reg,x[ms])
    anomaly=IsolationForest(n_estimators=80,contamination=.03,random_state=seed,n_jobs=2)
    early=mt & (df.cycle <= 25)
    anomaly.fit(df.loc[early,SIGNALS])
    ref=df.loc[early,SIGNALS].median()
    scale=df.loc[early,SIGNALS].std().clip(lower=1e-6)
    report={"dataset":mode,"version":datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"),
            "training_data_sha256":hashlib.sha256(df.to_csv(index=False).encode()).hexdigest(),
            "seed":seed,"horizon_cycles":30,"train_units":int(len(train_ids)),"validation_units":int(len(val_ids)),
            "holdout_units":int(len(test_ids)), "validation_rul":val_reg,"validation_failure":val_cls,
            "selected_rul":rk,"selected_failure":ck,
            "holdout_rul":regression(y[ms],pred),
            "holdout_failure":classification(y[ms]<=30,clf.predict_proba(x[ms])[:,1]),
            "holdout_interval_coverage":float((np.abs(y[ms]-pred)<=interval).mean()),
            "empirical_interval_halfwidth":interval,"interval_note":"Validation residual band; not a guarantee. Correlated windows.",
            "anomaly_note":"Isolation Forest fit on early training cycles; no ground-truth anomaly labels.",
            "train_seconds":round(time.perf_counter()-t,2)}
    if external:
        test,truth=external
        xt=features(test); last=test.groupby("unit").tail(1)
        actual=last.unit.map(truth)
        report["official_test_last_cycles"]=regression(actual,cap_positive(reg,xt.loc[last.index]))
    bundle={"rul":reg,"classifier":clf,"anomaly":anomaly,"features":FEATURES,
            "ref":ref,"scale":scale,"feature_reference":x[mt].median(),"interval":interval,"report":report}
    artifact=Path(artifact); artifact.parent.mkdir(parents=True,exist_ok=True)
    temp=artifact.with_suffix(".tmp")
    joblib.dump(bundle,temp); temp.replace(artifact)
    artifact.with_suffix(".json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    try:
        import mlflow
        mlflow.set_experiment("nexus-industrial-"+mode)
        with mlflow.start_run(run_name=report["version"]):
            mlflow.log_params({"seed":seed,"model":rk,"classifier":ck,"data_hash":report["training_data_sha256"]})
            mlflow.log_metrics({f"holdout_{k}":v for k,v in report["holdout_rul"].items()})
            mlflow.log_artifact(str(artifact.with_suffix(".json")))
    except ImportError:
        pass
    print(json.dumps(report,indent=2))
    return report


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--dataset",choices=["demo","cmapss"],default="demo")
    p.add_argument("--seed",type=int,default=42)
    p.add_argument("--artifact",type=Path,default=ARTIFACT)
    a=p.parse_args(); train(a.dataset,a.seed,a.artifact)
