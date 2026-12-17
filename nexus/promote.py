"""Explicit local champion/challenger review and rollback; only trusted local artifacts."""
import argparse
import json
import shutil
from pathlib import Path
from .config import ARTIFACT
def main():
    p=argparse.ArgumentParser();p.add_argument("candidate",type=Path);p.add_argument("--approve",action="store_true");p.add_argument("--rollback",action="store_true");a=p.parse_args()
    src=a.candidate.resolve()
    if src==ARTIFACT.resolve():raise ValueError("Candidate must be different from champion")
    current=json.loads(ARTIFACT.with_suffix(".json").read_text()) if ARTIFACT.exists() else None
    report=json.loads(src.with_suffix(".json").read_text())
    if current and not a.rollback:
        if current["dataset"]!=report["dataset"]:raise ValueError("Different model domains")
        # The split seed is part of the evaluation protocol.
        if current["seed"]!=report["seed"] or current["training_data_sha256"]!=report["training_data_sha256"]:
            raise ValueError("Different holdout protocol")
        if report["holdout_rul"]["mae"]>current["holdout_rul"]["mae"] or report["holdout_failure"]["pr_auc"]<current["holdout_failure"]["pr_auc"]:
            raise ValueError("Candidate did not meet comparison gate")
    print("Candidate",report["version"],"metrics",report["holdout_rul"],report["holdout_failure"])
    if not a.approve:print("Dry run. Review evaluation before passing --approve.");return
    if current:
        backup=ARTIFACT.parent/("model-"+current["version"]+".joblib")
        shutil.copy2(ARTIFACT,backup);shutil.copy2(ARTIFACT.with_suffix(".json"),backup.with_suffix(".json"))
    tmp=ARTIFACT.with_suffix(".tmp");shutil.copy2(src,tmp);tmp.replace(ARTIFACT)
    shutil.copy2(src.with_suffix(".json"),ARTIFACT.with_suffix(".json"))
    print("Promoted local artifact. Restart API. Holdout is not a repeated tuning set.")
if __name__=="__main__":main()
