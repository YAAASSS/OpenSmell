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
is proposed in [Draft RFC-0018](https://github.com/YAAASSS/OpenSmell/blob/main/rfcs/RFC-0018.md), not a new normative format.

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

The kit's normal entry now creates a persistent reference workspace without
copying the setup code below:

```sh
python try_kit.py --comparison --duration .1 --output-directory new-comparison
python try_kit.py --comparison --duration .1 --simulate --output-directory new-software-comparison
```

Choose one fresh directory per invocation. Preparation is passive and requires
only the installed Python wheel. Explicit --simulate also requires both local npm
SDKs and Node; it adds separate software receipts plus passive analyses with the
same historical numeric CSV4/2/0. Inputs, fixed dossier, reports/analysis and an
English README stay available and the whole workspace can move. Third trial
repeat supplies no Observation; partial analysis is expected. Failed later IO
leaves incomplete evidence; no resume, overwrite, hardware or measured odor claim.
This reference entry uses bundled synthetic rows1/2/result1 and the illustrative
CH0 policy; the caller-owned path below uses explicit graph/result/profile choices.

### Start directly from a prepared quantitative CSV

Use this path when your source already follows the documented prepared
Keller/Vosshall-shaped quantitative CSV contract (not arbitrary CSV or Excel):

```sh
python try_kit.py --comparison --csv my-ratings.csv --source my-source.json --profile my-profile.json --csv-selection 2 1 urn:caller:B --csv-selection 1 1 urn:caller:A --duration .1 --output-directory my-csv-comparison
```

Each --csv-selection is **one-based logical data record, zero-based result index,
caller-owned odor ID**. Supply exactly two distinct positive records. The example
chooses records2 then1 and explicitly selects result1; it is not a default index.
Inspect your input contract/results before selecting them. The existing importer
creates occurrence IDs for those exact records/bytes/declaration; no identity
matching or fallback chooses them. A/B/A trial order and the third unassociated
repeat remain explicit. Add --simulate only for separately selected fixed Python/
Node software runs after local npm installation. Preparation needs only Python.

--csv and --source together select the existing prepared quantitative importer
only in --comparison mode. Older CSV/OdorNet, graph and reference paths retain
their behavior. Do not mix --rows, --observation, --graph, --resource-id or --report
with this path; the two triples contain its record/result/odor choices.

CSV input is bounded to512KiB, raw source declaration to1MiB; existing source,
cohort2MiB, composition4MiB sources/8MiB graph, profile/dossier/frame/live/duration
bounds remain. A selected missing/refused record aborts with its record/error
before workspace creation or software. An accepted unmeasured Observation can
still refuse the requested result/mapping. Invalid units/scales, categorical
result selections, collisions and malformed inputs never trigger auto fallback.
Use the existing explicit streaming selector first for a larger source.

inputs/original.csv retains the **entire exact CSV**, including unselected or
invalid records, not a redacted export. inputs/source.json retains the exact
declaration (including unknown fields); inputs/observations.osmell retains the
normal cohort import, provenance, outcomes and raw context. workspace.json adds
csv_selections alongside the actual Observation/result/odor choices. The fixed
dossier and optional separate receipts/analysis use the existing paths. Analysis
includes all results of each associated Observation, not only its plan result;
counts depend on the caller input. Missing, declared zero and unknown category
cells are not imputed, converted or merged. No new measurement follows completion.

Move the whole workspace and remove the original input paths. Reanalyze either
receipt using its README command, or recover the original whole CSV passively:

```sh
opensmell extract-keller-source my-csv-comparison/inputs/observations.osmell --output recovered.csv
```

After editing retained CSV/declaration/profile, rerun the normal entry on those
inputs with the explicit triples into a NEW workspace. Editing the CSV does not
mutate the existing composed graph or dossier. The generated README includes
both CSV reimport and graph recomposition commands. A later write/live execution
failure may leave incomplete evidence; no overwrite, reconnect, retry or resume.

#### Reproduce the separate pinned scientific source proof

From the source checkout, explicitly supply an ordinary/native kit archive and
the exact local publisher workbook already documented by INSTALLED_KELLER_REFERENCE.md:

```sh
python -m tools.verify_csv_comparison_publisher dist/kit.zip --workbook /caller/12868_2016_287_MOESM1_ESM.xlsx --output /new/local-evidence
```

This verifier freshly installs the local wheel/npm packages outside the checkout,
prepares source indices2500/2504 through the installed pinned-workbook CLI, then
uses the NORMAL caller CSV comparison entry. No input graph is prepared by copied
setup code. Expected CH0 plans0.26/0.39/0.26, historical counts8/5/0, both software
receipts, same passive numeric CSV, exact whole CSV/declaration, removal of original
preparation, move/recovery/reanalysis. Its output contains caller-supplied data;
keep it local unless separately authorized to redistribute. It never fetches or
embeds the workbook in the kit. Python build dependencies are inherited; this is
not a new clean dependency-closure, hardware or independent adoption claim.
CI uses declared synthetic inputs separately and never downloads this corpus.

### Use your own observation graph through the same entry

No copied setup program is needed when you already have an Observation graph:

```sh
python try_kit.py --comparison --graph my-observations.osmell --profile my-profile.json --observation OBSERVATION_A RESULT_INDEX_A urn:caller:comparison:A --observation OBSERVATION_B RESULT_INDEX_B urn:caller:comparison:B --duration .1 --output-directory my-comparison
```

Replace both IDs and zero-based result indices explicitly; the two Observation
IDs must differ. Each selected result must use perceptual measurements0.1. The
caller-owned odor IDs name projections, not inferred chemical or participant
identities. The supplied profile must declare the selected properties, units,
scales, channels and duration capabilities. Nothing guesses these from labels.
Do not add --resource-id, CSV options or --report; those retain their older modes.
Add --simulate only for intentional runs of the fixed Python/Node software
endpoints after installing the local npm SDKs. Source data cannot choose a port,
executable or transport. Live endpoint constraints still apply; a profile that
prepares offline may be refused by either separately selected simulator.

This path retains exact original graph/profile bytes in inputs/, explicit
selection triples in workspace.json, the source-retaining composed graph, trial
CSV, one-use associations, fixed dossier and an English README. Graph input is
bounded to2MiB, profile to1MiB; existing composition4MiB sources/8MiB graph,
dossier/plan/frame/duration bounds apply without truncation. All selections and
plans are validated before output reservation or software creation. A later
IO/live execution failure leaves incomplete evidence; no retry or resume.

The first two trials are associated with their supplied historical Observations;
the third intentionally repeats A without inventing a new measurement. Analysis
retains **all supplied results of each associated Observation**, not only the
result selected for planning. Counts and numeric values therefore depend on the
caller graph;4/2/0 and0.26/0.80 are reference-fixture expectations only. The two
software receipts yield two views of the same historical data, not independent
measured outcomes. Unknowns, absence, declared zero and unit/scale context remain.

Move the whole workspace, remove the original input paths, and use its README's
analyze-experiment command on either retained receipt. For changed original data,
rerun this normal entry with the retained inputs/observations.osmell and explicit
selection triples into a NEW workspace. Editing the original graph alone does
not change inputs/composed.osmell or the fixed dossier. Recomposition must be
explicit. The lower-level prepare_comparison.py recipe below remains available
and shares the same installed composition/preparation APIs.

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

## Analyze separately supplied observations

Keep new-cohort.osmell from the preparation example as the separately supplied
historical data to analyze. It can predate execution; these bindings are caller
associations, not fresh measurements caused by the run. Use the same two printed
Observation IDs explicitly, once each, in associations.csv:

```csv
trial_id,observation_id,caller_note
first,OBSERVATION_A,historical source A
second,OBSERVATION_B,historical source B
```

The installed passive entry accepts either the Node receipt above or a normal
Python run-experiment receipt for this exact moved dossier:

```sh
opensmell analyze-experiment moved-comparison --report new-comparison-receipt.json --observations new-cohort.osmell --bindings associations.csv --output-directory new-comparison-analysis
```

Expected: exit3/status partial, numeric measurement counts4/2/0 and third trial
without an associated Observation. Those counts include all supported separately
supplied results, not just flower used by the mapping. A repeated command is not
a third measurement. Binding Observation A again to third is ambiguous; all its
competing associations are retained but excluded, giving counts0/2/0. Do not copy
an old Observation or invent a new ID to claim a new measured outcome.

The output JSON retains exact Node/Python receipt bytes, dossier/input snapshots,
observation graph and binding records; measurements.csv retains original numeric
values, scales, units and receipt states in trial order. Completed Node and Python
runs produce the same historical measurement CSV. Stop, unknown, rejected and
not_attempted states remain attached to the supplied data; they never generate
observations. Stale receipt/plan/dossier mismatches refuse before output creation;
existing output is preserved. No child/transport is launched for analysis. See
TRIAL_ANALYSIS.md in the archive or [the source guide](https://github.com/YAAASSS/OpenSmell/blob/main/docs/trial-analysis.md).

## Optional pinned publisher comparison

A caller-supplied exact publisher workbook can use the same path; neither kit nor
CI downloads or redistributes that corpus. Follow INSTALLED_KELLER_REFERENCE.md
for source/provenance and the installed bounded preparer. On2026-12-02 this path
was actually tried with workbook SHA256
`efcb1b07558431c869c5578abcd3fa1e4405a38cc68a8b1c1621594c673d9f62`:

```sh
opensmell prepare-keller-reference /caller/publisher.xlsx --observations 2500 2504 --output-directory new-publisher-input
opensmell import-keller-cohort new-publisher-input/observations.csv --rows 1 2 --source new-publisher-input/source.json --output new-publisher-cohort.osmell
```

These are zero-based source observations2500/2504 (worksheet rows2504/2508),
prepared CSV records1/2. Their explicitly present flower ratings are26/39. Source
observation2501 has absent flower and must not be substituted as numeric zero.
Inspect and select actual observation IDs; for this fixed cohort the quantitative
result is index1, as in the synthetic setup above:

```python
import json
from pathlib import Path
for row in json.loads(Path('new-publisher-cohort.osmell').read_bytes())['org.opensmell.experimental.perceptual-csv-cohort']['results']:
    print(row['observation_id'])
```

Pass those two printed IDs explicitly to the same passive recipe:

```sh
python prepare_comparison.py --cohort new-publisher-cohort.osmell --observation OBSERVATION_2500 1 urn:caller:publisher:2500 --observation OBSERVATION_2504 1 urn:caller:publisher:2504 --profile profiles/comparison.json --duration 1 --output new-publisher-comparison
```

Move and explicitly execute that dossier as above. The profile is a caller's
illustrative rating0..100 -> CH0 policy, not a publisher hardware map.
Expected A/B/A commands are0.26/0.39/0.26. The source CSV observed in this run has
SHA256 `88971dd541694fdd94453b48e917c3c204b995062157baaa10a00aea364e773b`.

The actual extracted-kit installed trial recovered both exact original cohort
and prepared CSV from the retained Core exports, removed the caller input copies,
and observed Python/Node completion, Node Stop and uncertain tail on the real
native source host. A separate deterministic replay observed mock PWM66/99 then
zero, distinct from receipt telemetry. The archive's normal pinned headers/compiler
path was used; Node ran without Python on PATH. This is a local inherited-dependency
software proof, not a new clean environment, physical/electrical/olfactory result,
statistical comparison, source authentication or third-party adoption. Source
ratings are supplied historical observations; new software receipts create no
new measurement. No publisher data is added to the repository or kit.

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
