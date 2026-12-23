# OpenSmell local developer-kit trial

Experimental development build, not a published release. Python 3.10+,
Node.js 22+ and npm are required. Extract into a **new directory**, then work
there. The archive contains only the declared synthetic CSV fixture, source
manifest, illustrative profile, software endpoint, local packages and trial scripts.
No external corpus, board command, flashing or odor diffusion is included.

For the installed Node-only Scent starter, install the two local npm packs as
below, then use `npx --no-install opensmell-init-scent-js my-scent`. Follow the
created README or NODE_SCENT_WORKSPACE.md: initialization only copies authored
inputs, a separate command prepares, and a third explicitly runs software.
No kit script/fixture paths or Python are needed for that Node path.

For the **Python-only quantitative walkthrough**, install the local wheel and its
normal dependencies (or use the optional clean offline installer below), then:

```sh
opensmell init-quantitative-workspace my-quantitative-workspace
```

Follow the generated `my-quantitative-workspace/README.md` and the included
`QUANTITATIVE_STARTER.md`: explicit CSV selection/cohort/table, three per-trial
policies, separately selected installed simulator and historical-data analysis.
No Node/npm, copied repository fixtures or optional scientific package is required
for that path. Initialization only copies declared synthetic inputs; it never
imports, plans or launches a process. The Node/npm requirements above apply to
the interlanguage kit trials, not this installed Python path.

The archive also includes `PERCEPTUAL_IMPORT.md`, a synthetic prepared
psychophysical CSV/declaration in `data/synthetic_keller*`, and
`profiles/perceptual.json`. After installation, try the separate passive entry:

```sh
opensmell import-keller data/synthetic_keller.csv --row 1 \
  --source data/synthetic_keller_source.json --output observation.osmell
opensmell inspect observation.osmell --json
```

For a separately obtained exact publisher workbook, the installed SDK now offers
`opensmell prepare-keller-reference FILE --output-directory NEW_DIRECTORY`.
Follow the included `INSTALLED_KELLER_REFERENCE.md`; no corpus is bundled or
downloaded. The historical `prepare_keller_reference.py` remains usable as an
independent standard-library script before SDK installation.

Follow `PERCEPTUAL_IMPORT.md` for selection, ratings, planning and software bench
limits. In its commands, use the kit paths above and `profiles/perceptual.json`
in place of `offline_perceptual_profile.json`. `try_kit.py` retains its categorical
cohort contract; it does not guess the kind of scientific input.

## Recover an experiment from its complete analysis JSON

After receiving an existing trial-analysis0.1 JSON, the installed Python SDK can
restore the original dossier, receipt, observations and bindings into a NEW path:

```sh
opensmell restore-analysis received-analysis.json --output-directory restored
```

Follow `ANALYSIS_RESTORE.md` and the generated README for passive reanalysis.
All original plan snapshots are required. No command is replayed; partial/unknown
receipt states remain separate from supplied data. CSV alone cannot recover the
originals. The same entry supports ordinary and per-trial Scent dossiers.

## Import selected electronic sensor records without rendering

SENSOR_IMPORT.md adds a separate passive installed SDK path with the authored
synthetic data/synthetic_gas_sensor.dat and its source declaration:

```sh
opensmell import-gas-sensor data/synthetic_gas_sensor.dat --batch 1 --rows 2 1 --source data/synthetic_gas_sensor_source.json --output sensors.osmell
node node_modules/@opensmell/graph-reader/cli.cjs sensors.osmell --copy transferred.osmell
opensmell extract-gas-sensor-record transferred.osmell --row 2 --output selected-line.dat
opensmell sensor-feature-table transferred.osmell --output features.csv
```

Node reports partial/exit3 for opaque sensor features/numeric limits and
transfers exact bytes. Only chosen source lines are recoverable; the complete
input is fingerprinted, not embedded. No rating conversion, mapping, sensor/odor
classification, hardware action or measured outcome follows from this import.
The feature CSV retains128 original value tokens per Observation, provenance
hashes and unspecified feature units; keep the graph for unknowns/source recovery.
The same import entry accepts an explicit caller UCI270 batch and source declaration;
source acquisition/terms remain separate. Follow SENSOR_IMPORT.md for limits,
provenance and the outside-checkout verification command.

