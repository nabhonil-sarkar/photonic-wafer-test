# Simulation-Based Evaluation of a Wafer-Level Optical Test Method for Silicon-Photonic Dies

A production test engineering case study, using silicon photonics as the
application domain. It builds a dimensionally-correct behavioral Monte
Carlo model of a simplified silicon-photonic optical path (external laser →
coupler → splitter → reference photodetector ∥ MZM → test waveguide →
monitor photodetector), wraps a virtual wafer-sort test program around it —
dark-current test, reference-validity check, monitor-power test, bias
sweep — and evaluates the program the way a test engineer would have to:
limits derived from good-die calibration populations only, every reported
number computed on held-out populations, per-fault coverage at a declared
good-die overkill rate. **Everything here is simulation; no hardware was
built, no production readiness is claimed, and all fault severities are
labeled scenario assumptions.**

**The central question:** under explicitly defined process variation and
measurement uncertainty, what fault coverage can an on-chip optical monitor
architecture achieve at a specified good-die overkill rate — and how much
does reference normalization (Architecture B: the dark-corrected
monitor/reference photocurrent ratio) improve on the raw monitor
photocurrent (Architecture A)?

## Headline results (held-out populations; details and caveats in the report)

| Result | Where |
|---|---|
| At equal *achieved* overkill (~0.5%), reference normalization cuts escapes for a +1.5 dB waveguide fault from **46% → 7%**, and for a −20% responsivity fault from **76% → 39%** | `sim/guardband_sensitivity.ipynb` |
| Normalization also makes limits easier to **set**: across replicate calibrations, Architecture B's achieved-overkill band is far tighter than A's at every calibration size | `sim/guardband_sensitivity.ipynb`, `sim/program_overkill_check.ipynb` |
| Waveguide-loss and responsivity faults are **detectable but not diagnosable** — one composite bin, honestly reported; nothing in the architecture separates them | `sim/full_coverage.ipynb` |
| Test-limit precision follows calibration **wafer/run count, not die count** — the guardband problem, quantified (with whole-wafer kill events as its evaluation-side twin) | `sim/guardband_sensitivity.ipynb`, `sim/production_mix.ipynb` |
| Normalization hides common-mode process excursions from the pass/fail record even while making the *correct* per-die decisions; the fix is SPC on the reference current itself | `sim/wafer_maps.ipynb` |

![A-vs-B comparison](sim/figures/ab_comparison_vertical_slice.png)

## Reading order

1. **[report/report.md](report/report.md)** — the full study (~13 pages):
   problem, model, methodology, results, proposed correlation strategy,
   limitations. Self-contained.
2. **[report/appendix-light-sources.md](report/appendix-light-sources.md)**
   — "why not put the test source on-chip?" — a survey-depth feasibility
   pass over five candidate approaches, ending in a decision rule.
3. **[notes/findings.md](notes/findings.md)** — the fourteen named
   findings, each tied to the notebook that produced it.
4. **[docs/assumptions.md](docs/assumptions.md)** — every model parameter,
   either literature-cited or explicitly tagged "(scenario assumption)".
5. **[docs/problem-statement.md](docs/problem-statement.md)** — the
   manufacturing and economics motivation in depth.

## Repository layout

```
├── PLAN.md                     # execution plan (frozen v4.1) + session status log
├── docs/                       # problem statement, model assumptions
├── report/                     # report + Appendix A
├── sim/
│   ├── bist_model.py           # THE model: importable, seed-disciplined
│   ├── nominal_model_demo.ipynb        # weeks 2–3: nominal device, link budget
│   ├── vertical_slice.ipynb            # weeks 4–5: minimum complete A-vs-B study
│   ├── full_coverage.ipynb             # coverage matrix + ROC per metric
│   ├── guardband_sensitivity.ipynb     # escape-vs-overkill + calibration-size study
│   ├── wafer_maps.ipynb                # spatial model: bin maps, edge overkill, excursion
│   ├── production_mix.ipynb            # assumed-prevalence scenarios
│   ├── program_overkill_check.ipynb    # replicate-calibration diagnosis
│   ├── figures/                # all figures referenced by the report
│   └── results/                # coverage_matrix.csv
├── layout/                     # frozen (no layout work in scope)
├── notes/                      # findings + research notes
└── requirements.txt
```

## Reproducing everything

Python 3.12, plain scientific Python only (numpy/scipy/matplotlib/pandas,
pinned in `requirements.txt`):

```
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python sim/bist_model.py        # nominal self-test (asserts the link budget)
```

Every notebook runs top-to-bottom with fixed seeds; calibration and
evaluation populations use different seeds by construction (the population
generator refuses to run without an explicit seed), and limit-derivation
functions accept good-die calibration data only. Results in the report are
bit-reproducible from the committed seeds.

## Honest scope

Simulated findings are conditional on the assumed variation model —
`report/report.md` §10 lists which conclusions depend on which assumptions.
The A-over-B *ordering* is robust; the specific percentages are
scenario-conditional. The proposed wafer↔final-test correlation strategy is
a proposal (no correlation data exists). The integrated-light-source
question is surveyed, not solved — the methodology is source-agnostic by
design.

*Project status: complete (8-week part-time plan, July 2026). The status
log at the bottom of [PLAN.md](PLAN.md) is the full session-by-session
history.*
