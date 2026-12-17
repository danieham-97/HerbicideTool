# Kentucky Herbicide Tool

Browse the University of Kentucky's 2027 AGR-6 postemergence corn efficacy table, search EPA herbicide registrations and compare products, and prepare a printable field mitigation worksheet for Kentucky.

The information architecture follows [What's on Your Seed? v2](https://bzbradford.github.io/whats-on-your-seed-v2/), developed by Danielle Hamilton and Ben Bradford. The herbicide tool adapts its product-to-ingredient model, explicit source dates, distributor identities, comparison workflow and scheduled snapshot publishing. The seed-treatment records are outside the herbicide catalog.

| Coverage | Source and update method |
|---|---|
| Corn efficacy | [University of Kentucky AGR-6](https://publications.mgcafe.uky.edu/agr-6), 2027 edition, printed p. 46. All 26 entries and 25 weed columns on this page. Additional crops and tables require transcription and verification against the guide. |
| Federal herbicides and Kentucky special local needs | [EPA PPIS](https://www.epa.gov/ingredients-used-pesticide-products/ppis-download-product-information-data), including active and cancelled Section 3 records, Kentucky Section 24(c) records, alternate names, distributor products, ingredient codes and percentages where supplied, company, product category, sites and pests. The production workflow refreshes from the EPA archives weekly. |
| Exact labels and federal product details | Links to [EPA PPLS](https://ordspub.epa.gov/ords/pesticides/f?p=PPLS:1) and the [EPA product and ingredient database directory](https://www.epa.gov/ingredients-used-pesticide-products/how-search-information-about-pesticide-ingredients-and-labels), including APPRIL. The same public APPRIL workbook used by What’s on Your Seed enriches the catalog with dated, exact-registration label file links. Approved label PDFs must be reviewed for applicability to an exact container and crop use. |
| Kentucky registration | [Kentucky Department of Agriculture](https://www.kyagr.com/consumer/product-registration.html) and [NPIRS Kentucky public search](https://www.npirs.org/state/state_menu.aspx?state=KY). Federal records alone do not establish statewide registration, and NPIRS's public search has coverage and access limits. |
| Kentucky PULA research and official bulletins | The scheduled build collects public Kentucky records from [EPA BLT's research API](https://www.epa.gov/endangered-species/advanced-resources-bulletins-live-two). Determine field overlap and obtain the official bulletin directly in [Bulletins Live! Two](https://www.epa.gov/endangered-species/bulletins-live-two-view-bulletins). |
| Buffer and runoff/erosion | Review the exact label, applicable official bulletin and [EPA Mitigation Menu](https://www.epa.gov/pesticides/mitigation-menu). Record method-specific values and their sources in the worksheet. [FESTF Lens](https://lens.festf.org/MitigationTracker/ActiveIngredient?id=3) is a research reference. |

The Kentucky field worksheet can check a GeoJSON field polygon against the live public EPA PULA research layer and match intersecting IDs to the dated Kentucky limitation snapshot by exact EPA registration and effective month. EPA receives the polygon when the user runs the check. The result is a research match, and users confirm applicable restrictions in the official bulletin. The worksheet displays dated label findings for Engenia (7969-507). Other products link to the exact EPA label listing while method-specific findings await review.

## Full guide and label references

The Full guide tab searches all 156 PDF pages and browses the guide contents by crop. The chapter ZIP preserves the original tables, herbicide entries, footnotes and copyright notice. Three ratings tables are also interactive and exportable to CSV. The original guide and each export credit Travis Legleiter and Marcelo Zimmer, University of Kentucky Cooperative Extension. The chapter PDFs are for educational or nonprofit use only.

Product results contain a downloadable and printable label reference sheet with the exact EPA registration, ingredients, warning fields and full label links. Engenia also includes the sourced drift and runoff findings. For other products, the reference sheet points to critical sections to confirm on the complete label. Use the full applicable label and EPA bulletin for application decisions.

## Use the tool

[Download the latest offline build](https://github.com/danieham-97/HerbicideTool/releases/latest/download/Kentucky-Herbicide-Tool-Offline.html) and open it in a browser. It contains the guide, the EPA product catalog and Kentucky PULA research records from the dated snapshot. Re-download to get the latest successful refresh. The official EPA map, bulletins and labels require an internet connection.

## Run locally

The hosted site and successful Actions runs provide an offline HTML download with the latest published snapshots embedded. Open `site/index.html` directly for the guide and worksheet. To serve the full catalog locally, run the commands below at the repository root. The downloaded JSON gzip can also be imported in the EPA products tab when using the offline HTML.

```sh
python3 scripts/refresh.py
python3 scripts/refresh_blt.py
gzip -n -f site/catalog.json
# Requires Poppler (pdftotext) and pypdf.
python3 scripts/build_guide.py
python3 scripts/offline.py
python3 -m http.server --bind 127.0.0.1 --directory site 8000
```

## GitHub Pages

Set the Pages publishing source to **GitHub Actions**. The workflow runs on pushes to `main`, weekly, and on manual dispatch. Each successful build publishes an offline GitHub Release, including while Pages is disabled. A failed source fetch or validation leaves the previous release and deployment available. If Pages publishes from the root of `main`, the root redirects to the app. In that mode the app reads the validated snapshots from the `epa-data` branch, which the workflow updates after a successful refresh.
