"""Private passive adapter for the existing Node application receipt0.1.

This does not convert it to the Python transport-sequence wire/application schema.
Exact original receipts are retained by the analysis entry. Consistency checks
are not authentication or independent observations of execution/odor.
"""
import json
from .frame_export import _snapshot

TERMINAL = {'completed', 'stopped', 'rejected', 'unknown', 'not_attempted'}


def _id(value):
    return isinstance(value, str) and bool(value.strip()) and len(value) <= 128


def _same(a, b):
    # Known dossier context is strings, fixed snapshots and integer ordinals.
    # Distinguish bool/int without interpreting opaque retained source numbers.
    return json.dumps(a, sort_keys=True, allow_nan=False) == json.dumps(b, sort_keys=True, allow_nan=False)


def node_steps(report, plans, context, issue):
    if report.get('experimental') is not True:
        raise ValueError('Experimental Node report declaration required')
    retained = report['prepared_experiment']
    if any(not _same(retained.get(k), v) for k, v in context.items()):
        raise ValueError('Node report belongs to a different or altered dossier')
    steps = report.get('steps')
    if not isinstance(steps, list) or len(steps) != len(plans):
        raise ValueError('Expected one ordered Node step per prepared trial')
    if not isinstance(report.get('status'), str):
        raise ValueError('Node report status required')
    requests, executions = set(), set()
    for step, raw, trial in zip(steps, plans, context['trial_order']):
        if (not isinstance(step, dict)
                or any(not _same(step.get(k), trial[k]) for k in ('ordinal', 'trial_id', 'record', 'plan_file'))
                or not _same(step.get('input'), _snapshot(raw))
                or not isinstance(step.get('state'), str) or not step['state']):
            raise ValueError('Node step/trial/original plan snapshot does not match dossier')
        state, request, execution = step['state'], step.get('request_id'), step.get('execution')
        # A callback can fail before sending: not_attempted may retain a minted
        # request ID, while pending is a legitimate nonterminal progress snapshot.
        if request is not None:
            if not _id(request) or request in requests:
                raise ValueError('Invalid or repeated Node request ID')
            requests.add(request)
        if execution is None:
            if state in {'accepted', 'running', 'completed', 'stopped', 'rejected', 'unknown'} or (state == 'pending' and not _id(request)):
                raise ValueError('Node execution declaration missing')
        else:
            if (state == 'not_attempted' or not isinstance(execution, dict)
                    or execution.get('state') != state or not _id(request)
                    or execution.get('request_id') != request):
                raise ValueError('Inconsistent Node step/execution/request states')
            eid = execution.get('execution_id')
            if eid is not None:
                if not _id(eid) or eid in executions:
                    raise ValueError('Invalid or repeated Node execution ID')
                executions.add(eid)
            if state in {'accepted', 'running', 'completed', 'stopped'} and not _id(eid):
                raise ValueError('Correlated Node execution ID required')
            if state == 'rejected' and eid is not None:
                raise ValueError('Rejected Node render cannot declare an execution ID')
            observation = execution.get('observation')
            if observation is not None and (not isinstance(observation, dict)
                    or observation.get('execution_id') != eid
                    or observation.get('profile') != 'local-simulator-lifecycle-v1'):
                raise ValueError('Uncorrelated Node lifecycle observation')
            if state in {'running', 'completed', 'stopped'} and (
                    not isinstance(observation, dict) or observation.get('state') != state
                    or observation.get('execution_id') != eid):
                raise ValueError('Contradictory Node lifecycle observation')
        if state not in TERMINAL:
            issue('unfinished_or_uninterpreted_receipt', trial_id=trial['trial_id'], state=state)
    if report['status'] == 'completed' and any(step['state'] != 'completed' for step in steps):
        raise ValueError('Completed Node report requires every step completed')
    if report['status'] not in TERMINAL | {'incompatible'}:
        # Node has no Python phase field; do not manufacture finished evidence.
        issue('unfinished_report', declared_status=report['status'])
    return steps
