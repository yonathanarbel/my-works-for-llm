"""Build the public paper and proposition tables in JSON Lines and Parquet."""
import argparse
import json
from pathlib import Path

from scholarship_catalogue import ROOT, WORKS, canonical_url, check

def paper_rows():
    for paper_id, row in sorted(WORKS.items()):
        yield {
            "paper_id": paper_id, "canonical_url": canonical_url(row),
            **{k: row.get(k) for k in ("title", "authors", "type", "status", "venue", "publication_year", "preprint_year", "expected_year", "doi", "ssrn_id", "arxiv_id", "citation", "source_urls", "previous_titles", "version_of", "contribution")},
            "metadata_license": "CC-BY-4.0",
        }

def proposition_rows():
    seen = set()
    source = ROOT / "thick_descriptions.jsonl"
    with source.open(encoding="utf-8") as stream:
        for line in stream:
            record = json.loads(line)
            paper = WORKS[record["paper_id"]]
            key = record["proposition_id"]
            if key in seen:
                raise ValueError(f"Duplicate proposition: {key}")
            seen.add(key)
            yield {
                **{k: record[k] for k in ("proposition_id", "paper_id", "claim", "review_status", "human_reviewed", "source_type", "source_url", "printed_pages", "pdf_pages", "section")},
                "source_citation": record["citation"],
                "work_citation": paper["citation"],
                "canonical_url": canonical_url(paper) + "#proposition-" + key.removeprefix(record["paper_id"] + "-"),
                "annotation_rights": "CC-BY-4.0" if record["human_reviewed"] else "See repository LICENSE; no explicit license for this machine-drafted annotation",
            }

def build(destination):
    import pyarrow as pa
    import pyarrow.parquet as pq

    check()
    destination.mkdir(parents=True, exist_ok=True)
    for name, records in (("papers", paper_rows()), ("propositions", proposition_rows())):
        rows = list(records)
        if not rows:
            raise ValueError(f"Empty dataset configuration: {name}")
        table = pa.Table.from_pylist(rows)
        pq.write_table(table, destination / (name + ".parquet"), compression="zstd")
        with (destination / (name + ".jsonl")).open("w", encoding="utf-8", newline="\n") as output:
            for row in rows:
                output.write(json.dumps(row, ensure_ascii=False) + "\n")
        if pq.read_table(destination / (name + ".parquet")).to_pylist() != rows:
            raise ValueError(f"{name} did not round-trip through Parquet")
        print(f"{name}: {len(rows)} rows")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "huggingface/data")
    build(parser.parse_args().out)