## Persistent quantitative comparison workspace

After installing the local wheel, choose an explicit reference duration and a
NEW output directory:

```sh
python try_kit.py --comparison --duration .1 --output-directory my-comparison
```

This passive entry retains editable inputs, original synthetic CSV/declaration,
two selected observations, explicit A/B/A choices, CH0 profile, fixed dossier and
README. It does not launch Node or an endpoint; the installed Python SDK suffices.
The declared fixture/profile gives0.26/0.80/0.26. The third command repeat has no
new Observation. The profile is illustrative, without calibration or odor claims.

For a separate complete software walkthrough, install both local npm SDKs too
and explicitly select simulation with a different NEW directory:

```sh
python try_kit.py --comparison --duration .1 --simulate --output-directory my-software-comparison
```

The fixed kit Python and Node software endpoints run separately. reports/ retains
their distinct receipts; analysis/python and analysis/node retain JSON/CSV with
identical historical numeric rows and counts4/2/0. Analysis is intentionally
partial because the third trial has no associated Observation. These supplied
historical values are not new outcomes measured from either software run. Both
analyses are views of the same data; use one view for later analysis instead of
counting them as independent observations.

The whole workspace can move and its retained Node receipt can be reanalyzed
using the README command. Existing directories refuse before simulation; this is
not a resume command. Invalid durations or changed kit inputs refuse before a
workspace is created. A later write/execution failure leaves incomplete plus the
available evidence. No automatic retry, reconnect or physical IO. Simulation
requires Node and the installed local packages; a passive workspace needs neither.
The reference mode selects bundled synthetic rows1/2/result1 and a fixed explicit
policy. To use your own existing Observation graph through the SAME entry:

```sh
python try_kit.py --comparison --graph my-observations.osmell --profile my-profile.json --observation OBSERVATION_A RESULT_INDEX_A urn:caller:A --observation OBSERVATION_B RESULT_INDEX_B urn:caller:B --duration .1 --output-directory my-caller-comparison
```

Both Observation IDs, zero-based result indices and caller-owned odor IDs are
explicit. The two Observations must differ. The profile declares units/scales and
channels; no identities, missing values or measurement outcomes are inferred.
Add --simulate only to intentionally run the fixed software endpoints. Exact
caller graph/profile, choices and unknowns stay retained; after moving the
workspace, use its README for passive reanalysis. Counts depend on supplied
Observations (all their results), not just the selected plan result. See
COMPARISON.md for bounds, source recovery, refusal and recomposition.

### Start with your own prepared quantitative CSV

The same comparison entry also imports two explicitly chosen records directly,
without a setup script. Use the existing prepared Keller/Vosshall column contract
and a source declaration; no arbitrary CSV/Excel dialect is inferred:

```sh
python try_kit.py --comparison --csv my-ratings.csv --source my-source.json --profile my-profile.json --csv-selection 2 1 urn:caller:B --csv-selection 1 1 urn:caller:A --duration .1 --output-directory my-csv-comparison
```

Each triple is one-based logical record, zero-based result index, caller odor ID.
Supply exactly two distinct records and an explicit compatible profile; result1
is an example, never a fallback. Selected refusals/unmeasured mapping errors abort
before output/software. The whole exact CSV and declaration, including unselected
invalid records and unknown fields, are retained. This is not a redacted export.
Add --simulate only for the fixed Python/Node software endpoints. Historical
analysis is separate from execution and its counts depend on the supplied data.
Use the generated README to move/reanalyze/reimport into NEW output after edits.
COMPARISON.md documents512KiB CSV/1MiB declaration and the existing composition,
dossier, duration and live capability bounds. Older CSV mode remains categorical.

## Optional offline target

