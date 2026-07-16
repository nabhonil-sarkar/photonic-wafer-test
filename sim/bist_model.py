"""Nominal behavioral model for the wafer-level optical monitor-path test study.

Implements the PLAN v4.1 measurement model with parameter values from
``docs/assumptions.md`` (v1.0). Weeks 2-3 built the nominal device; the
weeks 4-5 vertical slice adds hierarchical run/wafer/die variation sampling
(assumptions.md sections 7-8), F1/F4 fault injection (section 6), and
one-sided limit derivation at the declared target overkill (section 10).
Every stochastic term is drawn only where an explicit numpy Generator or
seed is supplied.

Discipline enforced here (PLAN Working Rules 5 and 6):

- Optical power (watts) and photocurrent (amperes) are distinct quantities;
  dark current and noise are ADDITIVE; transmissions are linear ratios T_x.
- dB <-> linear conversion happens only through the helper functions below.
- Population-generation functions REQUIRE an explicit seed argument, so
  calibration and evaluation populations cannot silently share one. The
  week-4 build adds hierarchical variation sampling inside
  ``generate_good_die_population``; its signature is fixed now.

Resolved 0.04 dB wrinkle: the section-3 transfer function's maximum is
``T_IL*(1+m)/2 = 0.99*T_IL`` (-4.04 dB), so the formula-exact budget is
-8.25 dBm / ~127.1 uA at the monitor PD. assumptions.md section 5 was
corrected accordingly on 2026-07-16 (user-approved); ``verify_nominal``
asserts the formula-exact values.

Units: optical power in WATTS, current in AMPERES, voltage in VOLTS
throughout. Convert for display only.
"""

from __future__ import annotations

from dataclasses import dataclass, fields as dataclass_fields, replace
import numpy as np
import pandas as pd

__all__ = [
    "db_to_linear", "linear_to_db", "dbm_to_watts", "watts_to_dbm",
    "m_from_static_er_db", "static_er_db_from_m",
    "DieParameters", "NOMINAL", "DEFAULT_BIAS_SWEEP",
    "I_REFERENCE_MIN", "BIN_REFERENCE_INVALID",
    "t_modulator", "peak_transmission",
    "p_monitor_pd", "p_reference_pd", "i_monitor", "i_reference",
    "m_norm", "sweep_metrics", "bias_point_estimate",
    "derive_upper_limit", "derive_two_sided_limits",
    "VariationModel", "VARIATION", "FAULT_SEVERITIES",
    "ALPHA_NOMINAL_DB_PER_CM", "L_MONITOR_CM", "TARGET_OVERKILL",
    "wafer_die_positions", "sample_population_parameters", "measure_population",
    "simulate_population", "generate_good_die_population",
    "derive_lower_limit", "architecture_decisions",
    "derive_limits", "apply_test_program",
    "BIN_PASS", "BIN_DARK", "BIN_OPTICAL", "BIN_ER", "BIN_BIAS",
    "nominal_link_budget", "verify_nominal",
]

# --------------------------------------------------------------------------
# dB <-> linear helpers (Working Rule 6: the ONLY conversion path)
# --------------------------------------------------------------------------

def db_to_linear(db):
    """Power ratio from dB. Works on scalars and arrays."""
    return np.power(10.0, np.asarray(db, dtype=float) / 10.0)


def linear_to_db(ratio):
    """dB from a linear power ratio. Works on scalars and arrays."""
    return 10.0 * np.log10(np.asarray(ratio, dtype=float))


def dbm_to_watts(dbm):
    return 1e-3 * db_to_linear(dbm)


def watts_to_dbm(watts):
    return linear_to_db(np.asarray(watts, dtype=float) / 1e-3)


def m_from_static_er_db(er_db):
    """Modulation depth m from static extinction ratio: ER_lin = (1+m)/(1-m)."""
    er = db_to_linear(er_db)
    return (er - 1.0) / (er + 1.0)


def static_er_db_from_m(m):
    """Static extinction ratio (dB) from modulation depth m."""
    m = np.asarray(m, dtype=float)
    return linear_to_db((1.0 + m) / (1.0 - m))


# --------------------------------------------------------------------------
# Parameters (nominal values: docs/assumptions.md sections 1, 3, 4, 7, 9)
# --------------------------------------------------------------------------

I_REFERENCE_MIN = 1e-6
"""Normalization validity threshold, amperes (assumptions.md section 9).
Provisional -- revisit after the first Monte Carlo run."""

BIN_REFERENCE_INVALID = "reference path / measurement invalid"

DEFAULT_BIAS_SWEEP = np.linspace(0.0, 16.0, 33)
"""0..16 V (2*Vpi) in 0.5 V steps: hits the nominal peak (4 V) and null
(12 V) exactly (assumptions.md section 3). Point count is a placeholder
until the test-time model."""


