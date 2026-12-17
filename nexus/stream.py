"""Local stream bridge: MQTT QoS1 -> Kafka -> REST ingestion.
Run two processes, gateway and consumer. At-least-once; explicit DLQ.
"""
import argparse
import json
import os
import time
import httpx
import paho.mqtt.client as mqtt
from confluent_kafka import Producer,Consumer
from .config import ROOT

BROKER=os.getenv("NEXUS_KAFKA","localhost:9092")
MQTT=os.getenv("NEXUS_MQTT","localhost")
TOPIC="nexus.telemetry"
DLQ="nexus.deadletter"

def gateway():
    producer=Producer({"bootstrap.servers":BROKER,"enable.idempotence":True,"acks":"all"})
    client=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,client_id="nexus-gateway",manual_ack=True)
    def on_connect(c,userdata,flags,reason,props):
        if reason==0:c.subscribe("nexus/telemetry",qos=1)
    def on_message(c,userdata,msg):
        result=[]
        try:
            obj=json.loads(msg.payload)
            if not isinstance(obj,dict):raise ValueError("Expected object")
            key=str(obj.get("equipment_id","invalid"))
            topic=TOPIC;payload=msg.payload
        except (ValueError,UnicodeError):
            topic=DLQ;key="invalid";payload=json.dumps({"error":"Invalid JSON","payload_hex":msg.payload[:4096].hex()}).encode()
        try:
            producer.produce(topic,key=key,value=payload,on_delivery=lambda err,message:result.append(err))
            remaining=producer.flush(10)
            if remaining==0 and result==[None]:c.ack(msg.mid,msg.qos)
            else:raise RuntimeError("Kafka publish not confirmed")
        except Exception as exc:
            print("Gateway stopped without acknowledging:",exc,flush=True);c.disconnect()
    client.on_connect=on_connect;client.on_message=on_message
    client.connect(MQTT,1883);client.loop_forever()

def consumer():
    c=Consumer({"bootstrap.servers":BROKER,"group.id":"nexus-ingestion","auto.offset.reset":"earliest","enable.auto.commit":False})
    producer=Producer({"bootstrap.servers":BROKER,"enable.idempotence":True})
    c.subscribe([TOPIC])
    with httpx.Client(base_url="http://localhost:8000",timeout=60) as client:
        def login():
            r=client.post("/api/v1/auth/login",json={"username":"admin","password":os.environ["NEXUS_ADMIN_PASSWORD"]});r.raise_for_status()
            client.headers["Authorization"]="Bearer "+r.json()["access_token"]
        login()
        try:
            while True:
                msg=c.poll(1)
                if msg is None:continue
                if msg.error():raise RuntimeError(msg.error())
                for attempt in range(3):
                    try:
                        r=client.post("/api/v1/telemetry",content=msg.value(),headers={"Content-Type":"application/json"})
                        if r.status_code==401:login();continue
                        if r.status_code>=500:r.raise_for_status()
                        if r.is_success:break
                        # Permanent application rejects go to DLQ, preserving original offset.
                        delivery=[]
                        producer.produce(DLQ,key=msg.key(),value=json.dumps({"status":r.status_code,"error":r.text[:2048],"payload_hex":msg.value().hex(),"offset":msg.offset()}).encode(),on_delivery=lambda err,m:delivery.append(err))
                        if producer.flush(10)!=0 or delivery!=[None]:raise RuntimeError("DLQ not confirmed")
                        break
                    except (httpx.HTTPError,RuntimeError):
                        if attempt==2:raise
                        time.sleep(2**attempt)
                else:raise RuntimeError("Retry budget exhausted")
                c.commit(message=msg,asynchronous=False)
                print("Committed",msg.partition(),msg.offset(),flush=True)
        finally:c.close()

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["gateway","consumer"]);a=p.parse_args()
    (gateway if a.mode=="gateway" else consumer)()
