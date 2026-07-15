# Problem Statement: A Wafer-Level Optical Built-In Self-Test Methodology for Silicon Photonic Transceivers

*Phase 1 deliverable — photonic-bist project*
*Draft v2.1 — July 2026 (light edits per PLAN v4.1: simulation-based
framing, monitor-path terminology, Appendix A pointer, proposed correlation
strategy)*

**The objective of this project is not to invent a new silicon photonic
device, but to develop a simulation-based evaluation of a wafer-level optical
test methodology — one that improves known-good-die screening, reduces test
power and fixture dependence, and can be evaluated line-by-line by
semiconductor test engineers.** This is a production test engineering project that uses silicon
photonics as the application domain.

## 1. The manufacturing problem

Today, a silicon photonic transceiver cannot be fully tested until most of
its value has already been added. The production flow looks like this:

```
Wafer fab → wafer sort (electrical only, partial optical)
         → dice → package die → attach laser → attach/align fiber
         → mount on test board → FULL OPTICAL TEST ← first complete screen
```

The first point at which the transmit and receive optical paths can be
completely exercised sits *after* laser attach and fiber alignment — commonly
the most expensive steps in the entire product. Every die that fails there
has already consumed them.

The goal state, standard in electrical IC manufacturing for decades, is:

```
Wafer fab → wafer probe → optical BIST → reject bad die
         → package ONLY known-good die → final test (correlation + escapes)
```

Two structural obstacles have kept photonics from this flow:

1. **Coupling light at wafer level is mechanically hard.** Fiber-to-wafer
   coupling needs sub-micron alignment per touchdown. Grating couplers made
   vertical probing practical but are narrowband (~50 nm) and
   polarization-dependent; automated wafer-level edge coupling now exists
   (~1.5 dB/facet, <5 s/die alignment) but still requires per-die optical
   alignment on expensive stations.
2. **Silicon does not emit light.** The transmit path cannot be exercised
   without a light source, so every existing test insertion needs either an
   external laser (fiber alignment again) or an attached laser (post-packaging
   again). Closing this gap is the central open question of this project.

## 2. Why PCB-level test is limiting

Testing through a package and PCB inserts the worst part of the channel
between instrument and device under test. At 200G PAM4 per lane (Nyquist
≈ 56 GHz), measured fixture behavior is unforgiving:

- **Trace loss:** measured insertion loss on emerging low-loss PCB materials
  averages ~1.4 dB/inch at 56 GHz against roadmap targets of ~1.1 dB/inch. A
  3-inch fixture route costs ~4 dB each way.
- **Uncorrectable discontinuities:** via stubs, BGA launches, and connectors
  create resonances and mode conversion that equalization cannot compensate —
  they close the eye in pattern-dependent ways. Budgets at this rate allow
  <1 dB per via with stub lengths under ~6 mils; test fixtures rarely receive
  that engineering per revision.
- **Crosstalk:** at 56 GHz, adjacent-lane coupling is often the binding
  design constraint — a multi-lane fixture must solve a production board's
  hardest problem, per fixture spin.
- **The power and guardband consequence:** every dB of fixture loss is paid
  in drive swing, equalization, or relaxed limits. Measuring through a lossy,
  resonant fixture forces a choice between test escapes (marginal dies pass)
  and yield loss (good dies fail), depending on where the guardband sits.

An on-chip test path — a tap from the modulator output routed through an
on-chip monitor path to a monitor photodetector — replaces inches of PCB with
millimeters of waveguide and micrometers of metal. Parasitics shrink by
orders of magnitude, required drive power drops correspondingly, and the
measurement reflects the device rather than the fixture. This is the
signal-integrity content behind the shorthand "lower power, lower
resistance, lower impedance."

## 3. The economics: known-good die and co-packaged optics

Let `Y_d` be photonic die yield and `C_pkg` the cost added after wafer sort
(substrate, laser attach, fiber attach, lid, burn-in). Without wafer-level
screening, packaging cost wasted per good shipped unit is
`C_pkg × (1 − Y_d) / Y_d`. Illustratively, at `Y_d = 85%` and `C_pkg = $40`,
every shipped unit carries ~$7 of packaging spent on dead dies; at 800G/1.6T
ramp volumes this is a seven-to-eight-figure annual line. *(Figures are
placeholders pending sourced estimates — see Open Items.)*

