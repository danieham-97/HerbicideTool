# Herbicide Product Explorer

A searchable catalog of EPA-registered herbicide products with HRAC mode-of-action groups, plus printable **reference labels** and **reports**. Modeled on [whats-on-your-seed-v2](https://github.com/bzbradford/whats-on-your-seed-v2): a Python data pipeline writes static JSON, a static site reads it, and a weekly GitHub Action keeps it fresh. No server, no database.

> **The data in `public/data/` is currently SAMPLE DATA** (fictional products, built from `pipeline/fixtures`). The app shows a banner while `meta.sample` is true. Run the live pipeline to load real EPA records.

## Quick start

```bash
pip install openpyxl pytest
python pipeline/build_data.py --source live      # EPA PPIS + HRAC -> public/data/*.json
python -m http.server -d public 8000             # open http://localhost:8000
python pipeline/build_data.py --source fixtures  # (re)build the sample data instead
python -m pytest pipeline/tests                  # pipeline tests
python tests/e2e.py                              # browser tests (needs playwright + Chrome, app served on :8765)
```

## Data sources

| Source | Used for |
|---|---|
| [EPA PPIS](https://www.epa.gov/pesticides/PPISdata) FIFRA Section 3 tables | products, registrants, active ingredients and %, CAS, status, RUP, formulation, toxicity, use sites, pests |
| [HRAC Global MoA master list](https://hracglobal.com/tools/2024-hrac-global-herbicide-moa-classification) | mode-of-action group for each active ingredient |
| [EPA PPLS](https://ordspub.epa.gov/ords/pesticides/f?p=PPLS:1) | each product links to its official label record; labels are never copied |

Products are filtered to the "Herbicide" pesticide type. Active ingredients are matched to HRAC by normalized name (salts and esters stripped, so "Glyphosate isopropylamine salt" matches "Glyphosate"). Anything unmatched is listed on the *Sources & about* page.

## What users can do

- **Products:** search by name, EPA Reg. No., ingredient, CAS, company or pest; filter by status, HRAC group, company, use site, RUP; CSV export; shareable URLs.
- **Labels:** 4×6 or letter-width printable reference labels (name, reg. no., ingredients, HRAC group, RUP/tox, plus your own lot, size, storage notes).
- **Reports:** product comparison (up to 4), MoA rotation report (flags repeated groups, lets you add timing notes), and product summary. Print/save as PDF, or CSV.

Reference labels and reports are marked as **not EPA-accepted labeling**. Do not remove that wording.

## Pipeline safeguards

`pipeline/build_data.py` exits non-zero, and so publishes nothing, if a required column is missing, a table is empty, no herbicide type is found, or the result is implausibly small (`min_products`, `min_hrac_actives` in `pipeline/scope.json`). The workflow only commits when the catalog actually changes.

## Known limits and next steps

- **Not yet run against live EPA/HRAC files.** The pipeline follows EPA's published PPIS data dictionary and is tested on fixtures and a mock server. The first live run may need small adjustments (file names inside the zips, delimiter, column names). Failures are loud and name the missing column or the links it found.
- PPIS files are updated weekly (Mondays); the workflow runs Tuesdays.
- Label links go to the PPLS record rather than straight to a PDF (the PDF URL needs a stamped date). A later step could call the PPLS API to resolve direct PDF links.
- State registration is **not** covered. Federal registration does not mean a product is legal in your state.
- Possible additions: resistance cases from the International Herbicide-Resistant Weed Database, EPA Endangered Species Act mitigation info (Bulletins Live! Two), state registration lookups.

## Layout

```
pipeline/   build_data.py, scope.json, fixtures/, tests/
public/     index.html, app.js, styles.css, data/*.json   (deployed to GitHub Pages)
tests/      e2e.py (Playwright)
.github/workflows/data-update.yml
```
