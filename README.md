# Simulation-Based Evaluation of a Wafer-Level Optical Test Method for Silicon-Photonic Dies

A production test engineering case study that uses silicon photonics as the
application domain. It develops and evaluates — **in simulation only** — a
wafer-level test methodology for a simplified silicon-photonic optical path:
an on-chip monitor-path architecture (optical splitter → reference
photodetector on one branch, MZM → test waveguide → monitor photodetector on
the other).

**Central question:** under explicitly defined process variation and
measurement uncertainty, what fault coverage can an on-chip optical monitor
architecture achieve at a specified good-die overkill rate — and how much
does reference normalization improve it?

The central experiment compares two decision architectures on Monte Carlo
die populations:

- **Architecture A (unnormalized):** pass/fail from the monitor photocurrent
  alone.
- **Architecture B (reference-normalized):** pass/fail from the
  dark-corrected monitor/reference photocurrent ratio.

Each architecture derives its own test limit from a good-die calibration
population at the same target overkill rate (0.5%); escapes, overkill, and
per-fault coverage are reported on held-out evaluation populations that were
never used for limit-setting.

## Honest scope

This is a **simulation-based evaluation of a conceptual methodology** — not
a production-ready test program and not a fabricable transceiver design.
Fault severities are simulation scenarios, not measurements of any
commercial process. Reported findings are conditional on the assumed
distributions, and the write-up states which conclusions depend strongly on
them. The on-chip test-light-source question is investigated (survey depth)
in Appendix A but deliberately not "solved"; the methodology is
source-agnostic by design.

## Status

| Milestone | State |
|---|---|
| Week 1 — model definitions (`docs/assumptions.md`) | ✅ complete |
| Weeks 2–3 — nominal behavioral model (`sim/`) | next |
| Weeks 4–5 — vertical slice: A-vs-B comparison, F1/F4, sendable milestone | planned |
| Weeks 6–7 — full fault build, ROC, guardbands, wafer maps | planned |
| Week 8 — report + polish | planned |

## Repository layout

```
├── PLAN.md                     # execution baseline (v4.1, frozen) + status log
├── docs/
│   ├── problem-statement.md    # motivation and manufacturing context
│   └── assumptions.md          # Week 1: model parameters, distributions, fault definitions
├── report/                     # report + Appendix A (light-source feasibility survey)
├── sim/                        # simulations: notebooks + importable module (numpy/scipy/matplotlib/pandas)
├── layout/                     # frozen — no further layout work planned
├── notes/                      # private research notes (incl. parameter literature research)
└── requirements.txt
```

## Setup

Python 3.12; plain scientific Python only.

```
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

All simulations use fixed seeds; calibration and evaluation populations use
different seeds by construction. See the Working Rules in `PLAN.md` for the
statistical discipline the code enforces.

## Reading order

1. [docs/problem-statement.md](docs/problem-statement.md) — why wafer-level
   optical test, and why the economics point at known-good die.
2. [docs/assumptions.md](docs/assumptions.md) — every model parameter,
   either literature-cited or explicitly tagged as a scenario assumption.
3. [PLAN.md](PLAN.md) — the frozen execution plan, terminology rules, and
   session status log.

*README drafted early for repo visitors; it will be revised with final
results in the week-8 polish pass.*
