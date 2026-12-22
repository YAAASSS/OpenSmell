# Independent Node Scent experiment consumer (experimental)

The installed @opensmell/graph-reader/experiment CJS/ESM API and
opensmell-run-experiment-js CLI now accept existing prepared-experiment0.1/0.2
Scent-literal dossiers, as well as their existing Core quantitative subset.
Node can import raw XML, prepare and consume this bounded subset without Python,
Explorer or registry/network access. No new execution protocol or mapper inference.

## Node-only first trial

The kit includes data/authored-scent-dossier, passively compiled at build time
from its wholly authored XML/declaration and unchanged explicit A/B policies.
No receipts or observations of an execution are bundled. From the extracted kit:

```sh
npm install --offline --ignore-scripts --no-save --no-audit --no-fund --package-lock=false ./packages/opensmell-graph-reader-0.1.0-experimental.0.tgz ./packages/opensmell-lifecycle-client-0.1.0-experimental.0.tgz
node node_modules/@opensmell/graph-reader/experiment-cli.cjs data/authored-scent-dossier --software-command-json '["node","software/device.cjs"]' --expected-device-id opensmell-node-simulator-001 --output new-authored-receipt.json
```

This explicit software run gives A/B/A literal commands CH0=.25, CH0=.75, CH0=.25
at0.1s each. Source XML intensity is not mapped. Python is not needed for this
bundled first trial. The dossier can be moved; no build-time source path is needed.

## Import caller XML with Node (passive)

The installed `@opensmell/graph-reader/scent-import` CJS/ESM entry exposes
`importScentBytes(xmlBytes, declarationBytes, effectIds)`, returning a fresh
Uint8Array synchronously. Choose1..16 distinct explicit ASCII effect IDs; the
original UTF-8 XML and declaration JSON are retained byte for byte, including
unselected/unknown content. Declaration requires nonblank source_name, license
and reference strings; that declaration is caller supplied, not verified rights
or authority. No process, transport, schema download or network is used.

From the extracted kit with its local npm packages installed, this complete
source-to-dossier path needs no Python:

```sh
node node_modules/@opensmell/graph-reader/scent-import-cli.cjs data/authored-scent.xml --source data/authored-scent-source.json --effect authored_a --effect authored_b --output my-source.osmell
node prepare_scent_comparison.cjs my-source.osmell data/scent-plan-policy.json data/scent-plan-policy-b.json --output-directory my-scent-dossier
node node_modules/@opensmell/graph-reader/experiment-cli.cjs my-scent-dossier --software-command-json '["node","software/device.cjs"]' --expected-device-id opensmell-node-simulator-001 --output my-software-receipt.json
```

The installed `opensmell-import-scent-js` bin accepts the same import arguments.
Imports are passive; only the last, separately requested command runs a software
endpoint. Move the dossier and remove the original input paths: exact XML,
declaration and policies survive for independent Python revalidation/extraction.
The authored example policies already bind the exact resulting graph. For your
own XML/declaration/selection, inspect the graph and deliberately author policies
with its SHA-256, effect IDs, exact scent URIs, literal commands, capabilities
and duration. Existing policies refuse a different fingerprint; no automatic
rebinding, target selection or interpretation of source intensity occurs.
For example, print the fingerprint of your actual bytes with:

```sh
node -e 'console.log(require("node:crypto").createHash("sha256").update(require("node:fs").readFileSync(process.argv[1])).digest("hex"))' my-source.osmell
```

This shares the independent consumer's existing bounded MPEG-V2010 flat untimed
Scent projection: namespace-aware direct SEM Effect/ScentType selection, explicit
activate/absolute scent URI, no timing, selected extensions/children, DTD/entities
or external resolution. It is not full MPEG-V/XSD conformance, a chemical resolver,
source intensity mapping or evidence of odor reproduction. XML<=256KiB,
declaration<=64KiB, output<=1MiB; depth32,nodes4096,namespace scope/attributes64.
CLI validation precedes exclusive output creation; existing paths are preserved.
Exit0 imported,1 invalid/unsupported,2 usage/I/O. A late I/O error can leave a
partial new file; it never overwrites or retries. CJS/ESM throw on invalid input.

