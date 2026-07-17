# Appendix A — Feasibility of an Integrated Optical Test Source

> **DRAFT — awaiting author review.** Drafted from
> `notes/appendix-a-reading.md` (the author's source reading); reference
> numbers below match that file. The v3 report framing sentence was lost
> with the original repository and is NOT reproduced here — flagged for the
> author to restore or rewrite.
> Survey depth only, per plan: no band structures, no device simulation,
> no process or thermal modeling.

## The question, framed for test

The main study assumes an external calibrated laser coupled per touchdown —
the industry-standard stimulus and the study's baseline. The obvious
question is why the test light source shouldn't live on the die and
eliminate per-die optical alignment entirely. This appendix surveys the
candidate approaches at the only standard that matters here: **"sufficient
for test."** A test source does not need to replace the mission laser; it
needs enough stable, detectable optical power to exercise the monitor path
during low-speed wafer test. Relative, slow, and noisy-but-characterized
is acceptable; that relaxation is what keeps several rows of the table
alive.

But there is a counterpoint every candidate must face, and the main study
quantified it: **a test source fails if its own variation cannot be
separated from device-under-test variation.** In the vertical slice,
source/coupling variation cost the unnormalized architecture 25 points of
F1 coverage (67% → 92% when the reference branch cancelled it), and the
trade-off curves put the same effect at 46% → 7% escapes at equal achieved
overkill. An integrated source arrives with its *own* — less characterized
— power variation, on top of process variation in the source device
itself. It therefore needs its own reference/calibration structures:
**the Architecture B machinery is a prerequisite for an integrated source,
not an alternative to it.**

## Candidate optical-stimulus approaches

*Taxonomy caveat: these five rows are not category-equivalent — one is a
system architecture (external laser), one an integration method (bonded
III-V), one a device format (micro-emitter), one a physical mechanism
(plasmonic enhancement), one a material family (Ge/GeSn). They are
compared anyway because they are the five answers actually offered to
"what could the test source be?"*

| Approach | Wavelength (O-band) | Maturity | Sufficient for test? | Main concern |
|---|---|---|---|---|
| **External calibrated laser** via grating coupler (baseline) | ✓ native | production standard | yes — today's answer | per-die alignment time and cost; coupling variation (quantified in the main study) |
| **Heterogeneously integrated III-V laser** (bonded) [Refs 1–3] | ✓ native | commercially deployed for *mission* lasers | yes in principle | economics: a per-die bonded test laser must cost less than the fiber alignment it eliminates — for most flows it does not; III-V supply chain in a CMOS fab |
| **Telecom-wavelength III-V micro-emitter** (the "micro-LED" row) [Refs 4–5] | only as InP/InGaAs O-band device | GaN micro-LED links emerging; O-band micro-emitter format immature | possibly, for DC loss/continuity tests | display-type GaN micro-LEDs emit visible light (400–650 nm) and silicon waveguides are opaque below ~1.1 µm — a stock micro-LED cannot drive a SiPh circuit; an O-band micro-emitter inherits Row 2's integration problems at smaller scale; broad linewidth confounds wavelength-dependent components (GC spectrum, MZM phase) |
| **Plasmonically enhanced emitter** [Refs 6–7] | ✓ demonstrated at telecom wavelengths | research-stage | possibly, for low-speed detection — the below-threshold **nanoLED** variant is more energy-efficient than the nanolaser and fits the sufficiency relaxation best | ohmic loss and heating are structural (even silver is lossy at telecom wavelengths); long-term room-temperature *electrically pumped* operation remains the unmet goal |
| **Ge/GeSn or Si-compatible emitter** [Refs 8–9] | ✗ — GeSn lases mid-IR (~2.3–2.7 µm), outside O-band; "potentially suitable" at best for standard SiPh test | longer-term research; electrically pumped operation still cryogenic (~93% of threshold current lost to defect recombination at 85 K) | not yet | the only truly CMOS-monolithic route — which is the attraction — but wavelength, temperature, and defect-limited efficiency all bind today |

The micro-LED row keeps the engineer's original term visible on purpose:
the suggestion is not wrong, it is *underspecified* — it works only as an
O-band III-V micro-emitter, not as the display-industry device the name
suggests.

## Two cross-cutting observations

1. **The sufficiency-for-test relaxation changes rankings, not the
   winner.** Relaxing power, bandwidth, and linewidth requirements helps
   every integrated candidate — most of all the LED-class devices (the
   micro-emitter row, and the plasmonic row's below-threshold nanoLED).
   But no candidate escapes the bonded-III-V row's economics or its own
   maturity gap today.
2. **Source-variation separability is the quantified link to the main
   study** (numbers above): whichever source is integrated, the reference
   branch and its validity machinery come with it. This also means the
   main study's methodology is *source-agnostic by design* — it evaluates
   the measurement and decision architecture, which survives any future
   answer to the source question.

## Decision rule (not a winner)

The external calibrated laser remains the baseline. An integrated test
source becomes preferable if and only if, simultaneously: it delivers
sufficient coupled power for the monitor-path measurements; its variation
is distinguishable from DUT variation (reference structures in place and
demonstrated); its area and process cost are acceptable at per-die scale;
and it produces a net reduction in test cost including the alignment time
it removes. None of the surveyed approaches meets all four today. The
bonded III-V row is closest technically and blocked economically; the
plasmonic and GeSn rows are research-stage on the axis that matters most
(electrically pumped, room-temperature, reliable). The right posture for a
test methodology is the one taken in the main study: source-agnostic,
reference-normalized, ready for whichever row matures first.

## References

Numbering matches `notes/appendix-a-reading.md`, which carries titles and
URLs: [1] J. Semicond. 40, 101304 (2019); [2] Liang et al., Light: Adv.
Manufacturing 2:5 (2021); [3] Tang et al., UCL review; [4] Foxconn Research
Institute / SemiVision micro-LED C2C (2025); [5] Avicena LightBundle
(context); [6] ACS Nano plasmonic nanolaser review (2020/21); [7] Chin.
Phys. B 27, 114210 (2018); [8] Ellis et al., Sci. Rep. 14, 10318 (2024);
[9] arXiv:2101.03245 (SiGeSn perspective).
