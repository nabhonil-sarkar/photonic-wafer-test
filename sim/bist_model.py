"""Nominal behavioral model for the wafer-level optical monitor-path test study.

Implements the PLAN v4.1 measurement model with parameter values from
``docs/assumptions.md`` (v1.0). Weeks 2-3 scope: NOMINAL DEVICE ONLY -- no
fault injection and no process-variation sampling. Measurement noise (the
I_noise term of the photocurrent equations) is the only stochastic term, and
it is drawn only where an explicit numpy Generator or seed is supplied.

Discipline enforced here (PLAN Working Rules 5 and 6):

- Optical power (watts) and photocurrent (amperes) are distinct quantities;
  dark current and noise are ADDITIVE; transmissions are linear ratios T_x.
- dB <-> linear conversion happens only through the helper functions below.
- Population-generation functions REQUIRE an explicit seed argument, so
  calibration and evaluation populations cannot silently share one. The
  week-4 build adds hierarchical variation sampling inside
  ``generate_good_die_population``; its signature is fixed now.

Known 0.04 dB wrinkle (logged in the PLAN Status Log): assumptions.md
section 3 defines ``T_modulator(V) = T_IL * (1 + m*cos(pi*(V-V0)/Vpi)) / 2``
and calls T_IL the peak transmission, but the formula's actual maximum is
``T_IL*(1+m)/2 = 0.99*T_IL`` for m = 0.980. The formula is implemented
exactly as documented, so the nominal link budget lands at -8.25 dBm /
~127 uA at the monitor PD (matching the hand-off sanity figure) rather than
the -8.21 dBm / ~128 uA quoted in assumptions.md section 5, which treated
the MZM stage as exactly T_IL. Difference: 0.04 dB, immaterial to any
statistical conclusion; raised for a one-line clarification of
assumptions.md section 5 rather than silently redefining the formula.

Units: optical power in WATTS, current in AMPERES, voltage in VOLTS
throughout. Convert for display only.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
import numpy as np
import pandas as pd

__all__ = [
    "db_to_linear", "linear_to_db", "dbm_to_watts", "watts_to_dbm",
    "m_from_static_er_db", "static_er_db_from_m",
    "DieParameters", "NOMINAL", "DEFAULT_BIAS_SWEEP",
    "I_REFERENCE_MIN", "BIN_REFERENCE_INVALID",
    "t_modulator", "peak_transmission",
    "p_monitor_pd", "p_reference_pd", "i_monitor", "i_reference",
    "m_norm", "sweep_metrics",
    "generate_good_die_population", "nominal_link_budget", "verify_nominal",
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


# --------------------------------------------------------------------------
# Population generation (seed discipline fixed NOW -- Working Rule 5)
# --------------------------------------------------------------------------

def generate_good_die_population(n_dies: int, seed: int,
                                 params: DieParameters = NOMINAL,
                                 v_sweep=None) -> pd.DataFrame:
    """Simulate the wafer-sort measurement set for ``n_dies`` good dies.

    ``seed`` is REQUIRED and positional: calibration and evaluation
    populations must be generated with DIFFERENT seeds (Working Rule 5).

    Weeks 2-3 scope: every die is the identical nominal device; the only
    randomness is per-reading measurement noise. Week 4 adds hierarchical
    run/wafer/die variation sampling inside this function -- the signature
    does not change.

    Measurement set per die (mirrors the virtual wafer-sort flow):
    dark-current test on BOTH PDs (laser off) -> reference measurement
    (+ validity check) -> monitor-power measurement at the nominal peak bias
    -> bias sweep -> Architecture A and B metrics.
    """
    if seed is None:
        raise ValueError("explicit seed required (PLAN Working Rule 5)")
    rng = np.random.default_rng(seed)
    n = int(n_dies)
    v = DEFAULT_BIAS_SWEEP if v_sweep is None else np.asarray(v_sweep, float)
    sig = params.i_noise_sigma

    # Dark-current test, both PDs (laser off).
    i_dark_mon_meas = params.i_dark_monitor + rng.normal(0.0, sig, n)
    i_dark_ref_meas = params.i_dark_reference + rng.normal(0.0, sig, n)

    # Reference measurement.
    i_ref_meas = i_reference(params) + rng.normal(0.0, sig, n)

    # Monitor-power measurement at the nominal peak bias (Architecture A).
    i_mon_meas = i_monitor(params, params.v0) + rng.normal(0.0, sig, n)

    # Bias sweep (per die, per point).
    i_sweep_meas = i_monitor(params, v)[None, :] + rng.normal(0.0, sig, (n, len(v)))
    er_db, v_peak = sweep_metrics(i_sweep_meas, i_dark_mon_meas, v)

    # Architecture B metric with validity check.
    mn, valid = m_norm(i_mon_meas, i_dark_mon_meas, i_ref_meas, i_dark_ref_meas)

    return pd.DataFrame({
        "i_dark_monitor_A": i_dark_mon_meas,
        "i_dark_reference_A": i_dark_ref_meas,
        "i_reference_A": i_ref_meas,
        "i_monitor_A": i_mon_meas,          # Architecture A metric
        "er_static_db": er_db,
        "v_peak_V": v_peak,
        "m_norm": mn,                        # Architecture B metric
        "reference_valid": valid,
        "bin": np.where(valid, "", BIN_REFERENCE_INVALID),
    })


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
