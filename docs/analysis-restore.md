# Restore a retained trial analysis (experimental)

An existing `analyze-experiment` **analysis.json** can now recover the original
prepared dossier, receipt and separately supplied observations/bindings without
access to the sender's paths. This is a passive installed SDK capability for the
whole kit, including ordinary shared-profile dossiers and per-trial comparisons.
It reuses trial-analysis0.1; there is no new archive or execution format.

## Installed entry

Install the Python SDK wheel and its normal dependencies, then choose a **new**
destination. The only required input is the complete analysis JSON, not its CSVs:

```sh
opensmell restore-analysis received-analysis.json --output-directory restored
opensmell analyze-experiment restored/dossier \
  --report restored/execution-report.json \
  --observations restored/observations.osmell --bindings restored/bindings.csv \
  --output-directory reanalysis-new
```

The first command never selects a transport, starts a process, replays a command
or measures anything. It returns `status=restored` and a separate
`analysis_status=joined|partial`. Exit0 means restoration succeeded, including a
partial analysis;1 means invalid/unsupported/inconsistent input;2 means an I/O
error or existing output. The second command retains its normal exit0 joined,
3 partial contract. Unknown, rejected, stopped and unattempted receipt states stay
beside supplied values; software completion never creates an Observation.

To obtain an analysis first, use the installed quantitative workspace starter,
[trial analysis](https://github.com/YAAASSS/OpenSmell/blob/main/docs/trial-analysis.md)
or the kit's `SCENT_WORKSPACE.md` recipe. Keep the complete JSON when transferring:
CSV alone cannot recover unknown source content or original plan bytes.

| Recovered path | Meaning |
| --- | --- |
| `dossier/` | Exact original experiment.json, trials.csv, source.osmell, profile.json or profiles.json, fixed plan-NNN.json files |
| `analysis-source.json` | Exact supplied complete analysis bytes, including unknown outer extensions |
| `execution-report.json` | Exact retained Python or Node application receipt |
| `observations.osmell`, `bindings.csv` | Exact separately supplied historical data and explicit associations |
| `analysis/` | Recomputed known analysis JSON and reproducible trials/measurements CSVs |
| `README.md` | Passive reanalysis command and limits |

Original whitespace, CRLF, large unknown integers, provenance and source/profile
extensions survive in their original files. `analysis/` is a fresh known
projection, not a byte claim about an earlier generated JSON. Unknown outer
analysis fields remain in analysis-source.json; they are not promoted into the
recomputed projection. No unit conversion, imputation or first/last-wins join.

## Validation and refusal

The complete retained prepared-experiment0.1/0.2 dossier is revalidated by the
existing loader/compiler. Every required snapshot must have canonical Base64,
exact byte count and SHA-256. Original plans must be present in **every** Python
sequence step or Node experiment step, including unattempted steps. Restoration
does not substitute newly compiled plans for missing original bytes. A Python
preflight report without a sequence can be retained/analyzed, but cannot restore
a dossier whose original plans it never recorded.

The receipt/context, observation projection, tables and coverage are recomputed
and compared with every known original analysis field before public output.
A stale projection, incomplete inventory, missing original plan, unsupported
format/version or contradictory receipt refuses before creating the destination.
Only fixed filenames are written; metadata never chooses paths or executables.
Existing destinations, including symlinks, refuse. Outputs are exclusive, not
atomic/durable transactions: a late filesystem error may leave partial files.

Input limit:256MiB strict UTF-8/JSON. Embedded receipt<=64MiB, observations<=8MiB,
bindings<=64KiB, manifest<=1MiB, source graph<=8MiB, profiles<=1MiB,1..16 plans
with<=8MiB each and<=16MiB combined; existing semantic dossier bounds also apply.
No external source is fetched or recovered beyond the retained snapshots.
Hashes establish internal consistency, not authenticity, source accuracy,
scientific validity, device compatibility or odor reproduction. Future versions
require an explicit adapter; this is not a universal backup/import format.

## SDK and repository proof

```python
from pathlib import Path
from opensmell.experimental.analysis_restore import restore_analysis
result = restore_analysis(Path('received-analysis.json').read_bytes(), 'restored-new')
```

Build/verify through the existing installed proof gates:

```sh
python -m build --wheel
python -m tools.verify_installed_trial_analysis dist/opensmell-0.1.0-py3-none-any.whl --output /tmp/new-analysis-proof
python -m tools.build_developer_kit --output /tmp/new-developer-kit.zip
python -m tools.verify_developer_kit /tmp/new-developer-kit.zip
```

The first proof deletes original shared-profile dossiers, receipts, data and
analysis directories before restoring joined/uncertain/ambiguous analyses.
The extracted kit proof also deletes the complete original per-trial Scent
workspaces/reports before restoring both software endpoint receipts and Stop.
Existing independent installed Node-consumer proof checks its actual Node receipt
schema, including unknown/refused/unattempted states. CLI/API restoration,
byte-identical original files and CSVs, normal passive reanalysis, process/socket
traps, collision preservation and missing-plan/stale refusals are exercised.
These are repository-maintained software observations with declared synthetic or
authored data. Ordinary proof environments inherit dependencies; the existing
optional offline kit target remains separate. No outside adoption, physical run
or olfactory measurement is demonstrated.

## Separate new software trial with the installed Node client

For a restored Core quantitative dossier supported by the independent Node
consumer, first passively inspect/reanalyze as above. Then, only when you choose
a NEW software trial, explicitly select a trusted software endpoint:

```sh
node node_modules/@opensmell/graph-reader/experiment-cli.cjs restored/dossier \
  --software-command-json '["node","software/device.cjs"]' \
  --expected-device-id opensmell-node-simulator-001 --output new-software-receipt.json
```

Run from the extracted kit root with its two local npm packages installed.
The client independently revalidates the restored original dossier/plans and
assigns fresh request IDs; the original receipt and analysis remain untouched.
This command is a separate new execution, never part of restoration. Existing
historical Observations are not measurements of this new run. Retained Scent-literal dossiers are also supported through the independent
Node Scent verifier (see NODE_SCENT_EXPERIMENTS.md in the current kit). Other
ordinary graph-only mappings still refuse; restoration does not infer a mapper.

The existing installed Node and native kit proof gates exercise this normal CLI
on a recovered Core comparison: unchanged plan snapshots and dossier context,
fresh IDs, a separate completed receipt and byte-identical prior analysis.
Native-kit execution uses only the compiled actual sketch's host harness with
mock GPIO/time, explicitly selected by the verifier. It is not a board operation
or physical/olfactory validation.
