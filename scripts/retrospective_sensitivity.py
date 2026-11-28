"""Retrospective sensitivity analysis of the exact rule on the existing G1 records.

The requests, the comparison policies and this analysis were all written after every outcome was known. The analysis
illustrates what each evidence assumption changes on selected cases. It is not a prospective hold-out, a benchmark of
a published planner or an estimate of how often real requests would be refused. Live facts are synthetic. No robot
or simulator runs, and the selector and catalogue are used unchanged.

Run from the package root:
    python3 -B scripts/retrospective_sensitivity.py

The result is written to verification/RETROSPECTIVE_SENSITIVITY.json and compared with the saved copy in
analysis/RETROSPECTIVE_SENSITIVITY.json. Software timings are printed only, because they vary between runs."""
import sys
sys.dont_write_bytecode = True
import copy, json, math, statistics, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'selector'))
sys.path.insert(0, str(ROOT / 'job_example'))
from selector import select                 # noqa: E402
from build_examples import live_for         # noqa: E402
import job_plan                             # noqa: E402

CATALOGUE = json.loads((ROOT / 'catalogue_r4/CANDIDATE_MAPPING_R4.json').read_text())['profiles']
TRACE = {e['tag']: e for e in json.loads((ROOT / 'records/DECISION_TRACE.json').read_text())['part_A_g1_locations']}
SAVED = ROOT / 'analysis/RETROSPECTIVE_SENSITIVITY.json'
OUTPUT = ROOT / 'verification/RETROSPECTIVE_SENSITIVITY.json'

LOCATIONS = 'ABCDEF'
SETPOINTS = [6.0, 6.5, 7.0, 7.5, 8.0, 8.5, 9.0]
WINDOWS = [(6.0, 7.0), (6.5, 7.5), (7.0, 8.0), (7.5, 8.5), (8.0, 9.0)]
COMPLETED = [(s, f) for s in 'ABCD' for f in (7.0, 8.0)]
BLOCKED = {'E': 'refused at selection, target hidden, wiping not started',
           'F': 'refused by the offline path check (joint margin), never run'}
OFFERS = ('SELECT', 'CONFIRM', 'ASK')


def request(lo, hi, location):
    return {'id': 'authored_%g_%g_%s' % (lo, hi, location), 'capability': 'regulated_wipe', 'domain': 'simulation',
            'context': 'supported_original_wall_point_pilot', 'allowed_targets': [location],
            'allowed_modes': ['virtual_confirmation_then_bounded_wipe'], 'accepted_evidence_levels': ['simulation'],
            'force': {'minimum_n': lo, 'maximum_n': hi, 'basis': 'authored grid for this analysis'},
            'required_settings': {}, 'metrics': [], 'mode_priority': [], 'mode_priority_basis': '',
            'candidate_priority': [], 'candidate_priority_basis': ''}


def decide(lo, hi, location, catalogue):
    return select(request(lo, hi, location), catalogue, live_for(catalogue, 'PASS'))['decision']


def tally(decisions):
    counts = {}
    for d in decisions:
        counts[d] = counts.get(d, 0) + 1
    return {'requests': len(decisions), 'offered_awaiting_confirmation_or_choice': sum(d in OFFERS for d in decisions),
            'withheld': decisions.count('WITHHOLD'), 'decisions': dict(sorted(counts.items()))}


def remove_profile(location, force):
    return [c for c in CATALOGUE if not (c.get('target') == location and c.get('force_setpoint_n') == force)]


def range_radius_offer(location, force, catalogue):
    """Author-designed ablation. A force counts if it lies between the lowest and highest recorded setpoints at any
    location, and a location counts if it is one of the six declared locations inside the planning radius. It omits
    the visibility and path checks on purpose. It is not an implementation of any published planner."""
    forces = [c['force_setpoint_n'] for c in catalogue
              if c.get('capability') == 'regulated_wipe' and c.get('force_setpoint_n') is not None]
    return location in LOCATIONS and min(forces) <= force <= max(forces)


