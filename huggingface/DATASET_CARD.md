---
language:
- en
license: other
size_categories:
- 1K<n<10K
task_categories:
- question-answering
configs:
- config_name: papers
  default: true
  data_files:
  - split: train
    path: data/papers.parquet
- config_name: propositions
  data_files:
  - split: train
    path: data/propositions.parquet
tags:
- legal
- contracts
- empirical-legal-studies
pretty_name: Yonathan Arbel Scholarship
---

# Yonathan Arbel Scholarship

The papers table records works by Yonathan Arbel and his coauthors, as well as reports listing him in a contributor role. The propositions table points to specific passages and reports the review status of each annotation. The [scholarship corpus](https://works.battleoftheforms.com/) hosts the paper pages and citation downloads.

## Use

```python
from datasets import load_dataset

papers = load_dataset("yonathanarbel/my-works-for-llm", "papers", split="train")
claims = load_dataset("yonathanarbel/my-works-for-llm", "propositions", split="train")
```

Join the tables on `paper_id`. Each paper record has an ordered byline, citation, status, source links, and separate years for publication, preprint, and expected publication. A null year means the corresponding date is unknown or inapplicable. The `version_of` field connects a separately catalogued earlier manuscript to its published work. The [scope register](https://github.com/yonathanarbel/my-works-for-llm/blob/main/catalogue/scope.json) documents exclusions.

Each proposition records its claim, page or section, the version consulted, the current work citation, and whether a human reviewed it. Changing the citation for the published work does not change the manuscript on which a page reference was based. Read the cited passage before using a claim. The split named `train` is a distribution convention. There is no held-out benchmark split.

## Rights and citation

Original bibliographic metadata is licensed CC BY 4.0. The repository licenses explicitly human-reviewed claim records on the same terms. Machine-drafted annotations carry their recorded review status and rights notice. Article text, quotations and PDFs remain subject to their source-specific terms. The two tables contain no manuscript full text or PDF payloads. [Repository license](https://github.com/yonathanarbel/my-works-for-llm/blob/main/LICENSE)

Cite an individual work using its `citation` field. The [corpus DOI](https://doi.org/10.5281/zenodo.18781457) identifies the collection. To rebuild both JSON Lines and Parquet from the source repository, install `pyarrow` and run `python export_scholarship_tables.py`.
