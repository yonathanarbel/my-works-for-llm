"""Canonical work records shared by the website, GitHub mirror and dataset export."""
import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE = "https://works.battleoftheforms.com/papers/"

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

WORKS = {row["paper_id"]: row for row in read(ROOT / "catalogue/works.json")}
PERSON = read(ROOT / "catalogue/person.json")

def canonical_url(row):
    return BASE + row["slug"] + "/"

def check(publications=None):
    rows = read(ROOT / "catalogue/works.json")
    slugs = {r["slug"] for r in rows}
    if len(WORKS) != len(rows) or len(slugs) != len(rows):
        raise ValueError("Duplicate paper identifier or URL")
    for row in rows:
        if not re.fullmatch(r"[a-z0-9-]+", row["slug"]) or not row["authors"] or not row["citation"]:
            raise ValueError(f"Incomplete citation for {row['paper_id']}")
        if row.get("version_of") and row["version_of"] not in WORKS:
            raise ValueError(f"Unresolved version for {row['paper_id']}")
    missing = {p.name for p in (ROOT / "papers").iterdir() if p.is_dir()} - set(WORKS)
    if missing:
        raise ValueError(f"Source folders missing from catalogue: {sorted(missing)}")
    if publications is None:
        return
    excluded = set(read(ROOT / "catalogue/scope.json")["excluded_publications"])
    active = {r["slug"]:r for r in rows if not r.get("version_of")}
    by_id = {p["id"]:p for p in publications}
    diff = set(by_id) ^ (set(active) | excluded)
    if diff:
        raise ValueError(f"Catalogue membership differs: {sorted(diff)}")
    for slug, row in active.items():
        pub = by_id[slug]
        year = row["publication_year"] or row["expected_year"] or row["preprint_year"]
        for key, expected in (("title",row["title"]),("year",year),("status",row["status"]),("venue",row["venue"]),("citation",row["citation"])):
            if pub.get(key) != expected:
                raise ValueError(f"{slug}: {key} differs between website and corpus")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publications",type=Path,help="Compare against the homepage publications.json")
    parser.add_argument("--live",action="store_true",help="Compare against the public homepage bibliography")
    args = parser.parse_args()
    if args.live:
        from urllib.request import Request, urlopen
        with urlopen(Request("https://yonathanarbel.com/data/publications.json",headers={"User-Agent":"Mozilla/5.0"}),timeout=30) as response:
            publications = json.load(response)
    else:
        publications = read(args.publications) if args.publications else None
    check(publications)
    print(f"Validated {len(WORKS)} work and version records.")
