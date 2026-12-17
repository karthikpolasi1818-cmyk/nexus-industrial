"""Separate static fault classifier for UCI AI4I (not future-horizon prediction)."""
import json
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.metrics import average_precision_score
from .train import fit_classifiers,classification
from .config import ROOT

def main():
    df=pd.read_csv(ROOT/"data/ai4i/ai4i2020.csv")
    inputs=["Type","Air temperature [K]","Process temperature [K]","Rotational speed [rpm]","Torque [Nm]","Tool wear [min]"]
    labels=["Machine failure","TWF","HDF","PWF","OSF","RNF"]
    if df[inputs+labels].isna().any().any(): raise ValueError("Missing AI4I values")
    if not df[labels].isin([0,1]).all().all(): raise ValueError("Invalid labels")
    tr,te=train_test_split(df,test_size=.2,stratify=df["Machine failure"],random_state=42)
    pre=ColumnTransformer([("type",OneHotEncoder(handle_unknown="ignore",sparse_output=False),["Type"])],remainder="passthrough").fit(tr[inputs])
    x,xt=pre.transform(tr[inputs]),pre.transform(te[inputs])
    report={"note":"Synthetic contemporaneous failure labels, not prospective forecasts."}
    for label in labels:
        if tr[label].nunique()<2 or te[label].nunique()<2:
            report[label]={"skipped":"Insufficient positives in split"};continue
        models=fit_classifiers(42,x,tr[label])
        report[label]={name:classification(te[label],m.predict_proba(xt)[:,1]) for name,m in models.items()}
    folder=ROOT/"artifacts";folder.mkdir(exist_ok=True)
    (folder/"ai4i.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