@dataclass(frozen=True)
class DieParameters:
    """One die's physical + instrument parameters (all nominal defaults).

    Sources: assumptions.md section 1 (globals), 3 (MZM), 4 (PDs/waveguide),
    7 (instrument noise). Tags -- [RefN] = literature-grounded, (s) =
    scenario assumption -- mirror that document.
    """

    p_source_w: float = 1e-3                      # 0 dBm (s), section 1
    t_coupler: float = float(db_to_linear(-3.0))  # [Ref5], section 4
    t_split_monitor: float = 0.9                  # 90/10 split (s), section 1
    t_split_reference: float = 0.1                # (s), section 1
    t_waveguide: float = float(db_to_linear(-0.75))       # 1.5 dB/cm x 0.5 cm [Ref8,14]/(s), section 4
    t_reference_path: float = float(db_to_linear(-0.2))   # (s), section 1
    # MZM, section 3
    t_il: float = float(db_to_linear(-4.0))       # [Ref10]
    m: float = 0.980                              # static ER 20 dB (s)
    v0: float = 4.0                               # peak-transmission bias (s)
    v_pi: float = 8.0                             # [Refs10-12]
    # Photodetectors, section 4 (reference PD same distributions as monitor)
    r_monitor: float = 0.85                       # A/W [Refs1-3]
    r_reference: float = 0.85
    i_dark_monitor: float = 10e-9                 # [Refs1-3]
    i_dark_reference: float = 10e-9
    # Instrument, section 7
    i_noise_sigma: float = 20e-9                  # additive per reading (s)


NOMINAL = DieParameters()


# --------------------------------------------------------------------------
# MZM transfer function (assumptions.md section 3; V0 = peak-transmission
# bias, null at V0 +/- Vpi -- ONE convention everywhere)
# --------------------------------------------------------------------------

def t_modulator(v, p: DieParameters = NOMINAL):
    """MZM power transmission at bias v (V). Vectorized over v."""
    v = np.asarray(v, dtype=float)
    return p.t_il * (1.0 + p.m * np.cos(np.pi * (v - p.v0) / p.v_pi)) / 2.0


def peak_transmission(p: DieParameters = NOMINAL) -> float:
    """Actual formula maximum: T_IL*(1+m)/2 (the 0.04 dB wrinkle -- see
    module docstring)."""
    return p.t_il * (1.0 + p.m) / 2.0


# --------------------------------------------------------------------------
# The four measurement equations (PLAN v4.1 / assumptions.md section 2)
# --------------------------------------------------------------------------

def p_monitor_pd(p: DieParameters = NOMINAL, v=None):
    """Optical power at the monitor PD (W). v defaults to the nominal peak
    bias p.v0."""
    v = p.v0 if v is None else v
    return (p.p_source_w * p.t_coupler * p.t_split_monitor
            * t_modulator(v, p) * p.t_waveguide)


def p_reference_pd(p: DieParameters = NOMINAL):
    """Optical power at the reference PD (W). No modulator in this branch."""
    return (p.p_source_w * p.t_coupler * p.t_split_reference
            * p.t_reference_path)


def _noise(rng, sigma, shape):
    if rng is None:
        return 0.0
    return rng.normal(0.0, sigma, shape)


def i_monitor(p: DieParameters = NOMINAL, v=None, rng=None):
    """Monitor photocurrent (A): R*P + I_dark + I_noise (additive terms).

    rng=None -> deterministic (noise term = 0), for nominal checks."""
    p_opt = p_monitor_pd(p, v)
    return (p.r_monitor * p_opt + p.i_dark_monitor
            + _noise(rng, p.i_noise_sigma, np.shape(p_opt)))


def i_reference(p: DieParameters = NOMINAL, rng=None):
    """Reference photocurrent (A): R*P + I_dark + I_noise (additive terms)."""
    p_opt = p_reference_pd(p)
    return (p.r_reference * p_opt + p.i_dark_reference
            + _noise(rng, p.i_noise_sigma, np.shape(p_opt)))


def i_dark_reading(i_dark: float, p: DieParameters = NOMINAL, rng=None):
    """Dark-current test reading (laser off): I_dark + I_noise."""
    return i_dark + _noise(rng, p.i_noise_sigma, ())


# --------------------------------------------------------------------------
# Architecture B: M_norm with the validity check (assumptions.md section 9)
# --------------------------------------------------------------------------

