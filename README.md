# CareMatch

CareMatch is a browser-only prototype for a shelter-run sponsor match. A donor can choose a documented care campaign and see the gift, match and shelter total before simulating a donation. No accounts, personal donor details or payments are collected. No PetFinder.my production service is accessed, and all displayed shelters, campaigns and sums are fictional.

## Run the demo

Open `index.html` in a browser, or serve repository root with `python -m http.server 8000`. The site bundles readable HTML, CSS, JavaScript, original SVG artwork and a small fitted model. It needs no server inference, package registry, JavaScript CDN or runtime model downloads.

## Reproduce the evidence

```sh
python -m pip install numpy
OPENBLAS_NUM_THREADS=1 python train.py --download
node core.test.js
```

`train.py` downloads the City's public CSVs when they are not already in `data/`, writes `build/report.json`, and exports a fresh `build/model.js`. Use `cp build/model.js model.js` to update the browser artifact. `CareMatch-analysis.ipynb` reproduces the workflow and explains the report. There is no raw data in this repository. Public ingestion plus model training uses IDs only to match stays and prevent leakage; the deployed model retains no identifiers, locations, free text, filenames or training rows. The original exports are from the [intake archive](https://data.austintexas.gov/Health-and-Community-Services/Austin-Animal-Center-Intakes-10-01-2013-to-05-05-2/wter-evkm) and the [outcome archive](https://data.austintexas.gov/Health-and-Community-Services/Austin-Animal-Center-Outcomes-10-01-2013-to-05-05-/9t4d-g238) of the City of Austin, Texas. Both datasets carry the Public Domain marker in the City's portal metadata. The report records input hashes.

### What was measured

Prediction target: recorded shelter stay extends past day 30, measured from intake to the first unambiguous recorded exit. All verified exit types count, including transfer, return to owner, and adoption; these are not interchangeable welfare events. Stays with no confirmed exit before the following intake or the cutoff, intake dates near archival close, and ambiguous event pairs are excluded. This is an observed-outcomes analysis, not a survival estimate over unverified stays. The 2017–2022 training set excludes animal IDs present in the 2023 validation or 2024–early 2025 test cohorts. The 2023 validation set is also purged of repeat test animals. No post-intake features are used. Intake species, age bucket, care condition and route are the only inputs.

The held-out model has AUROC 0.565 versus 0.557 for the simple species-and-age baseline. Its top quintile has 35.4% >30-day stays, vs 34.4% for the simple baseline and 26.8% overall. Probability error (Brier score) is 0.1973 vs 0.1967; the animal-cluster bootstrap interval for the difference includes zero. The model works better for cats (AUROC 0.621) than dogs (0.526). The product therefore disables dog ordering, defaults model ordering off, and lets the user see every eligible campaign. For cats it only changes order within the same shelter-set need tier, never funds or eligibility. Exact probabilities are not displayed as predictions. This is single-shelter historical evidence, not Malaysian field validation, clinical triage, donor conversion, or proof of fundraising lift. A real pilot should predefine eligibility, compare opt-in ordering to a no-model control, and monitor measured lift and exposure by rescue, species and need before expanding.

### Safe money flow

A real sponsor would pre-fund a capped match and cover payment fees. A shelter would list verified care needs and receive donor gifts and earned sponsor matches directly via a suitable payment provider. This demo does neither. Its simulated ledger enforces per-gift, per-campaign, sponsor-pool and goal caps. A live trial would still need a server-side, idempotent ledger, signed payment confirmations, refund reversal, shelter verification, duplicate-account review, an appeal process, and local compliance checks. The browser's local ledger is intentionally not authoritative. Modeled revenue and operating costs are interactive assumptions, separate from observed model validation. Costs for legal setup and fraud investigation are not included.

AI assistance: Claude and DeepSeek reviewed a fictional design without receiving any restricted data or project credentials. This was qualitative design review, not model training or validation.