def recorded_guards_pass(location):
    """The visibility and path facts already recorded for this location. Reading them from the trace means that
    retaining them removes the offers at E and F by construction. It does not test a visibility or path model."""
    facts = TRACE[location]['facts']
    return facts['visible_target'] == 'PASS' and facts['path'] == 'PASS'


def same_location_offer(location, force, catalogue, tolerance=1.0):
    """Author-designed heuristic. A setpoint counts if a record at the same location lies within 1 N of it."""
    return any(c.get('target') == location and c.get('force_setpoint_n') is not None
               and abs(c['force_setpoint_n'] - force) <= tolerance for c in catalogue)


def record_removal():
    rows = []
    for location, force in COMPLETED + [('E', 7.0), ('F', 7.0)]:
        masked = remove_profile(location, force)
        ablation = range_radius_offer(location, force, masked)
        rows.append({'location': location, 'setpoint_n': force,
                     'recorded_status': 'completed' if location in 'ABCD' else BLOCKED[location],
                     'exact_rule_decision': decide(force, force, location, masked),
                     'range_radius_ablation_offers': ablation,
                     'range_radius_ablation_with_recorded_guards_offers': ablation and recorded_guards_pass(location),
                     'same_location_1N_heuristic_offers': same_location_offer(location, force, masked)})

    def count(offered):
        done = [r for r in rows if r['location'] in 'ABCD']
        blocked = [r for r in rows if r['location'] in 'EF']
        return {'offers_at_recorded_completions': sum(offered(r) for r in done),
                'withheld_recorded_successes_after_profile_removal': sum(not offered(r) for r in done),
                'offers_at_previously_blocked_locations': sum(offered(r) for r in blocked),
                'no_offer_at_previously_blocked_locations': sum(not offered(r) for r in blocked)}

    downward = [r for r in rows if r['location'] in 'ABCD' and r['setpoint_n'] == 7.0]
    return {'what_this_is': 'One profile removed at a time, keeping the same location\'s other force profile. All cases and '
                            'policies were chosen after the outcomes were known, so this is a record-masking illustration.',
            'rows': rows,
            'counts': {'exact_rule': count(lambda r: r['exact_rule_decision'] in OFFERS),
                       'range_radius_ablation': count(lambda r: r['range_radius_ablation_offers']),
                       'range_radius_ablation_with_recorded_guards': count(lambda r: r['range_radius_ablation_with_recorded_guards_offers']),
                       'same_location_1N_heuristic': count(lambda r: r['same_location_1N_heuristic_offers'])},
            'limits': ['The four recoveries at 7 N are selected: 8 N ran only where the 7 N control had passed, so each of these '
                       '7 N successes was a prerequisite for the 8 N record used to recover it (%d cases).' % len(downward),
                       'The four recoveries at 8 N are known successes at the same four selected locations.',
                       'E and F are not measured wiping failures. E was refused at selection and F was refused offline and never run.',
                       'The heuristics do not transfer evidence: they show which recorded cases a looser policy would have offered.']}


def customer_job():
    scenario = json.loads((ROOT / 'job_example/scenarios/customer_building.json').read_text())
    states = lambda p: [(t['id'], t.get('state'), t.get('robot'), t.get('person')) for t in p['tasks']]
    outcomes = lambda p: [(t['id'], (t.get('selector') or {}).get('decision')) for t in p['tasks']]

    def with_force(lo, hi):
        changed = copy.deepcopy(scenario)
        for task in changed['tasks']:
            r = task.get('request')
            if r and r.get('force'):
                r['force']['minimum_n'], r['force']['maximum_n'] = lo, hi
        return job_plan.plan(changed, job_plan.load_catalogue())

    base = job_plan.plan(copy.deepcopy(scenario), job_plan.load_catalogue())
    widened, narrowed = with_force(0.1, 100.0), with_force(7.25, 7.75)
    return {'tasks': len(base['tasks']), 'tasks_with_a_robot': sum(1 for t in base['tasks'] if t.get('robot')),
            'task_states_and_assignments_unchanged_at_0p1_to_100N': states(base) == states(widened),
            'task_states_and_assignments_unchanged_at_7p25_to_7p75N': states(base) == states(narrowed),
            'selector_outcomes_unchanged_in_both': outcomes(base) == outcomes(widened) == outcomes(narrowed),
            'limit': 'One authored scenario, already blocked by other evidence and input gaps. This does not show that force '
                     'settings are unimportant in other jobs.'}