def m_norm(i_mon, i_dark_mon, i_ref, i_dark_ref,
           i_reference_min: float = I_REFERENCE_MIN):
    """Reference-normalized metric with the mandatory validity check.

    Returns ``(value, valid)``. Where
    ``i_ref - i_dark_ref <= i_reference_min`` the value is NaN and valid is
    False -- assign ``BIN_REFERENCE_INVALID``, never divide by a noisy
    near-zero denominator. Vectorized.
    """
    i_mon = np.asarray(i_mon, dtype=float)
    denom = np.asarray(i_ref, dtype=float) - np.asarray(i_dark_ref, dtype=float)
    valid = denom > i_reference_min
    safe_denom = np.where(valid, denom, np.nan)
    value = (i_mon - np.asarray(i_dark_mon, dtype=float)) / safe_denom
    return value, valid


# --------------------------------------------------------------------------
# Bias-sweep metrics (test outputs: static ER, peak-bias location)
# --------------------------------------------------------------------------

def sweep_metrics(i_sweep, i_dark_meas, v=DEFAULT_BIAS_SWEEP):
    """Static ER (dB) and peak-bias voltage from a measured bias sweep.

    ``i_sweep``: photocurrent readings, shape (..., len(v)).
    ``i_dark_meas``: measured dark current subtracted before the ratio
    (broadcast against the leading axes).
    Returns ``(er_db, v_peak)``.
    """
    i_sweep = np.asarray(i_sweep, dtype=float)
    corr = i_sweep - np.asarray(i_dark_meas, dtype=float)[..., None]
    er_db = linear_to_db(corr.max(axis=-1) / corr.min(axis=-1))
    v_peak = np.asarray(v)[corr.argmax(axis=-1)]
    return er_db, v_peak


def bias_point_estimate(i_sweep, v=DEFAULT_BIAS_SWEEP, v_pi=None):
    """Estimate the peak-transmission bias V0 (V) from a sweep spanning one
    full 2*Vpi period, by projecting the measured curve onto the fundamental
    cos/sin components. Additive offsets (dark current) sit in the DC term
    and drop out; amplitude scaling (gain, loss) cancels in the phase, so
    the estimate is far finer than the sweep grid. Returns V0 in
    (-Vpi, Vpi]. Vectorized over leading axes of ``i_sweep``.
    """
    v = np.asarray(v, dtype=float)
    i = np.asarray(i_sweep, dtype=float)
    v_pi = float(NOMINAL.v_pi) if v_pi is None else float(v_pi)
    span = (v[-1] - v[0]) % (2.0 * v_pi)
    if np.isclose(span, 0.0) or np.isclose(span, 2.0 * v_pi):
        v, i = v[:-1], i[..., :-1]      # drop the duplicated endpoint
    theta = np.pi * v / v_pi
    c = (i * np.cos(theta)).sum(axis=-1)
    s = (i * np.sin(theta)).sum(axis=-1)
    return (v_pi / np.pi) * np.arctan2(s, c)


# --------------------------------------------------------------------------
# Hierarchical variation model (assumptions.md sections 7-8) and fault
# injection (section 6). Weeks 4-5 vertical slice: F1 and F4 only.
# --------------------------------------------------------------------------

ALPHA_NOMINAL_DB_PER_CM = 1.5   # assumptions.md section 4 [Ref8,14]
L_MONITOR_CM = 0.5              # section 1 (scenario)


@dataclass(frozen=True)
class VariationModel:
    """Good-die variation sigmas (assumptions.md section 7) and the
    deterministic radial gradients (section 8). Tags mirror that document.
    An all-zero instance reproduces the nominal device exactly."""

    # run-level (shared by all dies in a test run)
    laser_drift_db_sigma: float = 0.1        # instrument-spec assumption
    gain_error_sigma: float = 0.005          # (s)
    chuck_dt_sigma_k: float = 1.0            # (s)
    dark_t_coeff_per_k: float = 0.039        # [Ref4]
    # wafer-level (shared by all dies on a wafer)
    coupling_wafer_db_sigma: float = 0.3     # [Ref7]-scaled
    alpha_wafer_rel_sigma: float = 0.10      # [Ref8] allocation (s)
    resp_wafer_rel_sigma: float = 0.015      # (s), [Ref8]-adjacent
    v0_wafer_sigma_v: float = 0.24           # (s), 3% of Vpi
    # deterministic radial gradients (section 8), value at wafer edge r=1
    coupling_radial_edge_db: float = 0.3     # (s)
    alpha_radial_edge_rel: float = 0.15      # (s)
    # die-level (independent per die / touchdown)
    coupling_touchdown_db_sigma: float = 0.25  # [Ref9]
    resp_die_rel_sigma: float = 0.05         # (s)
    alpha_die_rel_sigma: float = 0.15        # [Ref8] allocation (s)
    dark_ln_sigma: float = 0.5               # (s)
    v0_die_sigma_v: float = 0.16             # (s), 2% of Vpi
    er_db_sigma: float = 1.0                 # (s)
    split_asym_db_sigma: float = 0.1         # (s), NOT common-mode