The classic multi-chip-module KGD result says screening can cost many times
the per-die test cost and still pay for itself, because packaging a failed
part wastes the whole module. A photonic module — PIC + DSP + laser + fiber —
is exactly this case. **Co-packaged optics makes the argument decisive:** an
unscreened photonic chiplet bonded beside a multi-thousand-dollar switch ASIC
is an unacceptable risk, which is why CPO roadmaps effectively mandate
wafer-level photonic KGD. Marvell's own 1.6T portfolio (Ara/Nova/Alaska DSPs,
the 8×200G PAM4 Silicon Photonics Light Engine, positioned as evolving toward
CPO) sits precisely on this trajectory.

## 4. Proposed test architecture (framework proposed; components evaluated)

This project **proposes** a DFT framework and **evaluates** the component
technologies inside it. The framework — an on-chip optical monitor path with
monitor photodetectors — is fixed; the light source technology is the
explicit subject of Appendix A (feasibility of an integrated optical test
source), and the introduction of this document deliberately does not
presuppose its outcome.

Framework elements (all with precedent in patents and literature):

- **Optical taps + monitor photodiodes** on the transmit path (in-line power
  monitoring; recent Ge-implanted Si photodiodes demonstrate low-loss,
  low-dark-current monitoring at O- and C-band).
- **Monitor path** routing transmit output to an on-chip monitor
  photodetector, via an optical switch or fixed tap ("connectionless" self-test, requiring no
  optical connection to the chip surface — patented concepts exist).
- **Calibration structures** (reference waveguides, test rings) for
  separating process variation from device failure.
- **Test light source — see Appendix A (feasibility of an integrated
  optical test source).** Candidates:
  micro-LED, plasmonic emitter, heterogeneously integrated III-V,
  germanium emitters, quantum-dot sources, plus the baseline of external
  laser via grating coupler. Evaluation criteria: CMOS/SiPh process
  compatibility, drive power, wavelength, modulation bandwidth, maturity,
  cost per die, and — critically for this project — *sufficiency for test*
  (a test source needs far less performance than a mission source; a noisy,
  slow, inefficient emitter may still be a perfectly good BIST stimulus).

## 5. Fault coverage: what the BIST can and cannot see

A test architecture is defined as much by its blind spots as its coverage.
Defect classes for a SiPh transceiver, partitioned by observability:

**Screenable at wafer via BIST (target of this project):**
- Waveguide defects (width variation, sidewall roughness, breaks) →
  monitor-path insertion-loss and spectral signature
- Modulator failures (dead phase shifter, shifted resonance, low extinction)
  → extinction ratio and bias-sweep signature
- Photodetector failures (low responsivity, high dark current) → DC tests
- Heater/tuning failures → resistance + thermal-shift tests
- Gross assembly-level shorts/opens → continuity

