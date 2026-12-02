# /// script
# requires-python = ">=3.10"
# dependencies = ["huggingface-hub>=0.30,<2"]
# ///
"""Sync the released scholarship tables. Run with uv run --script sync_hf_tables.py."""
import argparse
from getpass import getpass
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import sys
from urllib.request import Request, urlopen

REPO = "yonathanarbel/my-works-for-llm"
FILES = {"README.md": "huggingface/DATASET_CARD.md", "LICENSE": "LICENSE"}
for table in ("papers", "propositions"):
    for extension in ("jsonl", "parquet"):
        name = f"data/{table}.{extension}"
        FILES[name] = "huggingface/" + name


def download(url):
    with urlopen(Request(url, headers={"User-Agent": "Arbel-scholarship-sync"}), timeout=45) as response:
        return response.read()


def load_files():
    root = Path(__file__).resolve().parent
    if all((root / path).is_file() for path in FILES.values()):
        return {name: (root / path).read_bytes() for name, path in FILES.items()}
    head = json.loads(download(f"https://api.github.com/repos/{REPO}/commits/main"))["sha"]
    base = f"https://raw.githubusercontent.com/{REPO}/{head}/"
    return {name: download(base + path) for name, path in FILES.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Validate the release files without contacting the Hub.")
    args = parser.parse_args()
    files = load_files()
    ids = set()
    counts = {}
    for table, key in (("papers", "paper_id"), ("propositions", "proposition_id")):
        rows = [json.loads(line) for line in files[f"data/{table}.jsonl"].splitlines()]
        keys = {row[key] for row in rows}
        if not rows or len(keys) != len(rows):
            raise ValueError(f"Empty or duplicate identifiers in {table}")
        if table == "papers":
            ids = keys
        elif not all(row["paper_id"] in ids for row in rows):
            raise ValueError("Proposition references an unknown paper")
        data = files[f"data/{table}.parquet"]
        if data[:4] != b"PAR1" or data[-4:] != b"PAR1":
            raise ValueError(f"Invalid Parquet file for {table}")
        card = files["README.md"].decode()
        if f"config_name: {table}" not in card or f"path: data/{table}.parquet" not in card or "license: other" not in card:
            raise ValueError("Missing data-file or licensing declaration in dataset card")
        counts[table] = len(rows)
    print(", ".join(f"{n:,} {table}" for table,n in counts.items()), flush=True)
    if args.check:
        return
    from huggingface_hub import CommitOperationAdd, CommitOperationDelete, HfApi, get_token, hf_hub_download
    token = os.environ.get("HF_TOKEN") or get_token() or getpass("Hugging Face write token (hidden): ").strip()
    if not token:
        raise SystemExit("A write token for the dataset is required.")
    api = HfApi(token=token)
    info = api.dataset_info(REPO)
    existing = {f.rfilename for f in info.siblings}
    ops = [CommitOperationAdd(path_in_repo=name, path_or_fileobj=io.BytesIO(data)) for name,data in files.items()]
    if "arbel-corpus.jsonl" in existing:
        ops.append(CommitOperationDelete(path_in_repo="arbel-corpus.jsonl"))
    commit = api.create_commit(repo_id=REPO, repo_type="dataset", parent_commit=info.sha, operations=ops,
                               commit_message="Publish paper and proposition tables and their source-specific licensing")
    for name,data in files.items():
        path = hf_hub_download(REPO,name,repo_type="dataset",revision=commit.oid,token=token)
        if sha256(Path(path).read_bytes()).digest() != sha256(data).digest():
            raise RuntimeError(f"Published content differs for {name}")
    print(f"Verified Hub revision {commit.oid}: https://huggingface.co/datasets/{REPO}")


if __name__ == "__main__":
    main()