If this archive includes `install_offline.py` and `offline-requirements.txt`,
follow `OFFLINE_INSTALL.md`: the manifest explicitly selects CPython3.12/Linux
x86_64/glibc>=2.28 or Windows x64. Run
`python install_offline.py --venv .venv` instead of the pip command below,
then activate that venv (Windows: `.venv\Scripts\Activate.ps1`) and install the
two local npm packages offline only for the interlanguage trials.
Python/venv and Node/npm must already be installed. The ordinary kit below has
no bundled Python dependency closure.

## Install and try

```sh
python -m venv .venv
# Activate .venv using your platform's normal command.
python -m pip install packages/opensmell-0.1.0-py3-none-any.whl
npm install --offline --ignore-scripts --no-save --no-audit --no-fund --package-lock=false ./packages/opensmell-graph-reader-0.1.0-experimental.0.tgz ./packages/opensmell-lifecycle-client-0.1.0-experimental.0.tgz
python try_kit.py --report first-trial.json
```

Python installation may download `jsonschema` and its dependencies from your
configured package index. These dependencies are **not** in this archive;
for an offline installation, prepare your own dependency wheelhouse first.
The JavaScript package has no dependencies and installs from the local tarball.
CI tests with Python dependencies already available in the test environment.

The installed CLI also provides `opensmell lifecycle-trial` for an explicit
five-second offline-plan artifact, trusted software command, expected identity
and new checkpointed report. Follow `LIFECYCLE_TRIAL.md` for the complete
adapter-author entry; use this kit's `software/device.cjs` or
`software/python_device.py` for the reference endpoints. The native sketch is
built separately and is not included as an executable in this kit. Source data
never chooses an endpoint or sends a command by itself.

Expected result: `result: "passed"`, two accepted CSV records, two explicit
refusals (invalid label and absent record), byte-identical JavaScript graph
transfer, original Core recovery, and different five-second passive plans:

| CSV data record | Plan | Software observations, Python and Node |
| --- | --- | --- |
| 1 | channel 0 at 0.25 | completed / stopped / unknown after disconnect |
| 3 | channel 1 at 0.6 | completed / stopped / unknown after disconnect |

The report retains raw batch/source context, JS inspection, passive plans and
correlated software observations. It is created exclusively; use a new report
name for another trial. Intermediate artifacts are temporary. The trial checks
manifest hashes before using the included bytes. A changed/missing kit file
fails; the manifest is not a signature or authenticated provenance record.
The scripts execute the included trusted Node software endpoint without a sandbox.

## Explore the installed tools

```sh
python -m opensmell --help
node_modules/.bin/opensmell-inspect-js --help
```

The trial calls the installed Python CLI and JavaScript API from another temporary
directory, with no source-checkout or app imports. To keep individual artifacts,
follow the same `import-odornet-batch`, `extract-csv-record`, `bridge-core`,
`plan` and `extract-core` commands described in the repository guides.

If this optional archive includes NATIVE_QUANTITATIVE.md, follow it to prepare
an explicit CH0 quantitative dossier and run it against the locally compiled
dry-load sketch with installed Node. Completion/Stop/unknown/refusal are software
evidence; the separate mock PWM trace is not a physical or odor measurement.

If BOARD_BUILD.md is included, its separate explicit PlatformIO entry compiles
the actual ESP32 dry-load target and retains binary/source hashes for a future
manual bench record. It never uploads, opens a port or executes firmware.

## Compare explicit quantitative observations

Follow COMPARISON.md and profiles/comparison.json for two supplied observations,
explicit result/Core selections and an ordinary portable A/B/A dossier. The new
installed combine-core-selections CLI/API retains complete sources; the existing
Node/Python consumers check every selection before choosing software execution.
No measured output, identity join or calibration is inferred.

## Prepared quantitative dossiers in installed Node

After both npm packages are installed, follow NODE_EXPERIMENT.md for the
installed opensmell-run-experiment-js entry. It accepts a moved Python-prepared
Core quantitative projection dossier0.1/0.2, revalidates all trials before a lazy
software client and preserves exact source/profile/plan bytes and caller trial IDs.
Semantic/ordinary graph-only dossiers refuse; no fallback or physical output.

## Explicit Node-only quantitative planning

After the local JavaScript package is installed, follow `NODE_PLANNING.md`:

