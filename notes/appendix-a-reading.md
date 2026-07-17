# Appendix A Reading List — Integrated Optical Test Source Survey

*Prepared in Claude chat, July 2026. Save as `notes/appendix-a-reading.md`.
Purpose: the "two evenings of reading" behind Appendix A. Organized by the
five rows of the candidate-approaches table. Read the starred (★) items
first — they carry most of the appendix. Remember the frame: "sufficient
for TEST" (low-speed, relative measurements OK), not "replace the mission
laser." And the counterpoint every row must face: can its output variation
be separated from DUT variation?*

---

## Row 1 — External calibrated laser (baseline)
No new reading needed — this is the main study's assumption set
(assumptions.md §9: calibrated bench source, run-level drift σ ≈ 0.1 dB,
per-touchdown coupling variation dominates). The appendix cites the main
study itself: the vertical slice quantifies exactly how much source/coupling
variation costs (Arch A) and how much a reference branch recovers (Arch B).

## Row 2 — Heterogeneously integrated III-V source (most credible integrated option)

★ 1. "Recent advances of heterogeneously integrated III–V laser on Si,"
   J. Semiconductors 40, 101304 (2019) — open access, the best single
   overview. Framing to extract: silicon's indirect bandgap makes on-chip
   lasing "the Mount Everest of Si photonics"; direct/adhesive bonding
   methods; DFB arrays, comb lasers, nanolasers.
   https://www.jos.ac.cn/article/doi/10.1088/1674-4926/40/10/101304
★ 2. Liang et al., "Recent Progress in Heterogeneous III-V-on-Silicon
   Photonic Integration," Light: Adv. Manufacturing 2:5 (2021) — HP Labs /
   Bowers lineage; positions bonding as a maturing commercial technology,
   15 years from science project to business.
   https://www.light-am.com/article/pdf/preview/LAM2020070018.pdf
3. Tang et al. review (UCL), "Integration of III-V lasers on Si for Si
   photonics" — heterogeneous vs. monolithic (QD-on-Si epitaxy) comparison;
   useful for the "maturity" column: bonded III-V is deployed, epitaxial QD
   is the research frontier.
   https://discovery.ucl.ac.uk/id/eprint/10081090/
Column takeaways: wavelength ✓ (native O/C-band); integration difficulty
HIGH (bonding, yield, thermal, III-V supply chain in a CMOS fab); BIST
suitability YES in principle — this is how mission lasers already get on
chip, so the test-source question becomes economic: does a *per-die* bonded
test laser cost less than the fiber alignment it eliminates? For most flows,
no — which is the honest "main concern" entry.

## Row 3 — Telecom-wavelength III-V micro-emitter ("micro-LED" row)

★ 4. Foxconn Research Institute / SemiVision, "Optical Interconnection by
   MicroLED (C2C)" (2025) — confirms the industry micro-LED interconnect
   concept is GaN-based (visible) with its own waveguide/imaging-fiber
   medium, NOT silicon waveguides. This is the citation for the appendix's
   key constraint sentence.
   https://tspasemiconductor.substack.com/p/foxconn-research-institutesiliconphotonic-8ee
5. (Context) Company to name-check: Avicena (GaN microLED "LightBundle"
   chip-to-chip links) — search their site/OFC papers for one citation if
   desired; they use imaging fiber bundles + Si CMOS PD arrays, again
   sidestepping Si waveguides.
Column takeaways: THE WAVELENGTH CONSTRAINT IS THE ROW. Display-type GaN
micro-LEDs emit 400–650 nm; silicon waveguides are opaque below ~1.1 µm, so
a stock micro-LED cannot drive a SiPh circuit — the engineer's "micro-LED"
suggestion only works as an O-band III-V emitter in micro-LED format
(InGaAs/InP micro-emitter), which inherits Row 2's integration problems at
smaller scale. Sufficiency relaxation: an LED's low power and broad spectrum
are acceptable for DC continuity/loss tests but its broad linewidth
interacts with wavelength-dependent components (GC spectra, MZM phase) —
a real confound to name. Suitable-for-BIST verdict: "possibly, as an O-band
micro-emitter; not as the display-industry device the name suggests."