**Not observable at wafer level (permanent final-test scope):**
- Laser attach quality (doesn't exist yet at wafer sort)
- Fiber attach/alignment loss (ditto)
- Package-induced stress shifts, lid/thermal interface issues

This partition is the honest boundary of wafer-level test: the BIST goal is
not to eliminate final test but to ensure no die reaches laser attach with a
defect that was observable at wafer.

## 6. Proposed correlation strategy: from BIST reading to ship decision

A wafer-level measurement is only useful if it maps to a production
decision. The BIST path is deliberately *not* the mission path — the monitor
path measures the modulator through a tap, not through the customer's fiber —
so
the mapping must be built, not assumed. The correlation strategy is
first-class architecture in this project (a proposed correlation strategy —
no correlation data exists yet):

1. **Wafer-level BIST measurement** — the raw metric set (monitor-path
   power, extinction ratio, dark current, spectral peak position, ...).
2. **Package-level characterization** — the same dies measured post-package
   through the mission path, on a characterization sample.
3. **Correlation model** — per-metric mapping from BIST reading to final-test
   outcome, with confidence intervals; identifies which BIST metrics predict
   which final-test failures.
4. **Guardband derivation** — limits set from the correlation model's
   uncertainty, explicitly trading test escapes against overkill (good-die
   rejection).
5. **Production acceptance limits** — the deployed wafer-sort limits, plus
   the monitoring loop that re-derives them as the process drifts.

Phase 3's defect-sensitivity simulation is the first link in this chain: it
establishes that the BIST metrics respond measurably to realistic defects,
which is the precondition for any correlation model. Phase 4's test plan
implements the chain as procedure.

## 7. Target production test flow

```
Power-up & continuity
  → Photodiode dark current (DC)
  → Heater resistance / tuning check (DC)
  → Internal test source enable
  → Monitor-path optical power (per lane)
  → Modulator extinction ratio (bias sweep)
  → Receiver responsivity
  → High-speed eye opening / BER (as feasible at wafer)
  → Apply production acceptance limits (per §6)
  → PASS → known-good die → package
  → FAIL → binned by failing metric → yield learning
```

Each line item receives a full procedure, limits, and time budget in the
Phase 4 test plan. Test time per die and prober throughput are explicit
deliverables — the governing question is not "does this measurement work?"
but "does it work a million times a month?"

## 8. Project scope and success criteria

1. **Quantified cost model** comparing test-at-wafer vs. test-after-package
   for a representative 1.6T-class transceiver, with sensitivity to `Y_d`
   and `C_pkg`.
2. **Light source feasibility survey** (Appendix A) evaluating candidate
   optical-stimulus approaches against the criteria in §4 — including the
   "sufficient for test" relaxation.
3. **Simulated monitor-path structure** (Phase 3) demonstrating defect
   observability: fabrication-realistic perturbations must produce
   measurable signatures in the BIST metrics (first link of the §6 chain).
4. **Production test plan** (Phase 4, the centerpiece): procedures, limits,
   test time per die, probe flow, and the full §6 proposed correlation
   strategy — specific enough for a production test engineer to critique
   line items.

## References

1. imec / Photonics Online, "Developing Silicon Photonics Technologies With a
   Wafer-Level Test Station."
   https://www.photonicsonline.com/doc/developing-silicon-photonics-technologies-with-a-wafer-level-test-station-0001
2. FormFactor, "Redefining Wafer Test: Fully Automated Edge Coupling for
   Silicon Photonics" (2025).
   https://www.formfactor.com/blog/2025/redefining-wafer-test-fully-automated-edge-coupling-for-silicon-photonics/
3. Signal Integrity Journal, "Next-Generation PCB Loss Analysis."
   https://www.signalintegrityjournal.com/articles/3159-next-generation-pcb-loss-analysis
4. DesignCon 2022, "224Gbps-PAM4 End-to-End Channel Solutions."
   https://www.signalintegrityjournal.com/ext/resources/2022/06/08/224G_PAM4_End-to-End_Channel_Solutions_Jiang.pdf
5. NextPCB, "224G PCB Design: Next Frontier for AI Data Center Interconnects."
   https://www.nextpcb.com/blog/224g-pcb-design-ai-data-center
6. Marvell newsroom — 1.6T optical DSP platform and Silicon Photonics Light
   Engine.
   https://www.marvell.com/company/newsroom/marvell-1-6t-optical-dsp-ai-data-center-connectivity.html
7. US Patents 9,941,957 / 10,225,004 (connectionless optical transceiver
   BIST); 9,960,888 / 10,348,459 (optoelectronic BIST for SiPh transceivers).
8. SPIE News, "New photodiode design solves key challenge in on-chip light
   monitoring."
   https://spie.org/news/new-photodiode-design-solves-key-challenge-in-on-chip-light-monitoring
9. Micron KGD patents (e.g., US 6,828,812) — classic MCM known-good-die cost
   model.

## Open items

- §3 cost figures are illustrative placeholders; replace with sourced
  estimates (OFC papers, Yole/LightCounting) or convert to a parameterized
  sensitivity table.
- Worked dB link budget (instrument → fixture → DUT → return) would
  strengthen §2.
- Figures to produce in Phase 3/5: current-vs-target flow (§1), PCB path vs.
  on-chip monitor path with loss annotations (§2), BIST block diagram (§4),
  correlation chain (§6).
- Ask the Marvell contact: typical post-wafer-sort packaging cost fraction
  for photonic modules, and whether his team's wafer↔final correlation is
  per-metric or composite.