```sh
node node_modules/@opensmell/graph-reader/plan-cli.cjs data/core_perceptual_only.osmell --representation-index 0 --profile data/core_perceptual_profile.json --duration 5 --output node-plan.json
```

Planning does not need Python or launch an endpoint. It retains exact Core data,
including opaque numeric tokens; Python's normal frame/lifecycle boundary can
check the plan before a separately chosen software run. No physical result is
inferred from quantitative data or channel choices.

To try the complete Node-only software cycle with both local packages installed:

```sh
node try_core.cjs data/core_perceptual_only.osmell data/core_perceptual_profile.json 0 '["/absolute/path/to/node","/absolute/path/to/kit/software/device.cjs"]' opensmell-node-simulator-001 node-software-proof
```

Choose the trusted Node executable and simulator paths yourself. The new directory
contains original plans and separate completion/Stop/unknown software receipts.
See `NODE_PLANNING.md` for bounds, failure handling and the absence of physical
validation. No Python process participates in this walkthrough.

## What the result means

`data/source.json` declares Apache-2.0 handwritten pipeline data. Present/absent/
unknown labels are deliberately synthetic, not OdorNet observations or chemical
measurements. Raw cells and unknown fields are retained. The semantic profile
uses illustrative channel bindings and supplied capabilities. The source manifest,
local-build metadata and hashes identify declarations/bytes, not authenticity.

The JavaScript reader supports a limited Generic ResourceGraph 0.1 profile;
partial results retain opaque content and original numeric tokens. It does not
validate every representation or interpret the CSV batch. Python imports the
CSV and plans supported graph content. Neither tool infers scientific equivalence.
A plan is separate from acceptance; software completion is separate from physical
execution and a measured odor outcome. There is no hardware or third-party
compatibility/adoption evidence. ESP32 manual bench observations remain separate.

The project source/code license is in `LICENSE`; the data fixture's declaration
is in `data/source.json`. No stable SDK, npm/PyPI publication or release is implied.

The installed JavaScript lifecycle client also consumes each explicit plan and
records completed/stopped/unknown against both included software endpoints.
These observations are retained as `javascript_client_observations` beside the
Python-client observations. Both JavaScript packages are installed in one npm
command so neither local dependency is pruned as extraneous.

## Use your own selected cohort

Keep included kit files unchanged. Supply a small OdorNet-shaped CSV (8 MiB max),
source/license declaration and mapping profile (1 MiB each) from another directory:

```sh
python try_kit.py --csv /absolute/path/my.csv --source /absolute/path/source.json --rows 1 3 9 --profile /absolute/path/profile.json --report plans.json
```

Custom-input mode is passive: rows keep import/planning refusals rather than
being silently dropped. Add `--simulate` and choose a **new** report path to try
eligible rows with both clients against both included software endpoints. This
requires the profile to support the 0.1s/5s demonstration durations and channels
0–2. All planning/preflight completes first. A software failure stops later
attempts and remains unknown without retry. Exit 3 means retained per-row refusals;
0 means all rows planned/verified, 1 failure, 2 usage/I/O error.

Reports are reserved exclusively before work and checkpointed around simulation.
An incomplete report is not success and must not be retried automatically. It
contains selected raw values, graph/plan snapshots and supplied declarations;
full CSV bytes are not embedded. Hashes do not authenticate the source. The same
CSV/source/profile options are required together; select 1–1000 unique positive
one-based data-record indexes. The selected order is retained.


Offline protocol export is available through the installed `opensmell encode-frame`
command. See `PROTOCOL_FRAMES.md` and the included
`profiles/esp32-led-capabilities.json`. It generates data only, never sends to a
board, and does not establish acceptance/execution or an odor outcome.


Use the installed `opensmell replay-frame frame.json --native-host /absolute/path/to/host --output native-transcript.json`
entry to try your own export with a native harness you explicitly trust. See
`NATIVE_REPLAY.md`. The kit does not ship an executable. This launches software,
records native acceptance/refusal and fake outputs, and never accesses a board.


## Caller-owned graphs

