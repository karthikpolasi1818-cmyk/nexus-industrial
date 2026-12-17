import argparse
import sqlite3
from pathlib import Path
from nexus.config import DB
def main():
    p=argparse.ArgumentParser();p.add_argument("destination",type=Path);a=p.parse_args()
    if not DB.exists():raise SystemExit("Database does not exist")
    if a.destination.exists():raise SystemExit("Destination exists; choose a new path")
    a.destination.parent.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(DB) as source,sqlite3.connect(a.destination) as dest:source.backup(dest)
    print(a.destination)
if __name__=="__main__":main()