VARIATION = VariationModel()
_NO_VARIATION = VariationModel(
    **{f.name: 0.0 for f in dataclass_fields(VariationModel)})

# All five fault models (assumptions.md section 6). Every severity value is
# a SCENARIO ASSUMPTION, not measured defect data. Interpretation per fault:
# F1 added monitor-path loss (dB); F2 target static ER (dB, replaces the
# good-die ER center); F3 |V0 displacement| (V, random sign per die);
# F4 monitor-PD responsivity scale; F5 monitor-PD dark-current scale.
FAULT_SEVERITIES = {
    "F1": {"mild": 0.5, "moderate": 1.5, "severe": 3.0},
    "F2": {"mild": 15.0, "moderate": 10.0, "severe": 6.0},
    "F3": {"mild": 0.4, "moderate": 0.8, "severe": 2.0},
    "F4": {"mild": 0.90, "moderate": 0.80, "severe": 0.50},
    "F5": {"mild": 5.0, "moderate": 20.0, "severe": 100.0},
}

TARGET_OVERKILL = 0.005  # assumptions.md section 10, declared week-1 value


def wafer_die_positions(pitch: float = 0.125) -> np.ndarray:
    """Square-grid die sites inside the unit-radius wafer, for wafer maps.
    Returns (sites, 2) x/y in normalized wafer radius (~193 sites at the
    default pitch). Pass as ``positions=`` with ``dies_per_wafer=len(...)``."""
    axis = np.arange(-1.0 + pitch / 2.0, 1.0, pitch)
    xx, yy = np.meshgrid(axis, axis)
    pts = np.column_stack([xx.ravel(), yy.ravel()])
    return pts[np.hypot(pts[:, 0], pts[:, 1]) <= 0.98]


