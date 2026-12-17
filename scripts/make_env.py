from pathlib import Path
from secrets import token_urlsafe
p=Path(".env")
if p.exists(): raise SystemExit("Existing .env preserved")
p.write_text(f"NEXUS_SECRET={token_urlsafe(48)}\nNEXUS_ADMIN_PASSWORD={token_urlsafe(18)}\nNEXUS_VIEWER_PASSWORD={token_urlsafe(18)}\nNEXUS_DB=data/nexus.sqlite\nNEXUS_ARTIFACT=artifacts/model.joblib\nNEXUS_ORIGIN=http://localhost:3000\n",encoding="utf-8")
print("Created .env; read your login password locally.")