`python try_kit.py --graph /path/to/input.osmell --resource-id ID --profile /path/to/profile.json --report graph-trial.json`
runs the common passive installed reader/plan path for categorical or perceptual
graphs. Explicit `--simulate` adds fixed Python/Node software trials only.
See `CALLER_GRAPH.md` for snapshots, refusals and limits.

## Optional structural graph analysis

`opensmell reference-graph caller.osmell --output-directory new-bundle` exports
known references with exact source and explicit partial coverage. Follow
`REFERENCE_GRAPH.md` and the included `inspect_reference_graph.py` to read it
with optional NetworkX3.4.2. This analysis dependency is not in the default SDK
or offline kit closure. No device command or chemical equivalence is inferred.

## Optional molecular scientific consumer

`RDKIT_MOLECULE.md`, `analyze_molecule.py` and `read_molecule_sdf.py` provide an
explicit selected-Molecule workflow from your own graph to RDKit/SDF and a
separate computation report, preserving the source exactly. RDKit2025.9.6 must
be installed separately; it is not part of the default SDK/offline closure. No
chemical identity join, source rewriting or odor result is inferred.

`SCIENTIFIC_PLAN_TRIAL.md` and `science_to_plan.py` extend this to an explicitly
linked molecule/observation and a separate passive SDK mapping plan. Both source
and profile bytes are retained; RDKit computations do not choose channels.

Use [SOFTWARE_SEQUENCE.md](SOFTWARE_SEQUENCE.md) to run explicit plans in order
through the installed CLI, retain per-step receipts, and try cooperative Stop
with the standalone installed-SDK consumer. Software only; no physical output proof.

Use `opensmell prepare-experiment data/trials.csv --graph data/multisource_diphenyl_ether.osmell --profile profiles/perceptual.json --output-directory my-experiment`
to compile an explicit ordered trial table passively; see [EXPERIMENT_TABLE.md](EXPERIMENT_TABLE.md).

Optional actual LSL software markers: see [LSL_MARKERS.md](LSL_MARKERS.md).
The copied scripts use explicit optional dependencies, which are not bundled or
required by this kit; no physical onset or acquisition-device compatibility is claimed.

For an explicitly selected Core semantic representation without chemical data,
use `opensmell plan-core data/core_semantic_only.osmell --representation-index 0 --profile profiles/semantic.json --duration 0.1 --output selected-core-plan.json`.
See [CORE_PLANNING.md](CORE_PLANNING.md) for preservation, refusal and separate execution.

For a smaller Python-only workspace using installed wheel resources, see
[WHEEL_STARTER.md](WHEEL_STARTER.md). `opensmell init-workspace my-first-workspace`
creates passive synthetic inputs; the installed software simulator is chosen separately.

If explicitly built with `--native-arduinojson`, this archive also contains
[NATIVE_BENCH.md](NATIVE_BENCH.md): compile the actual dry-load sketch with a
chosen local C++ compiler, then use the installed SDK separately. The optional
source bundle has no physical/flash backend; ordinary archives omit it.

For a reusable lazy transport factory and the installed explicit human serial
sequence entry, see [TRANSPORT_SEQUENCES.md](TRANSPORT_SEQUENCES.md). The source
recipe never authorizes autonomous physical commands; verification uses owned
pseudo-terminals only. Existing software sequence commands remain unchanged.

For a whole caller-ordered prepared dossier, see [RUN_EXPERIMENT.md](RUN_EXPERIMENT.md).

For passive receipt/observation joins and CSV analysis, see [TRIAL_ANALYSIS.md](TRIAL_ANALYSIS.md).

For explicit quantitative Core selection, see [CORE_PERCEPTUAL.md](CORE_PERCEPTUAL.md).

For a selected observation/result export to Core and exact source recovery, see [OBSERVATION_CORE.md](OBSERVATION_CORE.md).

SENSOR_BASELINE.md adds an optional pinned scikit-learn historical class baseline.
Use prepare_sensor_analysis.py then sensor_baseline.py on explicit train/test
graph/CSV pairs; source retention, train-only scaling and moved reanalysis are
shown there. The optional scientific wheels are separate from the closed SDK kit.