def sample_population_parameters(n_dies: int, rng, *, fault=None,
                                 severity="moderate",
                                 variation: VariationModel | None = VARIATION,
                                 nominal: DieParameters = NOMINAL,
                                 dies_per_wafer: int = 200,
                                 wafers_per_run: int = 5,
                                 positions=None):
    """Sample per-die physical parameters under the hierarchical model.

    Returns ``(params, gain, meta)``: ``params`` is a DieParameters whose
    fields are (n,) arrays, ``gain`` the per-die instrument gain factor
    (run-level), ``meta`` the run/wafer indices and radial position.
    Population layout (scenario convenience): dies fill wafers of
    ``dies_per_wafer``; ``wafers_per_run`` consecutive wafers share one run.
    ``variation=None`` reproduces the nominal device (measurement noise
    remains the only stochastic term downstream).
    """
    if fault is not None and (fault not in FAULT_SEVERITIES
                              or severity not in FAULT_SEVERITIES[fault]):
        raise ValueError(f"unknown fault/severity {fault!r}/{severity!r}")
    v = variation if variation is not None else _NO_VARIATION
    n = int(n_dies)

    wafer = np.arange(n) // int(dies_per_wafer)
    n_wafers = int(wafer[-1]) + 1
    run_of_wafer = np.arange(n_wafers) // int(wafers_per_run)
    n_runs = int(run_of_wafer[-1]) + 1
    run = run_of_wafer[wafer]
    if positions is None:
        # Uniform over the wafer disk; no die-site geometry (x/y NaN).
        r = np.sqrt(rng.uniform(0.0, 1.0, n))
        x = np.full(n, np.nan)
        y = np.full(n, np.nan)
    else:
        # Structured die sites (wafer maps): dies fill each wafer's sites in
        # order; use dies_per_wafer == len(positions).
        pos = np.asarray(positions, dtype=float)
        idx = np.arange(n) % len(pos)
        x, y = pos[idx, 0], pos[idx, 1]
        r = np.hypot(x, y)

    # Run-level draws (indexed onto dies).
    laser_db = rng.normal(0.0, v.laser_drift_db_sigma, n_runs)[run]
    gain = 1.0 + rng.normal(0.0, v.gain_error_sigma, n_runs)[run]
    dt_k = rng.normal(0.0, v.chuck_dt_sigma_k, n_runs)[run]

    # Wafer-level draws.
    cpl_w = rng.normal(0.0, v.coupling_wafer_db_sigma, n_wafers)[wafer]
    alpha_w = rng.normal(0.0, v.alpha_wafer_rel_sigma, n_wafers)[wafer]
    resp_w = rng.normal(0.0, v.resp_wafer_rel_sigma, n_wafers)[wafer]
    v0_w = rng.normal(0.0, v.v0_wafer_sigma_v, n_wafers)[wafer]

    # Die-level draws + deterministic radial terms (section 8).
    coupler_loss_db = (-float(linear_to_db(nominal.t_coupler))
                       + cpl_w + v.coupling_radial_edge_db * r**2
                       + rng.normal(0.0, v.coupling_touchdown_db_sigma, n))
    alpha = ALPHA_NOMINAL_DB_PER_CM * (
        1.0 + alpha_w + v.alpha_radial_edge_rel * r**2
        + rng.normal(0.0, v.alpha_die_rel_sigma, n))
    alpha = np.clip(alpha, 0.05, None)      # loss stays strictly positive
    wg_loss_db = alpha * L_MONITOR_CM
    r_mon = nominal.r_monitor * (
        1.0 + resp_w + rng.normal(0.0, v.resp_die_rel_sigma, n))
    r_ref = nominal.r_reference * (
        1.0 + resp_w + rng.normal(0.0, v.resp_die_rel_sigma, n))
    dark_scale_t = np.exp(v.dark_t_coeff_per_k * dt_k)
    dark_mon = (nominal.i_dark_monitor
                * np.exp(rng.normal(0.0, v.dark_ln_sigma, n)) * dark_scale_t)
    dark_ref = (nominal.i_dark_reference
                * np.exp(rng.normal(0.0, v.dark_ln_sigma, n)) * dark_scale_t)
    v0 = nominal.v0 + v0_w + rng.normal(0.0, v.v0_die_sigma_v, n)
    # F2 replaces the good-die static-ER center with the fault target;
    # good-die die-level ER spread still applies around it.
    er_center_db = float(static_er_db_from_m(nominal.m))
    if fault == "F2":
        er_center_db = FAULT_SEVERITIES["F2"][severity]
    m = m_from_static_er_db(rng.normal(er_center_db, v.er_db_sigma, n))
    split_mon_db = (float(linear_to_db(nominal.t_split_monitor))
                    + rng.normal(0.0, v.split_asym_db_sigma, n))
    split_ref_db = (float(linear_to_db(nominal.t_split_reference))
                    + rng.normal(0.0, v.split_asym_db_sigma, n))
    p_source = nominal.p_source_w * db_to_linear(laser_db)

    # Fault injection (assumptions.md section 6; scenario severities).
    # F2 is applied above at the ER draw.
    if fault == "F1":
        wg_loss_db = wg_loss_db + FAULT_SEVERITIES["F1"][severity]
    elif fault == "F3":
        v0 = v0 + rng.choice([-1.0, 1.0], n) * FAULT_SEVERITIES["F3"][severity]
    elif fault == "F4":
        r_mon = r_mon * FAULT_SEVERITIES["F4"][severity]
    elif fault == "F5":
        dark_mon = dark_mon * FAULT_SEVERITIES["F5"][severity]

    params = DieParameters(
        p_source_w=p_source,
        t_coupler=db_to_linear(-coupler_loss_db),
        t_split_monitor=db_to_linear(split_mon_db),
        t_split_reference=db_to_linear(split_ref_db),
        t_waveguide=db_to_linear(-wg_loss_db),
        t_reference_path=np.full(n, nominal.t_reference_path),
        t_il=np.full(n, nominal.t_il),
        m=m, v0=v0, v_pi=np.full(n, nominal.v_pi),
        r_monitor=r_mon, r_reference=r_ref,
        i_dark_monitor=dark_mon, i_dark_reference=dark_ref,
        i_noise_sigma=nominal.i_noise_sigma,
    )
    meta = pd.DataFrame({"run": run, "wafer": wafer, "r_radial": r,
                         "x": x, "y": y})
    return params, gain, meta


def _expand(p: DieParameters) -> DieParameters:
    """Reshape (n,) array fields to (n, 1) for broadcasting against a
    bias-sweep axis."""
    kw = {}
    for f in dataclass_fields(DieParameters):
        val = getattr(p, f.name)
        arr = np.asarray(val)
        kw[f.name] = arr.reshape(-1, 1) if arr.ndim == 1 else val
    return DieParameters(**kw)


