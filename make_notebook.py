from pathlib import Path
import json
source=Path('train.py').read_text().split("if __name__=='__main__':",1)[0]
meta={'kernelspec': {'display_name':'Python 3','language':'python','name':'python3'}, 'language_info':{'name':'python','version':'3.10'}}
def md(s): return dict(cell_type='markdown',metadata={},source=s.splitlines(True))
def code(s): return dict(cell_type='code',metadata={},source=s.splitlines(True),execution_count=None,outputs=[])
p=Path('CareMatch-analysis.ipynb')
cells=[md('''# CareMatch: an advisory signal for shelter stays

CareMatch is a simulated sponsor-funded donation flow for shelter care. The model estimates a historical signal for stays lasting more than 30 days. It does not predict donations, medical urgency, adoption likelihood, or the effect of fundraising. The demo is browser-only and never takes money.

**Reproduce:** Kaggle Internet must be on for the first cell that fetches the two public City of Austin CSVs (~53 MB total). There are no signups, APIs requiring credentials, manual edits, or paid calls. If you have the official CSV exports from the two City archives, put them under `austin_data/` as `intakes.csv` and `outcomes.csv` and rerun. This notebook does not call PetFinder.my, display raw rows, or write addresses or pet/owner names to any output. City portal IDs: `wter-evkm` and `9t4d-g238`; the downloads are marked public domain and the results include their hashes.

**Sources:** [Austin Animal Center Intakes](https://data.austintexas.gov/Health-and-Community-Services/Austin-Animal-Center-Intakes-10-01-2013-to-05-05-2/wter-evkm) and [Outcomes](https://data.austintexas.gov/Health-and-Community-Services/Austin-Animal-Center-Outcomes-10-01-2013-to-05-05-/9t4d-g238), both historically archived 2013–2025.
'''),md('''## Cohort, model and holdout

Link each intake to the first unambiguous recorded exit before the next known intake. Any verified exit ends the shelter episode, regardless of destination. We exclude no confirmed exits, ambiguous timings, intakes without 30 days of administrative follow-up, public-assist and euthanasia-request intake categories, species other than cat/dog, and pre-2017 episodes. This may bias the sample if undocumented exits are systematically different. No inference about unverified stays is possible. Each outcome is based on the difference in Austin local calendar dates.

Use only species, coarse age, recorded care condition and intake route, as known at arrival. No owner or adopter details, location, breed, text, gender, cost, care progression or exit data enter features. Training: 2017 through 2022; tuning: 2023; held-out test: Jan 2024 to early Apr 2025. Remove any animal in a later split from the earlier splits to avoid repeat-animal leakage. Compare a global historical rate, an age × species table with shrinkage, and L2 logistic regression with species interactions. Select complexity only on validation Brier score. The test set is used for retrospective evaluation and the conservative dog-display safeguard, not coefficient tuning.
'''),code(source),code('''import os, tempfile
import shutil
os.environ['OPENBLAS_NUM_THREADS'] = '1'
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    local = Path('austin_data')
    for name in SOURCES:
        path = local / f'{name}.csv'
        if path.exists(): shutil.copy(path, tmp / f'{name}.csv')
    report = run(tmp, Path('carematch_output'), download=True)
print('Stays:', {k: report[k] for k in ('train','validation','test')})
print('Selected model:', report['deployed'], '| validation penalty:', report['selected_penalty'])
print('Disposition audit:', report['audit'])
print('Source checksums:', report['sha256'])
'''),code('''print(f"{'Model':16s} {'AUROC':>8s} {'Brier':>8s} {'Top 20%':>9s} {'AP':>8s}")
for name, m in report['test_metrics'].items():
    print(f"{name:16s} {m['auroc']:8.3f} {m['brier']:8.4f} {m['top20_rate']:9.1%} {m['average_precision']:8.3f}")
print('Logistic minus species/age Brier, 95% cluster bootstrap interval:', report['logistic_minus_species_age_brier_interval'])
for name, m in report['groups'].items():
    print(f"{name:16s} n={m['n']:5,d} AUC {m['auroc']:.3f}  mean score {m['mean_score']:.1%} vs actual {m['prevalence']:.1%}")
print('Calibration bins:', report['calibration'])
'''),md('''## Decision and limitations

The top fifth of model rankings contained 35.4% longer stays; the species/age baseline reached 34.4%, and 26.8% of the whole held-out cohort stayed more than 30 days. The model ranks a little better overall but our point estimate of Brier score is worse than the simple baseline. The bootstrap interval crosses zero; probability calibration and error vary by group. Cats score 0.621 AUROC and dogs 0.526. The demo therefore does not use dog scores for ordering and never uses any score for eligibility, funding allocation or clinical priority. It shows no individual model probability as an estimate of a real animal's future. Optional ordering only reorders cats within a manually set priority tier. Recalibrate and run a controlled pilot on target shelters; neither expected giving rate nor match lift can be validated with these records.

## Unit economics scenario

Every number below is a scenario assumption. For 1,000 active users, at 3% giving and RM 25 per giver, donors give RM 750. A RM 600 sponsor cap means shelters receive RM 1,350 in total. Sponsor-paid payment fees of 3% plus RM 1 per gift add RM 52.50, and RM 100 is included for staff review; total sponsor bill is RM 752.50. Static free-tier hosting and browser inference are RM 0 at demo traffic. Real payment fees, review effort, refunds, conversion and ongoing capacity require validation. No current payment provider is implied.
''')]
p.write_text(json.dumps(dict(cells=cells,metadata=meta,nbformat=4,nbformat_minor=4),indent=1)+'\n')