## Row 4 — Plasmonically enhanced emitter (research-stage)

★ 6. "Plasmonic Nanolasers in On-Chip Light Sources: Prospects and
   Challenges," ACS Nano (2020/21) — the review to cite; focuses on exactly
   the questions that matter here: electrical pumping qualification, energy
   consumption, and the unmet goal of long-term room-temperature electrically
   pumped operation.
   https://pubs.acs.org/doi/10.1021/acsnano.0c07011
7. "Electrically pumped metallic and plasmonic nanolasers," Chin. Phys. B 27,
   114210 (2018) — open access; the loss physics in one place: even silver
   (best plasmonic metal) has significant ohmic loss at 1550 nm; tight
   confinement ⇒ short propagation/decay; high thresholds. Also introduces
   the nanoLED alternative: below-threshold plasmonic LEDs are more
   energy-efficient than nanolasers — relevant to the "sufficient for test"
   relaxation.
   https://cpb.iphy.ac.cn/article/2018/1962/cpb_27_11_114210.html
Column takeaways: mechanism not material (taxonomy note); loss/heating/
efficiency are structural, not engineering-detail problems; electrically
pumped room-temperature devices remain the open goal ⇒ maturity is the
binding constraint. Verdict: "possibly for low-speed detection, research-
stage." Also the terminology anchor: this row is why the report says
*plasmonic* — and the milestone email asks the engineer to confirm.

## Row 5 — Ge/GeSn or Si-compatible emitter (longer-term)

★ 8. Ellis et al., "Challenges for room temperature operation of electrically
   pumped GeSn lasers," Sci. Rep. 14, 10318 (2024) — open access, current,
   quantitative: ~93% of threshold current lost to defect-related
   recombination at 85 K; electrically pumped devices remain cryogenic.
   https://www.nature.com/articles/s41598-024-60686-3
9. "Monolithic Infrared Silicon Photonics: The Rise of (Si)GeSn
   Semiconductors" (arXiv perspective) — trajectory summary: optically
   pumped lasing approaching room temperature; first electrically pumped
   demo 2020, cryogenic; materials-quality hurdles.
   https://arxiv.org/pdf/2101.03245
Column takeaways: the only truly CMOS-monolithic route (the long-term
attraction), but emission is mid-IR-shifted (GeSn lases ~2.3–2.7 µm — note:
outside O-band, so wavelength suitability is genuinely "potentially
suitable" at best for standard SiPh test), electrically pumped operation is
cryogenic, efficiency is defect-limited. Verdict: longer-term candidate,
watch-list not roadmap.

---

## The two cross-cutting points to carry into the prose

1. **Sufficiency-for-test changes rankings but not the winner.** Relaxing
   power/bandwidth/linewidth requirements helps every integrated candidate,
   and most helps the LED-class devices (Rows 3–4 below-threshold devices).
   But no candidate escapes Row 2's economics or its own maturity gap today
   — which is why the decision-rule ending (conditions for the answer to
   change) is more honest than a ranking.
2. **Source-variation separability is the quantified link to the main
   study.** The vertical slice measured it: coupling/source variation cost
   Architecture A 25 points of F1 coverage that the reference branch
   recovered. Any integrated test source arrives with its own (worse,
   less-characterized) variation — so it needs its own reference/calibration
   structures, i.e., the Architecture B machinery is a prerequisite for the
   integrated source, not an alternative to it. This is the appendix's best
   sentence; it's yours from your own data.

## Suggested reading order (two evenings)

Evening 1: items 1, 2 (III-V bonding — the credible option), item 4 + the
micro-LED wavelength arithmetic (the engineer's suggestion, understood).
Evening 2: items 6, 7 (plasmonics — the terminology question), item 8
(GeSn), then draft the table yourself before letting any session touch it.