def measure_population(params: DieParameters, gain, rng, *, v_test=None,
                       v_sweep=DEFAULT_BIAS_SWEEP, include_sweep: bool = True,
                       nominal: DieParameters = NOMINAL) -> pd.DataFrame:
    """Simulate the wafer-sort measurement set for a sampled population.

    Mirrors the virtual wafer-sort flow: dark-current test on BOTH PDs
    (laser off) -> reference measurement (+ validity check) -> monitor-power
    measurement at the NOMINAL test bias (the test program does not know the
    die's true V0) -> bias sweep -> Architecture A and B metrics.
    Instrument gain error multiplies every current reading; additive noise
    is drawn per reading from ``rng``.
    """
    n = np.asarray(params.r_monitor).shape[0]
    sig = float(np.max(np.asarray(params.i_noise_sigma)))
    v_test = float(nominal.v0) if v_test is None else float(v_test)
    gain = np.asarray(gain, dtype=float)

    def read(ideal):
        return gain * np.asarray(ideal, dtype=float) + rng.normal(0.0, sig, n)

    i_dark_mon_meas = read(params.i_dark_monitor)
    i_dark_ref_meas = read(params.i_dark_reference)
    i_ref_meas = read(i_reference(params))
    i_mon_meas = read(i_monitor(params, v_test))

    if include_sweep:
        v_sw = np.asarray(v_sweep, dtype=float)
        pe = _expand(params)
        i_sweep_meas = (gain[:, None] * i_monitor(pe, v_sw[None, :])
                        + rng.normal(0.0, sig, (n, len(v_sw))))
        er_db, v_peak = sweep_metrics(i_sweep_meas, i_dark_mon_meas, v_sw)
        v_pi = float(np.max(np.asarray(params.v_pi)))
        bias_shift = (bias_point_estimate(i_sweep_meas, v_sw, v_pi=v_pi)
                      - float(nominal.v0))
    else:
        er_db = np.full(n, np.nan)
        v_peak = np.full(n, np.nan)
        bias_shift = np.full(n, np.nan)

    mn, valid = m_norm(i_mon_meas, i_dark_mon_meas, i_ref_meas, i_dark_ref_meas)

    return pd.DataFrame({
        "i_dark_monitor_A": i_dark_mon_meas,
        "i_dark_reference_A": i_dark_ref_meas,
        "i_reference_A": i_ref_meas,
        "i_monitor_A": i_mon_meas,          # Architecture A metric
        "er_static_db": er_db,
        "v_peak_V": v_peak,
        "bias_shift_V": bias_shift,          # vs the NOMINAL V0 (test program view)
        "m_norm": mn,                        # Architecture B metric
        "reference_valid": valid,
        "bin": np.where(valid, "", BIN_REFERENCE_INVALID),
    })


def simulate_population(n_dies: int, seed: int, *, fault=None,
                        severity="moderate",
                        variation: VariationModel | None = VARIATION,
                        nominal: DieParameters = NOMINAL,
                        dies_per_wafer: int = 200, wafers_per_run: int = 5,
                        v_sweep=None, include_sweep: bool = True,
                        positions=None) -> pd.DataFrame:
    """Generate one simulated population (good dies, or one fault class).

    ``seed`` is REQUIRED (Working Rule 5): calibration, evaluation, and
    fault populations must all be generated with DISTINCT seeds; evaluation
    populations are never used for limit-setting.
    """
    if seed is None:
        raise ValueError("explicit seed required (PLAN Working Rule 5)")
    rng = np.random.default_rng(seed)
    params, gain, meta = sample_population_parameters(
        n_dies, rng, fault=fault, severity=severity, variation=variation,
        nominal=nominal, dies_per_wafer=dies_per_wafer,
        wafers_per_run=wafers_per_run, positions=positions)
    meas = measure_population(
        params, gain, rng, nominal=nominal, include_sweep=include_sweep,
        v_sweep=DEFAULT_BIAS_SWEEP if v_sweep is None else v_sweep)
    out = pd.concat([meta, meas], axis=1)
    out.insert(0, "population",
               "good" if fault is None else f"{fault}-{severity}")
    return out


def generate_good_die_population(n_dies: int, seed: int,
                                 params: DieParameters = NOMINAL,
                                 v_sweep=None) -> pd.DataFrame:
    """Nominal-population stub kept from weeks 2-3 (used by the demo
    notebook): identical nominal dies, measurement noise only. The
    hierarchical machinery lives in ``simulate_population``."""
    return simulate_population(n_dies, seed, fault=None, variation=None,
                               nominal=params, v_sweep=v_sweep)


# --------------------------------------------------------------------------
# Limit derivation and architecture decisions (assumptions.md section 10)
# --------------------------------------------------------------------------

def derive_lower_limit(good_calibration_metric,
                       target_overkill: float = TARGET_OVERKILL) -> float:
    """One-sided lower test limit at the target overkill rate.

    Working Rules 5/8 and the PLAN threshold discipline: pass ONLY good-die
    CALIBRATION data here -- never evaluation populations (held out for
    reported results) and never fault populations (limits are not tuned on
    assumed defect severities). Empirical quantile, no distribution fit.
    """
    x = np.asarray(good_calibration_metric, dtype=float)
    x = x[np.isfinite(x)]
    if x.size < 200:
        raise ValueError("too few calibration dies for a stable quantile")
    return float(np.quantile(x, target_overkill))


def derive_upper_limit(good_calibration_metric,
                       target_overkill: float = TARGET_OVERKILL) -> float:
    """One-sided UPPER test limit (e.g. dark current). Same discipline as
    ``derive_lower_limit``: good-die CALIBRATION data only."""
    x = np.asarray(good_calibration_metric, dtype=float)
    x = x[np.isfinite(x)]
    if x.size < 200:
        raise ValueError("too few calibration dies for a stable quantile")
    return float(np.quantile(x, 1.0 - target_overkill))


