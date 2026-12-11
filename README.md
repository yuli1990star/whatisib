# What is international business?

Code behind [whatisib.org](https://whatisib.org): an empirical map of
international business (IB) research, and a directory of IB scholars built
from the same data.

The project follows the approach of [whatisstrategy.org](https://whatisstrategy.org)
(Justin Frake): embed every paper's title and abstract, measure how close each
paper sits to an anchor journal, lay the papers out on a two-dimensional map,
and group them into topics. It differs in three ways:

- **Several anchors.** JIBS defines the IB pole and SMJ the strategy pole.
  Four general flagships of IB's parent disciplines (AER, Journal of Marketing,
  Journal of Finance, Journal of Applied Psychology) serve as reference poles.
  Every paper therefore gets a position between IB and each neighbouring field.
- **Open model.** Embeddings come from
  [BAAI/bge-base-en-v1.5](https://huggingface.co/BAAI/bge-base-en-v1.5)
  (MIT license), run locally, so the results can be reproduced without a paid API.
- **Scholar directory.** Authors with at least two IB papers, where a paper
  counts as IB if it appeared in an IB journal or if its content is close
  enough to JIBS, wherever it was published.

## Data

| Source | Used for | In this repository |
|---|---|---|
| [OpenAlex](https://openalex.org) (CC0) | papers, authors, affiliations, citations, most abstracts | no (fetched by the scripts) |
| Scopus export | abstracts missing from OpenAlex for some IB journals | no (licensed; never redistributed) |
| [Semantic Scholar](https://www.semanticscholar.org/product/api) | a few further abstracts | no |
| [ORCID](https://orcid.org) public API | checking affiliations | no |

Abstracts are used only to compute embeddings. The site shows titles,
authors, years, journals and DOI links, never abstracts or full text.

## Pipeline

```bash
pip install -r requirements.txt
export OPENALEX_API_KEY="..."        # free key from openalex.org

python src/00_resolve_sources.py     # journal names to OpenAlex source ids (check by hand)
python src/01_diagnose_coverage.py   # abstract coverage per journal
python src/02_fetch_works.py         # all articles, 1970 to present
python src/02b_fetch_pages.py        # page counts and paratext flags
python src/03_patch_abstracts.py     # fill missing abstracts (Scopus CSV, Semantic Scholar)
python src/04_build_corpus.py        # drop non-research items
python src/04b_exclusions.py         # comments, housekeeping items, duplicates, items from other journals
python src/05_embed.py               # embeddings, keyed by work id (resumable)
python src/06_authors.py             # author table
python src/07a_fetch_orcid.py        # ORCID employment records
python src/07b_verify_authors.py     # merge split profiles, check affiliations
python src/07c_fetch_openalex_authors.py
python src/07d_fetch_orcid_works.py  # ORCID works lists, to check profile merges
python src/07e_fetch_orcid_names.py  # ORCID names
python src/07f_crossref_name_order.py  # given and family name order from the publisher's record
python src/07g_latin_names.py        # Latin spelling for names OpenAlex prints in another script (Crossref, then OpenAlex)
python src/08_score.py               # anchor scores
python src/08b_calibrate.py          # diagnostics for the IB threshold
python src/08c_ib_vote.py            # nearest-neighbour IB vote
python src/09_map.py                 # UMAP layout, 50 topics, 10 areas
python src/09b_topic_details.py      # topic pages
python src/09c_place_new.py          # place papers added later on the existing map
python src/11_drift.py               # overlap with neighbouring fields
python src/12_robustness.py
python src/13_chapter_data.py
python src/14_events.py              # world events (matches reviewed by hand in data/event_review.json)
python src/15_fetch_external_refs.py # books and other works cited by at least 20 IB papers
python src/10_build_site.py          # static site into build/site
```

Journals and their roles are set in `config/journals.yaml`. Everything the
scripts download or compute goes into `data/`, which is excluded from version
control.

## License

Code: MIT (`LICENSE`). Site content and derived data: CC BY 4.0
(`LICENSE-content.md`).

## Citation

A Zenodo DOI will be added with the first release.
