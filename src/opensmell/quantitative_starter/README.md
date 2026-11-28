# Quantitative software workspace (experimental)

Created passively by `opensmell init-quantitative-workspace`. No import, plan,
child process or device connection has run. Only the installed SDK and its normal
dependencies are required; no checkout, Node, browser or scientific package.

All CSV ratings, subjects and identifiers are authored synthetic declarations,
not participant observations or an external dataset. Profiles are illustrative
software channel choices, not calibrated odor mappings. No physical output or
olfactory result is established by this example or its simulator receipts.

## Select data, inspect outcomes, then prepare

From this directory, with the SDK's Python environment active:

```sh
opensmell select-keller-csv observations.csv --source source.json --rows 2 1 3 4 --output-directory selected
opensmell import-keller-cohort selected/observations.csv --source selected/source.json --rows 1 2 3 4 --output cohort.osmell
opensmell observation-table cohort.osmell --output table.json
opensmell prepare-experiment trials.csv --graph cohort.osmell --trial-profiles profiles.json --output-directory experiment
```

Expected: selected records retain original order mapping **2,1,3,4**. The cohort
has **3 accepted, 1 refused**; accepted includes an unmeasured observation.
Exit0 from cohort import means a graph was produced, not that all rows are valid.
`table.json` contains **3 observations, 6 numeric measurements**, including zero
grass for original record1. Blank pleasantness/wood stay absent; unmeasured
original record3 contributes no numeric row. Original record4 contains flower101
outside the declared 0..100 scale and is retained as an explicit refusal.
Unknown source fields, raw cells and categorical tokens remain retained.

`trials.csv` explicitly chooses original record1, original record2, then repeats
record1. Durations are **5s,0.1s,0.2s**. `profiles.json` selects all and only those
trial IDs: first/third CH0=.26,CH1=0,CH2=.89; second swaps the flower/grass
channel policy, giving CH0=.2,CH1=.8. Inspect channel IDs, not array order.
The mapper does not create absent measurements. The unmeasured/refused records
are not trial choices; no automatic eligibility policy or missing-value fill.

Preparation creates a passive portable dossier0.2 (`execution:not_attempted`).
It retains exact graph/trial/profile bytes and recomputable plans. Initialization
itself creates no selection, graph, table, plan or dossier.

## Separately choose the installed software simulator

```sh
opensmell run-experiment experiment --software-command-json '["python","-I","-m","opensmell","simulate-device"]' --expected-device-id opensmell-local-simulator-001 --action complete --output completed.json
opensmell run-experiment experiment --software-command-json '["python","-I","-m","opensmell","simulate-device"]' --expected-device-id opensmell-local-simulator-001 --action stop-first --output stopped.json
opensmell lifecycle-trial experiment/plan-001.json --software-command-json '["python","-I","-m","opensmell","simulate-device"]' --expected-device-id opensmell-local-simulator-001 --output lifecycle.json
```

These are independent, explicitly selected software runs; the second command is
not a Stop sent to the first completed run. `python` must resolve to the environment
containing the SDK; use its absolute path inside the JSON array when necessary.
Arguments are passed without a shell. The simulator has no serial/GPIO/network
backend or physical mode.

Expected: `completed.json` has three `completed` steps in trial order;
`stopped.json` has `stopped,not_attempted,not_attempted`. `lifecycle.json` has
`status:passed`: completion, cooperative Stop, and `unknown` after deliberately
closing an active link, using the explicit five-second first plan and a declared
0.1s completion derivative. Accepted is not completed; link loss is not Stop or
evidence that output ceased. No automatic retry/reconnect/resume occurs. Request
IDs cannot be reused within a session. Cooperative Stop is not emergency Stop.

## Keep provenance and make edits explicitly

The separate `associations.csv` explicitly binds first/second to the corresponding
historical synthetic observations and third to the unmeasured observation. These
are caller-declared associations to **input data that predate the software run**,
not newly observed trial outcomes, stimulus equivalence, synchronization or
causation. No association is inferred from command completion or coincident IDs.

```sh
opensmell analyze-experiment experiment --report completed.json --observations cohort.osmell --bindings associations.csv --output-directory analysis
```

Expected **exit0/status:joined**, with usable `analysis.json`, `trials.csv` and
`measurements.csv`: three completed trial receipts, measurement counts **4,2,0**,
and six numeric rows overall. Third's explicitly supplied observation has no
numeric measurements; its categorical context is projected separately. Completion
does not fill it with zero or create measurements. `joined` means complete
coverage within this projection, not successful measurement or odor reproduction.
Unknown/source context remains in the JSON snapshots. CSV numeric rows retain
units/scales, binding context and receipt state; no averaging or conversion runs.
Choose appropriate CSV
types/import settings for caller strings; no scientific package is required.

```sh
opensmell extract-keller-source cohort.osmell --output recovered-selection.csv
```

This recovers the exact **small selected CSV**, including the invalid row. The
selector records the observed whole-input fingerprint and original-row mapping,
not a recoverable full-input snapshot or an authenticated source. In this starter
all four rows were selected; a larger user's unselected rows are not retained.
Source/license/subject/CID declarations remain unverified. The table and dossier
retain source context; they do not prove measurement or reproduction.

The fixed trial resource IDs bind the exact packaged CSV basename/bytes, source
declaration and documented selection order. If any of these change, re-import,
inspect the accepted `observation_id` entries in the cohort context and explicitly
choose your trial IDs, resource IDs, durations and profiles before repreparing
into a new directory. Reselect explicit observation associations for analysis too.
Do not reset inputs to make a stale table appear current.
There is no automatic profile/resource inference or template catalog.

Every workspace, output file and directory must be new; existing content is never
overwritten or merged. A later I/O failure can leave incomplete output. Original
template hashes/lengths in `workspace.json` identify packaged bytes, not signatures
or continuing approval of edits. Dossier loading verifies retained plans before
opening a separately chosen transport, including hash-consistent stale policies.

Existing bounds independently apply: selector1GiB/64KiB per logical record,
100 selected records/512KiB selected CSV; cohort2MiB; trial CSV64KiB, graph8MiB,
profile bundle1MiB,16 trials/120s total,16MiB combined plans, plus frame/live limits.
This tiny starter does not establish dataset-scale or hardware compatibility.
Semantic `init-workspace`, Core0.1, device contracts and Draft RFC maturity are
unchanged. No registry release or independent adoption is claimed.
