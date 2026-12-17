"""Generate a global SHAP ranking for the selected XGBoost/tree model if supported."""
import json
import joblib
import numpy as np
import shap
from .config import ARTIFACT,ROOT
from .data import features,synthetic,load_cmapss
from .train import split_groups

def main():
    b=joblib.load(ARTIFACT);r=b["report"]
    data=synthetic(60,r["seed"]) if r["dataset"]=="demo" else load_cmapss(ROOT/"data/cmapss/train_FD001.txt")
    tr,va,te=split_groups(data,r["seed"])
    x=features(data)
    bg=x[data.unit.isin(tr)].sample(50,random_state=42)
    test=x[data.unit.isin(te)].sample(20,random_state=42)
    model=b["rul"]
    try:values=shap.TreeExplainer(model)(test).values
    except Exception as exc:
        print("Tree explainer unavailable, using permutation:", type(exc).__name__)
        values=shap.Explainer(model.predict,shap.maskers.Independent(bg),algorithm="permutation")(test,max_evals=2*test.shape[1]+1).values
    ranking=sorted(zip(test.columns,np.abs(values).mean(axis=0).tolist()),key=lambda t:t[1],reverse=True)
    output={"dataset":r["dataset"],"model_version":r["version"],"sample_size":len(test),"mean_absolute_shap":dict(ranking),"note":"Attributions are model associations, not physical causality."}
    (ARTIFACT.parent/"shap.json").write_text(json.dumps(output,indent=2));print(json.dumps(output,indent=2))
if __name__=="__main__":main()
