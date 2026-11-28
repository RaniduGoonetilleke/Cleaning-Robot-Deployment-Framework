"""Recalculate two recorded errors and filter their profiles with the unchanged selector.

This retrospective illustration uses synthetic current checks. It does not run a
robot, reserve people, validate an untested setpoint or guarantee future tracking.
The 0.35 N threshold was chosen after the recorded outcomes were known.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True

import numpy as np


INPUTS = (
    "selector/selector.py",
    "selector/build_examples.py",
    "catalogue_r4/CANDIDATE_MAPPING_R4.json",
    "data/D_reduced.npz",
    "catalogue_r3/data/D_8N_reduced.npz",
)
DEFINITION = {
    "quantity": "normal_force_error",
    "statistic": "maximum_absolute",
    "window": "declared_4s_scored_window_800_samples",
    "side": "right_active_pad",
    "unit": "N",
    "scope": "one_recorded_run_not_a_future_guarantee",
}
EXPECTED_ERRORS = {7: 0.34485120590670704, 8: 0.3939047971025502}


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--release-root",
        type=Path,
        default=Path(__file__).resolve().parents[1],
        help="Root of the corrected research release; defaults to this script's parent folder.",
    )
    parser.add_argument("--output", type=Path, required=True, help="New JSON output file; existing files are not overwritten.")
    args = parser.parse_args()
    root, output = args.release_root.resolve(), args.output.resolve()
    require(not output.exists(), f"Output already exists: {output}")
    require(all((root / name).is_file() for name in INPUTS), "Release is missing one or more required input files.")
    require(output not in {(root / name).resolve() for name in INPUTS}, "Output must not replace a source file.")
    before = {name: sha(root / name) for name in INPUTS}

    sys.path.insert(0, str(root / "selector"))
    from selector import select
    from build_examples import live_for, request_for

    profiles = json.loads((root / "catalogue_r4/CANDIDATE_MAPPING_R4.json").read_text())["profiles"]
    by_id = {profile["id"]: profile for profile in profiles}
    measured = {}
    for setpoint, name in ((7, "data/D_reduced.npz"), (8, "catalogue_r3/data/D_8N_reduced.npz")):
        profile = by_id[f"G1_D_{setpoint}N"]
        metrics = [metric for metric in profile["metrics"] if all(metric.get(key) == value for key, value in DEFINITION.items())]
        require(len(metrics) == 1, f"Expected one matching maximum-absolute-error metric for D at {setpoint} N.")
        with np.load(root / name, allow_pickle=False) as arrays:
            mask = (arrays["phase"] == "circle") & (arrays["phase_t_s"] > 2.0) & (arrays["phase_t_s"] <= 6.0)
            force_n = -arrays["contact_total_force_w_n"][mask, 0, 0]
            sample_count = int(mask.sum())
            require(sample_count == 800, f"Expected 800 scored samples for D at {setpoint} N.")
            require(np.all(np.isfinite(force_n)), "Scored forces must be finite.")
            maximum_error = float(np.max(np.abs(force_n - setpoint)))
        require(maximum_error == metrics[0]["value"], "Array calculation and catalogue metric disagree.")
        require(maximum_error == EXPECTED_ERRORS[setpoint], "Array calculation differs from the reviewed recorded result.")
        measured[str(setpoint)] = {
            "setpoint_n": setpoint,
            "source": name,
            "samples": sample_count,
            "maximum_absolute_error_n": maximum_error,
            "minimum_scored_force_n": float(force_n.min()),
            "maximum_scored_force_n": float(force_n.max()),
            "catalogue_metric": metrics[0],
        }

    live = live_for(profiles, "PASS")
    outcomes = {}
    cases = (
        ("interval_no_metric_bound", 7, 8, None, "ASK", ["G1_D_7N", "G1_D_8N"]),
        ("interval_bound_0_40", 7, 8, 0.40, "ASK", ["G1_D_7N", "G1_D_8N"]),
        ("interval_bound_0_35", 7, 8, 0.35, "CONFIRM", ["G1_D_7N"]),
        ("interval_bound_0_25", 7, 8, 0.25, "REFUSE", []),
        ("exact_7_5_no_metric_bound", 7.5, 7.5, None, "WITHHOLD", []),
        ("exact_7_5_bound_0_35", 7.5, 7.5, 0.35, "WITHHOLD", []),
    )
    for name, minimum, maximum, bound, expected_decision, expected_remaining in cases:
        request = request_for(by_id["G1_D_7N"])
        request["id"] = f"recorded_metric_example_{name}"
        request["force"] = {
            "minimum_n": minimum,
            "maximum_n": maximum,
            "basis": "Retrospective illustration; no measured cleaning requirement or prospective threshold.",
        }
        request["metrics"] = [] if bound is None else [{**DEFINITION, "comparison": "value_at_most", "bound": bound}]
        result = select(request, profiles, live)
        require(result["decision"] == expected_decision, f"Unexpected selector decision for {name}.")
        require(sorted(result["remaining"]) == expected_remaining, f"Unexpected remaining profiles for {name}.")
        outcomes[name] = {"request": request, "result": result}

    require(bool(outcomes["interval_bound_0_35"]["result"]["candidate_reasons"]["G1_D_8N"]["failed"]),
            "The 8 N profile must fail the requested recorded-metric bound.")
    require(before == {name: sha(root / name) for name in INPUTS}, "Source input changed during the calculation.")
    report = {
        "status": "PASS",
        "analysis": "retrospective_recorded_metric_filtering",
        "definition": "max(abs(-world_x_contact_force_on_right_active_pad - that_run_setpoint)); circle phase 2 < phase_t_s <= 6 s, 800 samples",
        "metric_definition": DEFINITION,
        "assumptions": [
            "Current checks are synthetic PASS values and the platform is available.",
            "The permitted interval concerns commanded setpoints, not the range of every force sample.",
            "The metric covers the declared four-second scored window, not the whole wipe or final hold.",
            "The threshold was chosen after outcomes were known and filters one recorded run per setting.",
            "No simulation, robot job, human reservation or confirmation is executed.",
            "This does not validate force transfer, continuous settings, future tracking error or improved decisions.",
        ],
        "source_sha256": before,
        "raw_calculations": measured,
        "synthetic_live_facts": live,
        "cases": outcomes,
        "source_inputs_unchanged": True,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(report, indent=2) + "\n")
    print("PASS: recorded metrics match the arrays; all six expected selector outcomes match.")
    print(f"Output: {output}")
    print("No simulation or robot was run. The source files were unchanged.")


if __name__ == "__main__":
    main()
