"""Train LSTM/GRU RUL, autoencoder and LSTM next-sensor forecast on disjoint engines.
These experimental models are evaluated separately and are not silently promoted.
"""
import argparse
import copy
import json
import random
import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.utils.data import DataLoader,TensorDataset
from sklearn.preprocessing import StandardScaler
from .data import SIGNALS,synthetic,load_cmapss,target
from .train import split_groups,regression
from .config import ROOT

class SequenceNet(nn.Module):
    def __init__(self,size,arch="lstm"):
        super().__init__()
        self.rnn=(nn.LSTM if arch=="lstm" else nn.GRU)(size,32,batch_first=True)
        self.head=nn.Sequential(nn.Linear(32,16),nn.ReLU(),nn.Linear(16,1))
    def forward(self,x):
        h,_=self.rnn(x)
        return self.head(h[:,-1]).squeeze(-1)

class Autoencoder(nn.Module):
    def __init__(self,size):
        super().__init__()
        self.net=nn.Sequential(nn.Linear(size,32),nn.ReLU(),nn.Linear(32,8),nn.ReLU(),nn.Linear(8,32),nn.ReLU(),nn.Linear(32,size))
    def forward(self,x):return self.net(x)

def windows(df,ids,scaler,width,task):
    x=[];y=[]
    for uid in ids:
        group=df[df.unit==uid].sort_values("cycle")
        z=scaler.transform(group[SIGNALS]).astype("float32")
        labels=group.rul.to_numpy(dtype="float32")
        end=len(group)-(1 if task=="forecast" else 0)
        for i in range(width-1,end):
            x.append(z[i-width+1:i+1]);y.append(z[i+1,SIGNALS.index("sensor_2")] if task=="forecast" else labels[i]/100)
    if not x:raise ValueError("Insufficient sequences")
    return torch.tensor(np.array(x)),torch.tensor(np.array(y),dtype=torch.float32)

def fit(model,training,validation,epochs,device):
    model.to(device);criterion=nn.MSELoss();opt=torch.optim.Adam(model.parameters(),lr=.002)
    scheduler=torch.optim.lr_scheduler.ReduceLROnPlateau(opt,patience=1,factor=.5)
    best=float("inf");state=None;stale=0
    for epoch in range(epochs):
        model.train()
        for x,y in DataLoader(TensorDataset(*training),batch_size=128,shuffle=True):
            opt.zero_grad();loss=criterion(model(x.to(device)),y.to(device));loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(),2);opt.step()
        model.eval()
        with torch.no_grad():
            sums=0;count=0
            for x,y in DataLoader(TensorDataset(*validation),batch_size=256):
                sums+=criterion(model(x.to(device)),y.to(device)).item()*len(x);count+=len(x)
            val=sums/count
        print("epoch",epoch+1,"validation_mse",val,flush=True);scheduler.step(val)
        if val<best-1e-6:best=val;state=copy.deepcopy(model.state_dict());stale=0
        else:stale+=1
        if stale>=4:break
    if state is None:raise RuntimeError("No finite checkpoint")
    model.load_state_dict(state)
    return best

def inference(model,x,device):
    model.eval()
    with torch.no_grad():
        return torch.cat([model(z.to(device)).cpu() for z in x.split(256)]).numpy()

def main():
    p=argparse.ArgumentParser();p.add_argument("--dataset",choices=["demo","cmapss"],default="demo");p.add_argument("--epochs",type=int,default=8);p.add_argument("--window",type=int,default=20);a=p.parse_args()
    if a.epochs<1 or not 2<=a.window<=60:raise ValueError("Invalid epochs/window")
    seed=42;random.seed(seed);np.random.seed(seed);torch.manual_seed(seed);torch.set_num_threads(2)
    device=torch.device("cuda" if torch.cuda.is_available() else "cpu")
    df=synthetic(60,seed) if a.dataset=="demo" else load_cmapss(ROOT/"data/cmapss/train_FD001.txt")
    df["rul"]=target(df)
    train,val,test=split_groups(df,seed)
    scaler=StandardScaler().fit(df.loc[df.unit.isin(train),SIGNALS])
    folder=ROOT/"artifacts";folder.mkdir(exist_ok=True)
    report={"dataset":a.dataset,"device":str(device),"window":a.window,"scope":"Group-disjoint experimental models, not deployed."}
    for name,task in [("lstm","rul"),("gru","rul"),("lstm_forecast","forecast")]:
        tr,va,te=[windows(df,ids,scaler,a.window,task) for ids in (train,val,test)]
        model=SequenceNet(len(SIGNALS),"gru" if name=="gru" else "lstm")
        fit(model,tr,va,a.epochs,device)
        prediction=inference(model,te[0],device)
        if task=="rul":report[name]=regression(te[1].numpy()*100,np.maximum(0,prediction*100))
        else:
            true=te[1].numpy();naive=te[0][:,-1,SIGNALS.index("sensor_2")].numpy()
            scale=scaler.scale_[SIGNALS.index("sensor_2")]
            report[name]={"mae_native_units":float(np.mean(abs(true-prediction))*scale),"naive_mae_native_units":float(np.mean(abs(true-naive))*scale)}
        torch.save({"weights":model.cpu().state_dict(),"architecture":name,"window":a.window,"mean":scaler.mean_.tolist(),"scale":scaler.scale_.tolist(),"signals":SIGNALS},folder/(name+".pt"))
    normal=[]
    for ids in (train,val,test):
        sample=df[df.unit.isin(ids)&(df.cycle<=25)]
        normal.append(torch.tensor(scaler.transform(sample[SIGNALS]),dtype=torch.float32))
    ae=Autoencoder(len(SIGNALS))
    fit(ae,(normal[0],normal[0]),(normal[1],normal[1]),a.epochs,device)
    err=lambda z:np.mean((inference(ae,z,device)-z.numpy())**2,axis=1)
    threshold=float(np.quantile(err(normal[1]),.97));report["autoencoder"]={"threshold":threshold,"early_holdout_flag_rate":float((err(normal[2])>threshold).mean()),"note":"Early-life proxy only; no labeled anomaly recall."}
    torch.save({"weights":ae.cpu().state_dict(),"threshold":threshold,"mean":scaler.mean_.tolist(),"scale":scaler.scale_.tolist()},folder/"autoencoder.pt")
    (folder/"deep.json").write_text(json.dumps(report,indent=2),encoding="utf-8");print(json.dumps(report,indent=2))
if __name__=="__main__":main()