def wall_plane_cm(label):
    """Declared wall-plane position from a trace label such as r080_a180 (radius in mm, angle in degrees)."""
    if label == 'centre':
        return (0.0, 0.0)
    radius, angle = int(label[1:4]) / 10, math.radians(int(label[6:9]))
    return (round(radius * math.cos(angle), 9), round(radius * math.sin(angle), 9))


def geometry():
    b, c, e = (wall_plane_cm(TRACE[t]['location']) for t in 'BCE')
    midpoint = tuple(round((u + v) / 2, 9) + 0.0 for u, v in zip(b, c))
    return {'B_cm': b, 'C_cm': c, 'E_cm': e, 'E_is_the_midpoint_of_B_and_C': midpoint == e,
            'limit': 'A counterexample to treating the segment between successful locations as supported without a '
                     'visibility check. Interpolation would give a prediction, not a new evidence record.'}


def analyse():
    exact = {(s, f): decide(f, f, s, CATALOGUE) for s in LOCATIONS for f in SETPOINTS}
    interval = {(s, w): decide(w[0], w[1], s, CATALOGUE) for s in LOCATIONS for w in WINDOWS}
    subset = lambda grid: [v for k, v in grid.items() if k[0] in 'ABCD']
    return {'scope': 'Authored retrospective illustration on existing records. Live facts are synthetic. No robot or simulator ran. '
                     'An offer here means an option awaits confirmation or an owner choice, not that a robot was dispatched.',
            'request_grids': {
                'note': 'The two grids ask different questions and have different denominators, so they are not paired outcomes '
                        'for the same demands. Neither is a sample of customer demand. Every 1 N window contains 7 N or 8 N by '
                        'construction. Withheld requests were mostly never run, so they are not proven unnecessary refusals.',
                'exact_setpoint_requests': tally(list(exact.values())),
                'exact_setpoint_requests_at_A_to_D': tally(subset(exact)),
                'one_newton_window_requests': tally(list(interval.values())),
                'one_newton_window_requests_at_A_to_D': tally(subset(interval)),
                'exact_decisions': {'%s@%g' % k: v for k, v in exact.items()},
                'window_decisions': {'%s@%g-%g' % (k[0], k[1][0], k[1][1]): v for k, v in interval.items()}},
            'record_removal': record_removal(), 'customer_job_force_bounds': customer_job(), 'geometry': geometry()}


def software_time():
    scenario = json.loads((ROOT / 'job_example/scenarios/customer_building.json').read_text())
    req, live = request(6.0, 8.0, 'D'), live_for(CATALOGUE, 'PASS')
    one, job = [], []
    for _ in range(2000):
        start = time.perf_counter(); select(req, CATALOGUE, live); one.append(time.perf_counter() - start)
    for _ in range(50):
        start = time.perf_counter(); job_plan.plan(copy.deepcopy(scenario), job_plan.load_catalogue()); job.append(time.perf_counter() - start)
    return round(statistics.median(one) * 1000, 2), round(statistics.median(job) * 1000, 1)


def main():
    result = analyse()
    text = json.dumps(result, indent=1) + '\n'
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_text(text)
    if '--write-saved-copy' in sys.argv[1:]:
        SAVED.write_text(text)
    grids, counts = result['request_grids'], result['record_removal']['counts']
    print(json.dumps({'exact': grids['exact_setpoint_requests']['decisions'], 'windows': grids['one_newton_window_requests']['decisions'],
                      'record_removal': counts}, indent=1))
    print('Software time on this machine: %.2f ms per decision, %.1f ms per job plan (median). This is not a human planning time.' % software_time())
    if SAVED.read_text() != text:
        raise SystemExit('Result differs from analysis/RETROSPECTIVE_SENSITIVITY.json')
    print('PASS: the result matches the saved copy. This is a retrospective illustration, not a planner evaluation.')


if __name__ == '__main__':
    main()
