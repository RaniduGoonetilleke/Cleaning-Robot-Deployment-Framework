"""Put five requests for the UR5 detection record to the unchanged selector.

This illustration shows how the decision rule treats report-level evidence that
carries no measured score. The requests were written after every outcome was
known, and the current checks are synthetic (all passing). It does not run a
robot, evaluate the detector or add any performance result.

Usage:  python3 scripts/ur5_detection_request_example.py [--root PATH]
"""

from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True

PROFILE = "UR5_whiteboard_detection"
EXPECTED = ["SELECT", "WITHHOLD", "WITHHOLD", "WITHHOLD", "WITHHOLD"]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=str(Path(__file__).resolve().parents[1]))
    root = Path(parser.parse_args().root)
    sys.path.insert(0, str(root / "selector"))
    from selector import select  # noqa: E402
    from build_examples import live_for, request_for  # noqa: E402

    profiles = json.loads((root / "catalogue_r4/CANDIDATE_MAPPING_R4.json").read_text())["profiles"]
    ur5 = next(p for p in profiles if p["id"] == PROFILE)
    live = live_for(profiles, "PASS")
    base = request_for(ur5)

    print("UR5 profile: evidence level %r, measured scores held: %d" % (ur5["evidence_level"], len(ur5["metrics"])))
    print("Historical catalogue wording follows. See docs/UR5_RECORD_UPDATES.md: missing test results do not establish that no test set existed.")
    print("Qualifiers:", "; ".join(q for q in ur5["qualifiers"] if "held-out" in q or "record status" in q))

    score = copy.deepcopy(base)
    score["id"] = "illustration_ur5_required_score"
    score["metrics"] = [{
        "quantity": "detection_mAP50", "statistic": "mean_average_precision_iou_0.5",
        "window": "independent_test_set", "side": "taped_region", "unit": "percent",
        "scope": "documented_scene", "comparison": "value_at_least", "bound": 50.0,
    }]
    stronger = copy.deepcopy(base)
    stronger["id"] = "illustration_ur5_published_evidence_only"
    stronger["accepted_evidence_levels"] = ["physical-published", "physical-published-data (released log, re-analysed here)"]
    other = copy.deepcopy(base)
    other["id"] = "illustration_ur5_other_whiteboard"
    other["context"] = "customer_site_whiteboard"
    wipe = copy.deepcopy(base)
    wipe["id"] = "illustration_ur5_regulated_wipe"
    wipe["capability"] = "regulated_wipe"
    wipe["force"] = {"minimum_n": 7.0, "maximum_n": 7.0, "basis": "illustration"}

    cases = [
        ("1. Detection in the documented scene; report-level evidence accepted; no required score", base),
        ("2. The same request with a required detection score (mAP50 of at least 50 %)", score),
        ("3. The same request accepting only published physical evidence", stronger),
        ("4. Detection on a different whiteboard", other),
        ("5. Force-regulated wiping in the UR5 scene", wipe),
    ]
    decisions = []
    for label, request in cases:
        out = select(request, profiles, live)
        decisions.append(out["decision"])
        scope = out.get("not_applicable", {}).get(PROFILE)
        checks = (out.get("candidate_reasons", {}).get(PROFILE) or {}).get("unresolved")
        print("\n%s\n   decision: %s" % (label, out["decision"]))
        if scope:
            print("   UR5 record outside the request on: %s" % ", ".join(scope))
        if checks:
            print("   unresolved: %s" % ", ".join(checks))
    ok = decisions == EXPECTED
    print("\nOutcomes %s the recorded illustration: %s" % ("match" if ok else "DIFFER FROM", decisions))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