## Passive Node policy planning

With the local graph-reader package installed, prepare a NEW ordinary offline-plan0.1:

```sh
node node_modules/@opensmell/graph-reader/scent-plan-cli.cjs data/authored-scent-dossier/source.osmell --policy data/scent-plan-policy.json --output my-scent-plan.json
```

The `opensmell-plan-scent-js` bin accepts the same arguments. CJS and ESM expose
`planScentBytes(graphBytes, policyBytes)` at `@opensmell/graph-reader/scent-planning`,
returning a fresh Uint8Array synchronously. Invalid inputs throw; no process,
transport or network is used. CLI validates before exclusive creation; existing
outputs are never overwritten. Read/usage errors exit2, validation errors exit1.
Source/policy limits are1MiB/64KiB, prepared2MiB, output8MiB.

This authors a plan from an EXISTING imported graph and caller-owned explicit
policy, not XML import, policy inference or dossier compilation. The supplied
policy must match exact graph bytes; no silent fingerprint rebinding. Unknown
source/policy bytes are retained. The plan's derived profile digest identifies
Node lossless serialization, which can differ from Python; not authentication.
The ordinary Python `opensmell encode-frame` path independently reconstructs it.
Execution and observations remain separate explicit steps. The source intensity
never supplies command values. The conservative interpreted binary64 subset and
bounded XML verifier described below apply.

## Node-only caller-owned A/B/A preparation and run

With the local graph-reader and lifecycle-client packages installed, use the
copied recipe from the extracted kit root:

```sh
node prepare_scent_comparison.cjs data/authored-scent-dossier/source.osmell data/scent-plan-policy.json data/scent-plan-policy-b.json --output-directory my-node-dossier
node node_modules/@opensmell/graph-reader/experiment-cli.cjs my-node-dossier --software-command-json '["node","software/device.cjs"]' --expected-device-id opensmell-node-simulator-001 --output new-node-receipt.json
```

This explicit authored A/B/A design is not randomized or scientifically validated.
The graph must already be imported; policies supply literal values, duration,
source fingerprint and capabilities. The recipe never rebinds fingerprints or
chooses a device. Preparation and software execution are separate invocations.
No Python is needed for either Node step. Policy originals survive inside each
prepared profile; CSV/graph/profile bundle bytes survive as fixed dossier files.

For caller-owned tables, CJS/ESM `@opensmell/graph-reader/experiment` exports:

- `prepareScentExperiment(tableBytes, graphBytes, policiesByTrialId, newDirectory)`:
  policiesByTrialId maps each explicit CSV trial ID to its raw policy Uint8Array.
- `prepareExperimentProfiles(tableBytes, graphBytes, profilesBytes, newDirectory)`:
  uses the existing trial-profiles0.1 bundle from explicit Core or Scent plans.

The general CLI is `opensmell-prepare-experiment-js TABLE --graph FILE --profiles
FILE --output-directory NEW_DIR` (or invoke prepare-experiment-cli.cjs via Node).
No new dossier version or execution engine is introduced: both create existing
prepared-experiment0.2 with generated fixed plan filenames. Unknown original
bytes remain retained. General profiles use the existing Node consumer's bounded
Core quantitative/Scent subset and conservative canonical numeric spelling.

All rows, selections, profiles, recompiled plans,1024-byte frames and combined
bounds are preflighted in memory before ANY output creation. CSV<=64KiB,
graph<=8MiB (Scent1MiB),profile bundle<=1MiB,1..16 trials,total<=120s,combined
plans<=16MiB; policy originals<=64KiB each. A new directory with an existing parent
is required. Collisions preserve prior files. Later I/O failure can leave an
incomplete directory; there is no overwrite, cleanup, automatic retry or resume.
The final manifest replaces an incomplete marker only after fixed files are
written. Both existing Python and Node loaders revalidate it before execution.

## Caller-owned dossier preparation (Python)