def derive_two_sided_limits(good_calibration_metric,
                            target_overkill: float = TARGET_OVERKILL):
    """Two-sided limits (e.g. bias-point shift), target overkill split
    equally between the tails. Good-die CALIBRATION data only."""
    x = np.asarray(good_calibration_metric, dtype=float)
    x = x[np.isfinite(x)]
    if x.size < 200:
        raise ValueError("too few calibration dies for a stable quantile")
    return (float(np.quantile(x, target_overkill / 2.0)),
            float(np.quantile(x, 1.0 - target_overkill / 2.0)))


BIN_PASS = "pass"
BIN_DARK = "dark current"
BIN_OPTICAL = "optical path / detector degradation"   # F1/F4 composite
BIN_ER = "modulator extinction"
BIN_BIAS = "modulator bias point"


def derive_limits(cal_good: pd.DataFrame,
                  target_overkill: float = TARGET_OVERKILL) -> dict:
    """Every test limit in the program, from the good-die CALIBRATION
    population only, each metric at the SAME declared per-metric target
    overkill. Program-level (any-test) overkill stacks across tests and is
    REPORTED, never hidden."""
    return {
        "target_overkill": float(target_overkill),
        "i_dark_monitor_max": derive_upper_limit(cal_good["i_dark_monitor_A"], target_overkill),
        "i_dark_reference_max": derive_upper_limit(cal_good["i_dark_reference_A"], target_overkill),
        "i_monitor_min": derive_lower_limit(cal_good["i_monitor_A"], target_overkill),
        "m_norm_min": derive_lower_limit(cal_good["m_norm"], target_overkill),
        "er_min_db": derive_lower_limit(cal_good["er_static_db"], target_overkill),
        "bias_shift_lims_V": derive_two_sided_limits(cal_good["bias_shift_V"], target_overkill),
    }


def apply_test_program(df: pd.DataFrame, limits: dict,
                       architecture: str = "A") -> pd.DataFrame:
    """Run the full virtual wafer-sort flow on a measured population.

    Flow order (PLAN): dark-current test (BOTH PDs) -> [Arch B only:
    reference validity check] -> monitor-power test (architecture metric)
    -> ER test -> bias-point test. The assigned bin is the FIRST failing
    test in flow order; F1 and F4 land in the same composite
    ``BIN_OPTICAL`` by construction (no diagnosis).
    Returns per-test fail flags, overall ``fail``, and ``bin``.
    """
    if architecture not in ("A", "B"):
        raise ValueError("architecture must be 'A' or 'B'")
    fail_dark = ((df["i_dark_monitor_A"].to_numpy() > limits["i_dark_monitor_max"])
                 | (df["i_dark_reference_A"].to_numpy() > limits["i_dark_reference_max"]))
    valid = df["reference_valid"].to_numpy().astype(bool)
    if architecture == "B":
        fail_ref = ~valid
        mn = df["m_norm"].to_numpy()
        fail_power = np.where(np.isfinite(mn), mn < limits["m_norm_min"], False)
    else:
        fail_ref = np.zeros(len(df), dtype=bool)
        fail_power = df["i_monitor_A"].to_numpy() < limits["i_monitor_min"]
    fail_er = df["er_static_db"].to_numpy() < limits["er_min_db"]
    lo, hi = limits["bias_shift_lims_V"]
    bshift = df["bias_shift_V"].to_numpy()
    fail_bias = (bshift < lo) | (bshift > hi)

    bins = np.select(
        [fail_dark, fail_ref, fail_power, fail_er, fail_bias],
        [BIN_DARK, BIN_REFERENCE_INVALID, BIN_OPTICAL, BIN_ER, BIN_BIAS],
        default=BIN_PASS)
    return pd.DataFrame({
        "fail_dark": fail_dark, "fail_ref_invalid": fail_ref,
        "fail_power": fail_power, "fail_er": fail_er, "fail_bias": fail_bias,
        "fail": fail_dark | fail_ref | fail_power | fail_er | fail_bias,
        "bin": bins,
    }, index=df.index)


def architecture_decisions(df: pd.DataFrame, limit_a: float, limit_b: float):
    """Pass/fail per architecture for a measured population.

    Architecture A fails a die when ``i_monitor_A`` is below its limit.
    Architecture B fails a die when it is reference-invalid (a die that
    cannot be normalized is never passed) or ``m_norm`` is below its limit.
    Returns ``(fail_a, fail_b)`` boolean arrays.
    """
    fail_a = df["i_monitor_A"].to_numpy() < limit_a
    mn = df["m_norm"].to_numpy()
    valid = df["reference_valid"].to_numpy().astype(bool)
    below_b = np.where(np.isfinite(mn), mn < limit_b, False)
    fail_b = (~valid) | below_b
    return fail_a, fail_b