LSL_NUMERIC.md adds an optional explicit numeric stream capture, independent
authored software source and passive moved-record CSV export without pylsl/SDK.
Use lsl_numeric_capture.py with data/lsl_numeric_contract.json; units and raw
timestamps remain declared/separate, not synchronized or calibrated measurements.

## Turn a retained numeric sample into an SDK graph

After the explicit LSL capture recipe, follow `LSL_NUMERIC_OBSERVATIONS.md`:
`lsl_numeric_observations.py project` requires a record-bound sample/channel/
property/unit/origin policy, then `table` and `recover-capture` work from a moved
graph without LSL. Existing SDK models carry a deliberately opaque numeric
application result; no perceptual rating or stimulus is inferred.

## Associate numeric observations with existing trial receipts

`NUMERIC_TRIAL_ANALYSIS.md` shows the copied `numeric_trial_analysis.py` entry:
explicit dossier/receipt/numeric graph/ID bindings -> source-retaining bundle,
numeric and trial CSV, then moved passive reanalysis. It never launches software
or infers association from clocks. Ambiguous bindings are excluded and reported;
completion never creates a measurement. The existing SDK analysis stays unchanged.

## Use the scientific sensor model from Node

After the separate optional Python baseline preparation, run
`node sensor_predict.cjs /caller/baseline --output-directory /caller/node-predictions`.
Keep `sensor_json.cjs` beside it. `NODE_SENSOR_PREDICTIONS.md` explains the
Node-only CLI, new-vector CommonJS API, moved source-retaining repeat, disagreement
and refusal behavior. No npm, Python, sklearn, fitting or device access in the
consumer; no odor-prediction or scientific performance guarantee.

## Try an authored mixture without supplying initial data

After wheel installation, run
`python try_kit.py --mixture --output-directory my-mixture`.
This passive persistent workspace uses wholly authored component/Observation
fixtures, not relabeled scientific data or physical measurements. Edit its
explicit choices and reprepare into a NEW directory using --input-directory.
Optional --verify-node checks only fixed reader opaque transfer after local npm
installation; it is separate from preparation and never sends a device command.
See MIXTURE_WORKSPACE.md for moved recovery, bounds and limitations.

## Import an explicit historical MPEG-V Scent description

With the wheel installed, run
`opensmell import-mpegv-scent data/authored-scent.xml --source data/authored-scent-source.json --effect authored_a --output effects.osmell`.
MPEGV_SCENT.md explains the narrow2010 flat/untimed profile, full XML recovery,
optional opaque Node exchange and refusals. The effect is intent, not a device
command or measured odor, and this is not full MPEG-V conformance.

## Explicit Scent application plan

See SCENT_PLAN.md for installed prepare-scent-plan, exact source/policy recovery
and separately requested Python/Node software completion. No odor outcome inferred.

## Scent policy comparison dossier

See SCENT_COMPARISON.md for export-scent-plan and the SDK-only A/B/A recipe,
normal run-experiment, moved source/policy recovery and separate software receipts.

## Supplied observations for a Scent comparison

See SCENT_WORKSPACE.md and scent_workspace.py for passive preparation, separately
supplied receipts and moved reanalysis with exact caller inputs. Included values
are wholly authored software fixtures, not measurements elicited by execution.

## Consume a retained Scent dossier with Node

For a first Node-only software run, use the bundled data/authored-scent-dossier
and the two locally installed npm packages; no Python preparation is required.
NODE_SCENT_EXPERIMENTS.md shows the same installed
Node experiment CLI on the moved source-retaining Scent-literal dossier. The
independent consumer verifies XML namespaces/projection, explicit policy/commands
and every trial before transport. No Python is needed in that consumer; source
intensity/timing never supplies command values. Completion/Stop/unknown software
receipts stay separate from the caller's historical observations and measurements.

For a custom Node-only Scent comparison, follow `NODE_SCENT_EXPERIMENTS.md`: `prepare_scent_comparison.cjs` passively compiles explicit graph/A/B policies into a new dossier, then the existing installed experiment CLI can run it on the separately chosen software endpoint. No Python in this path; no physical or olfactory result.
