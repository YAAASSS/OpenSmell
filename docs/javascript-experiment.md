# Installed Node prepared quantitative experiments (experimental)

The locally packed JavaScript SDK adds a Node-only
@opensmell/graph-reader/experiment CJS/ESM API and opensmell-run-experiment-js CLI.
Both shared-profile prepared-experiment0.1 and per-trial-profile0.2 dossiers are
supported for an explicit Core perceptual selection projection, its
revalidated quantitative composition, or the independently revalidated retained
Scent-literal subset in [Node Scent experiments](node-scent-experiments.md). See [two-observation comparison](https://github.com/YAAASSS/OpenSmell/blob/main/docs/quantitative-comparison.md).
Other semantic and ordinary graph-only dossiers refuse; no fallback or guessed mapping.
Core/protocol/RFC versions are unchanged.

Prepare a dossier with the installed Python prepare-experiment entry and an
explicit quantitative Core projection as its graph, then move the directory.
Python is needed for preparation, not for the installed Node consumer.
The dossier retains trials.csv, source.osmell, profile.json or profiles.json,
experiment.json and fixed plan-NNN.json files; original source paths may be removed.
See [per-trial choices](trial-profiles.md) and [Core quantitative selection](core-perceptual-planning.md).
This first slice does not add a new preparer or profile catalog.

## Install and try

Pack/install both private local packages as in [the kit guide](developer-kit.md);
no registry publication occurs. The CLI software path requires Node22+ and
both @opensmell/graph-reader and @opensmell/lifecycle-client locally installed.
No Python, Explorer or optional scientific runtime is needed in that consumer.

    opensmell-run-experiment-js moved-experiment --software-command-json '["/absolute/path/to/node","/absolute/path/to/software/device.cjs"]' --expected-device-id opensmell-node-simulator-001 --output new-receipt.json

Select a trusted **software** command explicitly. It is not a sandbox and must
not be replaced with a physical-device process. No executable, port or transport
is read from the dossier. All trial preflight checks finish before reserving a
new output file and before the client factory runs. Existing output refuses with
no process launch. CLI exits0 completed,1 invalid/failed/uncertain,2 usage/I/O.
During a run the receipt is updated best-effort; an interrupted write is not an
atomic/crash-safe database guarantee.

    import {loadPreparedExperiment, runPreparedExperiment} from '@opensmell/graph-reader/experiment';
    import {LifecycleClient, ProcessTransport} from '@opensmell/lifecycle-client';

    const passive = await loadPreparedExperiment('moved-experiment');
    // passive.plans are fresh original-byte copies; do not JSON.parse/stringify
    // whole artifacts containing opaque large numbers.
    const report = await runPreparedExperiment('moved-experiment', () =>
      LifecycleClient.connect(new ProcessTransport(['/trusted/node', '/trusted/device.cjs']),
        {expectedDeviceId:'opensmell-node-simulator-001'}), {
      expectedDeviceId:'opensmell-node-simulator-001',
      onProgress: report => console.log(report.status),
      stopRequested: report => false // caller's cooperative Stop policy
    });

CJS uses require('@opensmell/graph-reader/experiment'). API execution independently
reloads/revalidates all inputs; mutating a passive loader result cannot change
the runner's private plans. Callbacks receive independent report copies. The caller
owns progress persistence. Client factories are trusted, lazy choices and must
return the installed LifecycleClient contract.

## Prepare a first kit dossier with the installed Python SDK

From the extracted kit root with its Python SDK installed, this complete example
uses the declared quantitative fixture and explicit policies. It only prepares:

    import csv, io, json
    from copy import deepcopy
    from pathlib import Path
    from opensmell.experimental.core_planning import project_core_selection
    from opensmell.experimental.experiment import prepare_experiment_profiles

    graph, resource_id = project_core_selection(Path('data/core_perceptual_only.osmell').read_bytes(), 0)
    first = json.loads(Path('data/core_perceptual_profile.json').read_bytes())
    second = deepcopy(first)
    second['bindings'][0]['channel'] = 2
    second['bindings'][2]['channel'] = 0
    table = io.StringIO(newline='')
    writer = csv.writer(table)
    writer.writerow(['trial_id', 'resource_id', 'duration', 'caller_note'])
    writer.writerow(['first', resource_id, '.1', 'explicit first policy'])
    writer.writerow(['second', resource_id, '.1', 'explicit swapped channels'])
    bundle = {'format':'org.opensmell.experimental.trial-profiles', 'version':'0.1',
              'profiles':{'first':first, 'second':second}}
    prepare_experiment_profiles(table.getvalue().encode(), json.dumps(graph).encode(),
                                json.dumps(bundle).encode(), 'node-dossier')

Move node-dossier into the Node project and use the CLI above with that directory.
The original fixture/profile paths are no longer needed. Channel choices are
illustrative application policies, not calibrated odor mappings.

## What is checked and observed

Fixed regular filenames only; exact manifest inventory, byte counts and hashes;
strict bounded UTF-8/JSON and CSV records/order/opaque columns; every trial ID,
profile selection, request and plan; total duration and resource bindings.
The retained Core projection is regenerated from exact embedded Core bytes using
the installed quantitative planner, including observation-export revalidation
when present. Known trial plan fields must match the dossier compiler; unknown
passive root extensions survive as exact snapshots, never as commands.

All trials validate before factory invocation. Supplied capabilities are checked
during recomputation; **all** plans are checked against live software capabilities
before the first render, including a late incompatible channel. Each request uses
a fresh ID, with the lifecycle SDK's consumed-ID/correlation/current-execution
guards. Completion is polled; acceptance alone is not completion. Cooperative Stop,
refusal or unknown link state halts later sends. A Stop arriving concurrently
with observed completion still cancels the tail without relabeling that completed
step as stopped. A callback failure before a send remains not_attempted; after
acceptance, closing the link leaves that execution unknown. No retry, reconnection, scheduler
or persistent exactly-once claim. Connection failure is incompatible/unknown
software evidence, never measured physical execution.

The experimental Node receipt (org.opensmell.experimental.node-experiment0.1)
retains exact manifest/input/plan Base64 snapshots, caller trial IDs and opaque CSV
annotations alongside software observations. It is a Node application report,
**not** the Python transport-sequence receipt schema or a new wire contract.
CSV design is caller supplied, not randomized or scientifically validated.

Existing bounds remain:1..16 trials, total120s, CSV64KiB, graph8MiB, profile1MiB,
plans8MiB each/16MiB combined, generated frame1024bytes. The retained Core is at
most4MiB; depth64/numeric-token4300 and conservative interpreted numbers apply.
JSON BOM/duplicate keys and malformed CSV refuse. Version0.2 selected profiles use
sorted ensure-ASCII compact JSON with lossless integers and a bounded binary64
spelling implementation; an unsupported canonical spelling/hash mismatch refuses,
never bypasses the profile binding. Integer channel tokens remain required.
File checks are best effort snapshots, not filesystem locks or authentication.
Hashes establish consistency, not source truth, calibration or identity.

## Reproduce the installed interop proof

    python -m build --wheel
    python -m tools.verify_installed_node_experiment dist/opensmell-0.1.0-py3-none-any.whl --output /new/node-dossier-proof

The proof installs the real wheel and both packed npm SDKs outside checkout.
Installed Python prepares0.1/0.2 dossiers, including different trial policies,
opaque odd integers/floats/Unicode keys and multiline CSV. The dossier moves and
original paths are removed. CJS/ESM/actual npm CLI load/run on a PATH without Python.
A no-child guard covers passive validation. Hash-consistent corruption of the last
plan/source/profile/trial and unsafe filenames refuse before a factory. Independent
Node software verifies completion, Stop, second refusal/unknown with untouched
tail, output collision, exact retained snapshots and late live mismatch/no render.
Python proof inherits build dependencies; it is not a new clean Python closure or
independent adoption claim. Physical electrical/olfactory results remain unobserved.

Exit: close this first quantitative dossier consumer after actual installed/CI/main
proof. Do not expand mapper, dossier or runtime catalogs by default.
