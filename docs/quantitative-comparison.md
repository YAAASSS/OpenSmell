# Explicit quantitative comparison (experimental)

Compose several caller-selected quantitative Core representations into one graph,
then reuse the installed plan/prepare-experiment/run-experiment entries and the
installed Node dossier CLI/API. Each trial selects its own projected resource ID.
The graph retains every entire exact Core source, including observation-export
source graphs, unknown representations, raw CSV context and provenance.
No observation, person, chemical or odor identity is merged or inferred.

This closes a practical gap in the first Node/native recipe: that recipe repeats
one selection, whereas a comparison needs distinct selected inputs. Ordinary
Python observation dossiers already work; their permissive demonstration mapper
is unchanged. This composition reuses the explicit Core unit/scale policy and is
independently revalidated by both installed consumers. Dossier0.1/0.2, profile0.1,
Core0.1 and Device Protocol0.1 versions are unchanged. The application convention
is proposed in [Draft RFC-0018](../rfcs/RFC-0018.md), not a new normative format.

## Installed SDK and CLI

```python
from opensmell.experimental.core_planning import project_core_selections

# Each pair is exact Core bytes and an explicit zero-based representation index.
graph, resource_ids = project_core_selections([(core_a, 0), (core_b, 0)])
```

The caller builds the ordinary trial CSV using these resource IDs and passes the
graph to prepare_experiment or prepare_experiment_profiles. Repeated trials may
reuse an ID; duplicate selections in the composition refuse. Distinct indices of
one exact Core source remain distinct selections. All selections are checked,
including those not referenced by the first trial. No automatic fallback.

```sh
opensmell combine-core-selections --selection selected-a.osmell 0 --selection selected-b.osmell 0 --output composed.osmell
opensmell inspect composed.osmell --json
opensmell prepare-experiment trials.csv --graph composed.osmell --profile profiles/comparison.json --output-directory comparison-dossier
```

The new command is passive. Paths are explicit CLI arguments, never taken from
source data. Omit --output for graph JSON on stdout; an existing output refuses.
Get the ordered IDs from graph.resources / inspect output or the SDK return value;
do not guess them from an odor label or observation ID.

## Complete extracted-kit example