# --------------------------------------------------------------------------
# Link budget + nominal verification
# --------------------------------------------------------------------------

def nominal_link_budget(p: DieParameters = NOMINAL) -> pd.DataFrame:
    """Stage-by-stage dB budget for both branches (deterministic)."""
    rows = []

    def walk(path, stages):
        level_dbm = float(watts_to_dbm(p.p_source_w))
        rows.append((path, "source", np.nan, level_dbm))
        for name, t in stages:
            step = float(linear_to_db(t))
            level_dbm += step
            rows.append((path, name, step, level_dbm))

    walk("monitor", [
        ("input coupler", p.t_coupler),
        ("splitter (90%)", p.t_split_monitor),
        ("MZM at formula peak T_IL*(1+m)/2", peak_transmission(p) / 1.0),
        ("test waveguide", p.t_waveguide),
    ])
    walk("reference", [
        ("input coupler", p.t_coupler),
        ("splitter (10%)", p.t_split_reference),
        ("reference path", p.t_reference_path),
    ])
    return pd.DataFrame(rows, columns=["path", "stage", "step_db", "level_dbm"])


def verify_nominal(p: DieParameters = NOMINAL, verbose: bool = True) -> dict:
    """End-to-end nominal sanity check against assumptions.md section 5.

    Asserts (deterministic, noise-free):
    - monitor-PD current within the ~127 uA hand-off sanity band;
    - reference current ~41 uA and >> I_REFERENCE_MIN;
    - M_norm valid and ~3.1;
    - static ER from the bias sweep == (1+m)/(1-m) (~20 dB);
    - sweep peak found at V0.
    """
    i_mon = float(i_monitor(p, p.v0))
    i_ref = float(i_reference(p))
    mn, valid = m_norm(i_mon, p.i_dark_monitor, i_ref, p.i_dark_reference)
    i_sweep = i_monitor(p, DEFAULT_BIAS_SWEEP)
    er_db, v_peak = sweep_metrics(i_sweep, np.asarray(p.i_dark_monitor), DEFAULT_BIAS_SWEEP)

    p_mon_dbm = float(watts_to_dbm(p_monitor_pd(p, p.v0)))
    expected_er = float(static_er_db_from_m(p.m))

    # ~127 uA sanity figure (hand-off / assumptions.md section 5; the exact
    # formula value is 127.1 uA -- see module docstring on the 0.04 dB wrinkle).
    assert 126e-6 < i_mon < 130e-6, f"monitor current {i_mon*1e6:.2f} uA outside sanity band"
    assert abs(i_mon - 127.1e-6) < 0.5e-6, f"monitor current {i_mon*1e6:.2f} uA != 127.1 uA"
    assert abs(i_ref - 40.7e-6) < 0.5e-6, f"reference current {i_ref*1e6:.2f} uA != 40.7 uA"
    assert i_ref - p.i_dark_reference > 10 * I_REFERENCE_MIN, "reference margin too small"
    assert bool(valid), "nominal M_norm flagged invalid"
    assert abs(float(mn) - 3.125) < 0.02, f"M_norm {float(mn):.3f} != 3.125"
    assert abs(float(er_db) - expected_er) < 1e-6, "sweep ER != (1+m)/(1-m)"
    assert float(v_peak) == p.v0, f"sweep peak at {float(v_peak)} V, expected {p.v0} V"

    report = {
        "p_monitor_pd_dbm": p_mon_dbm,
        "i_monitor_uA": i_mon * 1e6,
        "i_reference_uA": i_ref * 1e6,
        "m_norm": float(mn),
        "static_er_db": float(er_db),
        "v_peak_V": float(v_peak),
    }
    if verbose:
        print("Nominal verification (deterministic, noise-free):")
        print(f"  P at monitor PD : {p_mon_dbm:8.2f} dBm")
        print(f"  I_monitor       : {i_mon*1e6:8.2f} uA   (sanity figure ~127 uA)")
        print(f"  I_reference     : {i_ref*1e6:8.2f} uA   (I_reference_min = {I_REFERENCE_MIN*1e6:.1f} uA)")
        print(f"  M_norm          : {float(mn):8.3f}      (valid = {bool(valid)})")
        print(f"  static ER       : {float(er_db):8.2f} dB   (expected {expected_er:.2f})")
        print(f"  sweep peak bias : {float(v_peak):8.1f} V    (V0 = {p.v0} V)")
        print("  all assertions passed")
    return report


if __name__ == "__main__":
    verify_nominal(verbose=True)
