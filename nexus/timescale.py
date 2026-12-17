"""Optional analytics warehouse mirror. SQLite is still the transactional source of truth."""
import json
import os
import psycopg
from .db import connect
from .config import ROOT
def main():
    with psycopg.connect(host=os.getenv("NEXUS_TS_HOST","127.0.0.1"),
                          port=int(os.getenv("NEXUS_TS_PORT","5434")),dbname="nexus",user="nexus",
                          password=os.environ.get("NEXUS_TS_PASSWORD") or os.environ["NEXUS_ADMIN_PASSWORD"]) as pg:
        with pg.cursor() as cur:
            cur.execute((ROOT/"infra/timescale.sql").read_text())
        with connect() as source,pg.cursor() as cur:
            for row in source.execute("SELECT * FROM equipment"):
                cur.execute("INSERT INTO equipment_dimension VALUES(%s,%s,%s,%s) ON CONFLICT(equipment_id) DO UPDATE SET label=EXCLUDED.label,criticality=EXCLUDED.criticality",
                            (row["id"],row["label"],row["source"],row["criticality"]))
            rows=source.execute("SELECT * FROM telemetry")
            count=0
            for row in rows:
                signals=json.loads(row["signals"])
                cur.executemany("INSERT INTO sensor_samples VALUES(%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
                    [(row["observed_at"],row["equipment_id"],row["event_id"],row["cycle"],name,value) for name,value in signals.items()])
                count+=1
        pg.commit()
    print(f"Mirrored {count} source telemetry rows (idempotent)")
if __name__=="__main__":main()
