import os
import tempfile
import unittest
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
from fastapi.testclient import TestClient

tmp=tempfile.TemporaryDirectory()
os.environ.update(NEXUS_SECRET="test-only-secret-0123456789abcdefghi",NEXUS_ADMIN_PASSWORD="test-only-password",NEXUS_VIEWER_PASSWORD="viewer-only-password",
                  NEXUS_DB=str(Path(tmp.name)/"test.sqlite"),NEXUS_ARTIFACT=str(Path(__file__).resolve().parents[1]/"artifacts/model.joblib"))
from nexus.data import synthetic,features,target,SIGNALS
from nexus.train import split_groups
from nexus import config

class TestCore(unittest.TestCase):
    def test_leakage(self):
        f=synthetic(12,77);ids=split_groups(f,42)
        self.assertFalse(set(ids[0])&set(ids[1]));self.assertFalse(set(ids[1])&set(ids[2]));self.assertFalse(set(ids[0])&set(ids[2]))
        cut=f[f.cycle<=35]
        np.testing.assert_allclose(features(f).loc[cut.index],features(cut),rtol=1e-10)
        self.assertTrue((target(f)>=0).all())
    def test_api(self):
        from nexus.api import app
        self.assertTrue(config.ARTIFACT.exists(),"Train demo artifact first")
        with TestClient(app) as c:
            self.assertEqual(c.get("/health").status_code,200)
            self.assertEqual(c.get("/ready").status_code,200)
            self.assertEqual(c.get("/api/v1/equipment").status_code,401)
            def token(role,password):
                r=c.post("/api/v1/auth/login",json={"username":role,"password":password})
                self.assertEqual(r.status_code,200)
                return {"Authorization":"Bearer "+r.json()["access_token"]}
            admin=token("admin","test-only-password");viewer=token("viewer","viewer-only-password")
            row=synthetic(1,99).iloc[0]
            event={"event_id":"test1","equipment_id":"engine-test","source":"demo","cycle":1,"observed_at":datetime.now(timezone.utc).isoformat(),"signals":{s:float(row[s]) for s in SIGNALS}}
            self.assertEqual(c.post("/api/v1/telemetry",json=event,headers=viewer).status_code,403)
            out=c.post("/api/v1/telemetry",json=event,headers=admin);self.assertEqual(out.status_code,200,out.text)
            self.assertGreaterEqual(out.json()["prediction"]["rul_cycles"],0)
            self.assertEqual(c.post("/api/v1/telemetry",json=event,headers=admin).json()["status"],"duplicate")
            self.assertEqual(c.post("/api/v1/telemetry",json={**event,"event_id":"test2"},headers=admin).status_code,409)
            self.assertEqual(c.post("/api/v1/telemetry",json={**event,"signals":{}},headers=admin).status_code,422)
            self.assertEqual(c.get("/api/v1/summary",headers=viewer).json()["equipment"],1)
            self.assertEqual(c.get("/api/v1/equipment/engine-test/history",headers=viewer).status_code,200)
            self.assertEqual(c.get("/api/v1/models",headers=viewer).status_code,200)
            self.assertEqual(c.get("/api/v1/drift",headers=viewer).status_code,200)
            prop=c.post("/api/v1/maintenance/engine-test",headers=admin);self.assertEqual(prop.status_code,200)
            pid=prop.json()["id"]
            self.assertEqual(c.post(f"/api/v1/maintenance/{pid}/decision",headers=viewer,json={"state":"approved"}).status_code,403)
            self.assertFalse(c.post(f"/api/v1/maintenance/{pid}/decision",headers=admin,json={"state":"approved"}).json()["physical_action"])
            self.assertFalse(c.post("/api/v1/twin/engine-test/scenario",headers=viewer,json={"load":1.2,"temperature_delta":5,"intervention":True}).json()["controls_equipment"])
            self.assertIn("engine-test",c.get("/api/v1/reports/fleet.csv",headers=viewer).text)
            with c.websocket_connect("/ws/live") as ws:
                ws.send_text(viewer["Authorization"].split()[1])
                self.assertEqual(ws.receive_json()[0]["id"],"engine-test")
if __name__=="__main__":unittest.main()