Install the kit's local Python wheel and two npm packages as in START_HERE.md.
Prepare the supplied authored source and explicit A/B/A policy dossier, passively:

```sh
opensmell import-mpegv-scent data/authored-scent.xml --source data/authored-scent-source.json --effect authored_a --effect authored_b --output source.osmell
python prepare_scent_comparison.py source.osmell data/scent-plan-policy.json data/scent-plan-policy-b.json --output-directory scent-dossier
```

Move scent-dossier to the Node project. The original XML/policy/preparation paths
can be removed; the dossier retains them as exact snapshots. From the extracted
kit root with its local npm packages installed, explicitly choose a trusted
software endpoint and NEW report:

```sh
node node_modules/@opensmell/graph-reader/experiment-cli.cjs scent-dossier --software-command-json '["node","software/device.cjs"]' --expected-device-id opensmell-node-simulator-001 --output new-scent-receipt.json
```

The endpoint command/identity come from the caller, never the dossier. The same
API and cancellation/uncertainty rules apply as in NODE_EXPERIMENT.md. Each send
has a fresh request ID, acceptance is not completion, Stop/unknown halts the tail,
and all plans must fit live software capabilities before the first render.
Existing output refuses without launching a process. No automatic retry/resume.
Node reports its own application receipt with exact plan/input snapshots; it is
not a Python report rewritten under a Node label.

The separately supplied authored observations from SCENT_WORKSPACE.md can still
be joined by installed analyze-experiment. They remain historical/caller-supplied
values beside completed/stopped/unknown/unattempted states, not measurements of
this software run. Equal Python/Node measurement CSVs are a projection agreement,
not scientific validation, physical delivery or odor reproduction.

## What the independent verifier checks

Bounded UTF-8 XML is parsed independently by the bundled pinned saxes6.0.0 and
xmlchars2.2.0 sources. Namespace-aware selected direct SEM Effects are rebuilt,
including scoped ScentType QName, explicit IDs/URI/activation and source intensity
syntax/range consistency. UUIDv5 IDs are recomputed from exact XML/declaration
hashes and effect ID. The complete imported projection must match these sources.
DTD/entities are refused; schemaLocation and scent URIs are never fetched.
Unknown unselected XML and declaration/graph/policy extensions remain exact bytes.

Prepared-plan source/policy Base64, lengths and digests, selected active effect,
literal value policy, commands, duration and supplied capability bounds must all
match. Profile/dossier/source/request/trial/CSV/manifest bindings are rechecked
before any factory/output. Derived tables never choose values or executables.
Source intensity is checked as a source declaration only; it is not normalized or
used to supply missing command values. Source timing and chemical identity are
not inferred. The existing1024-byte frame and16-trial/120s bounds remain.

This first Node subset requires XML1.0 UTF-8; versions outside that subset refuse.
It is not a full MPEG-V XSD/conformance implementation, importer or public registry
extension. Interpreted JSON values retain the existing conservative safe binary64
subset; exact unknown numeric tokens stay in source/profile/plan snapshots.
Source graph equality is JSON structural equality, so whitespace may differ
between dossier and policy-retained copies; each original copy stays exact.
Other unsupported graph-only mappings still refuse with no fallback.

## Evidence and dependency scope

The existing extracted-kit verifier exercises the installed Node CLI and both
CJS/ESM loaders, with Python absent from the API consumer's PATH. It compares exact
plans and historical analysis CSVs with Python. Separate Node software runs prove
completion, cooperative Stop and injected lost link with an unattempted tail;
a late live channel mismatch sends zero renders. A late manifest-consistent stale
plan refuses before output/process, and collisions preserve the previous report.
The ordinary/clean offline kit gates carry this proof. No physical board or odor
measurement is performed; outside adoption remains unobserved.

Vendor sources, licenses, registry integrity metadata and the upstream license
commit are retained under packages/javascript/vendor. Only local require paths
in saxes.js are adapted; no npm runtime dependency download is added. This keeps
existing local-pack/offline installation available, without claiming the Python
build environment itself is a new clean dependency closure.