Install the kit's wheel and both local npm packages using START_HERE.md. The
following setup uses the declared synthetic fixture, explicitly chooses prepared
CSV records1/2, result index1 (the known fixture's quantitative result), and two
caller-owned Core odor IDs. It does not claim measured participant/device outcomes.
From the extracted kit root, save/run this Python setup with the installed SDK:

```python
import json
from pathlib import Path
from opensmell.experimental.perceptual_cohort import import_keller_cohort
from opensmell.experimental.observation_core import export_observation_core

raw = import_keller_cohort(Path('data/synthetic_keller.csv').read_bytes(), rows=[1, 2],
    source=json.loads(Path('data/synthetic_keller_source.json').read_bytes()))
with Path('new-cohort.osmell').open('xb') as f: f.write(raw)
selected = json.loads(raw)['org.opensmell.experimental.perceptual-csv-cohort']['results']
for i, row in enumerate(selected):
    core = export_observation_core(raw, observation_id=row['observation_id'],
        result_index=1, odor_id='urn:caller:comparison:'+str(i))
    with Path('selected-'+('a' if i == 0 else 'b')+'.osmell').open('xb') as f: f.write(core)
    print(row['observation_id'])
```

Use those **two printed IDs** explicitly in the included passive recipe:

```sh
python prepare_comparison.py --cohort new-cohort.osmell --observation OBSERVATION_A 1 urn:caller:comparison:0 --observation OBSERVATION_B 1 urn:caller:comparison:1 --profile profiles/comparison.json --duration 1 --output comparison-original
```

The script requires two distinct Observation IDs (even if caller odor IDs differ)
and uses the new SDK composition and normal prepare_experiment. It creates
first/second/third trials in order A/B/A; the third is an intentional control
repeat, not a third observation or a new measurement. The illustrative profile
expects flower, unit rating, scale0..100, explicitly binds CH0 and declares0.1..5s.
Expected intensities are0.26/0.80/0.26. It supplies capabilities, not live identity
or calibration. Existing zero grass, absent pleasantness/wood and unknown tokens
remain in the retained sources, never filled with zero or implicitly mapped.

To prepare the same order yourself using the CLI above after composing the two
selected Core files, create the explicit CSV:

```python
import csv, json
from pathlib import Path
ids = [r['id'] for r in json.loads(Path('composed.osmell').read_bytes())['resources']]
with Path('trials.csv').open('x', newline='') as f:
    w = csv.writer(f); w.writerow(['trial_id', 'resource_id', 'duration', 'caller_note'])
    for name, rid in [('first', ids[0]), ('second', ids[1]), ('third', ids[0])]:
        w.writerow([name, rid, 1, 'explicit A/B/A order; no measured outcome'])
```

The convenience recipe and CLI may serialize the graph differently; each dossier
retains and hashes its own exact bytes. Their selections, projected values and
plans agree. Do not compare source serialization hashes as chemical identities.

## Move, then explicitly execute software

Move comparison-original to moved-comparison. Original graph/Core/profile paths
are no longer needed. With the npm packages reachable from this Node project:

```sh
node node_modules/@opensmell/graph-reader/experiment-cli.cjs moved-comparison --software-command-json '["/absolute/path/to/node","/absolute/path/to/kit/software/device.cjs"]' --expected-device-id opensmell-node-simulator-001 --output new-comparison-receipt.json
```

Expected states: completed/completed/completed. The consumer uses Node, no Python
runtime. No process is selected by the dossier. All composition, trial, mapping,
file/hash and frame checks finish before factory invocation; every live capability
is checked before first render. Existing output collision launches no child.
The ordinary Python run-experiment CLI/API also consumes the same dossier.

For explicit Stop through the installed Node API, use runPreparedExperiment with
stopRequested: r => r.steps[1].state === 'accepted', as in NODE_EXPERIMENT.md.
Stop/refusal/unknown halts the tail; acceptance alone is not completion. An observed
completion racing Stop is retained and still cancels later sends. Link close is
uncertainty, not Stop, physical shutoff or a measured odor. No automatic retry,
reconnection, persistent exactly-once or sandbox guarantee. New output/new run
means intentional new execution, not resume.

The optional native kit can instead explicitly select the compiled dry-load host
with --realtime --simulate-enable and expected identity
opensmell-esp32-dry-load-001. Follow NATIVE_BENCH.md first. Its included
try_native_experiment.cjs Stop/loss recipe works with these first/second/third IDs.
This is actual firmware source with fake IO, not physical hardware compatibility.
Compilation/BOARD_BUILD.md and human electrical evidence remain separate.

## Bounds and proof

1..16 unique selections, combined exact Core bytes<=4MiB and composed graph<=8MiB.
Each entire Core is retained separately; repeated embedded observation graphs
count each time. Select smaller upstream prepared inputs if necessary: no
truncation, deduplication of scientific identity or limit raising. Existing CSV
64KiB, profiles1MiB,16 trials/120s, plans8MiB each/16MiB combined and1024-byte frames
remain. Hashes/file snapshots establish consistency, not authentication or locks.
Supported Node interpreted values remain the conservative binary64 subset.

```sh
python -m build --wheel
python -m tools.verify_installed_node_experiment dist/opensmell-0.1.0-py3-none-any.whl --output new-installed-proof
```

The existing installed proof now also uses the actual packaged comparison recipe
and both CLI paths, two different observation selections, exact nested source
recovery/opaque large integer, moved dossier/original paths removed, complete/
Stop/unknown/deliberate software-wrapper refusal, late live mismatch/no render,
hash-consistent stale composition/plan/no child and output collisions. The native
kit verifier repeats it on the actual compiled source on existing Linux/Windows
runners. Python proof dependencies are inherited, not a new clean closure or
third-party adoption. Close this first comparison after installed/kit/CI proof;
do not expand source/profile/format catalogs or runtime diagnostics by default.
