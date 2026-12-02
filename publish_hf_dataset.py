#!/usr/bin/env python3
"""
Publish a snapshot of this corpus to the Hugging Face Hub (dataset repo).

Requires:
  pip install huggingface_hub
and either:
  set HF_TOKEN env var
or:
  pass --token
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from export_scholarship_tables import build
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="Publish the corpus to Hugging Face Hub (dataset).")
    parser.add_argument("--repo-id", required=True, help="HF dataset repo id, e.g. username/my-works-for-llm")
    parser.add_argument("--token", default=os.getenv("HF_TOKEN"), help="HF token (or set HF_TOKEN).")
    parser.add_argument("--private", action="store_true", help="Create/upload as a private dataset.")
    parser.add_argument(
        "--include",
        nargs="+",
        choices=["summary", "summary_zh", "one_pager", "study_pack", "paper"],
        default=None,
        help="Which content to export/upload.",
    )
    parser.add_argument("--workdir", default="dist/hf", help="Local staging directory (default: dist/hf).")
    args = parser.parse_args()

    if not args.token:
        raise SystemExit("Missing token. Pass --token or set HF_TOKEN.")

    try:
        from huggingface_hub import HfApi, upload_folder
    except ImportError as e:
        raise SystemExit("Missing dependency. Install with: pip install huggingface_hub") from e

    repo_root = Path(__file__).resolve().parent
    parent = (repo_root / args.workdir).resolve()
    parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=parent) as staging:
        stage = Path(staging)
        build(stage / "data")
        shutil.copyfile(repo_root / "huggingface/DATASET_CARD.md", stage / "README.md")
        shutil.copyfile(repo_root / "LICENSE", stage / "LICENSE")
        if args.include:
            subprocess.run([sys.executable, "export_llm_dataset.py", "--include", *args.include,
                            "--out-jsonl", str(stage / "arbel-corpus.jsonl")],
                           cwd=repo_root, check=True)
        api = HfApi(token=args.token)
        api.create_repo(repo_id=args.repo_id, repo_type="dataset", private=args.private, exist_ok=True)
        upload_folder(folder_path=str(stage), repo_id=args.repo_id, repo_type="dataset",
                      token=args.token, commit_message="Publish structured scholarship tables")

    print(f"Uploaded dataset snapshot to https://huggingface.co/datasets/{args.repo_id}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
