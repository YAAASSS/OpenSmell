# OpenSmell JavaScript graph reader SDK

Experimental, limited graph inspection and original-byte exchange for Node.js 22+
(CommonJS/ESM) or a browser providing Web Crypto and TextDecoder.
No dependencies, Python, UI, network upload or device commands.

This package is private and intended for **local packing and installation**.
It has not been published to npm. From the OpenSmell checkout:

```sh
npm pack ./packages/javascript --ignore-scripts
```

Install the resulting opensmell-graph-reader-0.1.0-experimental.0.tgz into your
own project with `npm install --offline --ignore-scripts --no-audit --no-fund /absolute/path/to/the.tgz`.
The package contains the reader, CJS/ESM entries, type declarations, CLI, README
and Apache-2.0 license; it does not depend on the checkout.

## API

```js
// ESM; CommonJS: const {inspectBytes} = require("@opensmell/graph-reader");
import {inspectBytes} from "@opensmell/graph-reader";
import {readFile, writeFile} from "node:fs/promises";

const bytes = await readFile("sample.osmell");
const result = await inspectBytes(bytes, "sample.osmell");
console.log(result.report.status, result.report.file.sha256);
if (result.report.status !== "rejected")
  await writeFile("transfer.osmell", result.copyBytes(), {flag: "wx"});
```

Exports: `LIMIT` (1,048,576 bytes), `FORMAT` (experimental Generic
ResourceGraph identifier) and async `inspectBytes(Uint8Array, name?)`.
A Buffer is acceptable in Node. Returned reports include file identity,
diagnostics, interpreted resources/references and explicit checks/limits.
The report preserves its historical reader-specific version; it is not a
normative OpenSmell schema-validation certificate.

Statuses are `inspected`, `partial` and `rejected`.
Partial means opaque or limited content remains: it does not certify all
representations. `copyBytes()` returns a fresh copy of the original private
byte snapshot after inspected/partial results, with no JSON reserialization.
Rejected results cannot export bytes, even if the caller edits the report.
Modifying returned bytes never changes subsequent copies.

Files over LIMIT reject the Promise with an error carrying `code: "file_too_large"`.
Wrong input types reject with TypeError. Invalid UTF-8, malformed/ambiguous JSON,
invalid recognized resources and unresolved required references produce a
rejected report. Unknown types/versions/schemes remain opaque, with diagnostics.
The profile and numeric/Unicode limitations are disclosed in each report.
The original graph entry reads Generic ResourceGraph 0.1. Core requires the
explicit additional entry below. Neither reads batch bundles/arbitrary JSON or
performs editing, mapping or physical output.

## Installed CLI

```sh
opensmell-inspect-js sample.osmell --copy transfer.osmell
```

Prints a JSON report. Exit: 0 inspected; 3 partial (original-byte copy permitted);
1 rejected/oversized; 2 I/O or usage error. Existing outputs, including the input,
are refused. Rejected inputs create no copy. File reads are bounded to LIMIT+1.
No stdin, overwrite flag, graph mutation or implicit device action is provided.

The browser asset is `reader.cjs` (also exported as `@opensmell/graph-reader/browser`).
Serve it as a classic script to expose `globalThis.OpenSmellReader`, or use a
compatible bundler. Native browser module import of the CommonJS entry is not
promised. Browser code supplies bytes; there is no file/network API in the engine.

Source format, declared provenance, mapping, device acceptance, execution and
measured odor outcome are separate evidence. This repository-maintained limited
SDK slice does not demonstrate third-party adoption or physical compatibility.

## Explicit Core inspection (experimental)

The additional `inspectCoreBytes(Uint8Array, name?)` entry reads Core0.1, bounded
by the separately exported `CORE_LIMIT` (4,194,304 bytes including any UTF-8 BOM).
The original `inspectBytes`/`LIMIT` graph profile and CLI default are retained.
Both entries reject competing Core/graph envelope discriminators; no fallback or
format guessing occurs. Use the [complete Python/Node walkthrough](../../docs/javascript-core.md).

```js
import {inspectCoreBytes} from "@opensmell/graph-reader";
const result = await inspectCoreBytes(bytes, "selected-core.osmell");
if (result.report.status !== "rejected") {
  for (const representation of result.report.core.representations)
    console.log(representation.index, representation.type, representation.entries);
  // result.copyBytes() remains the exact input, not a reconstructed document.
}
```

```sh
opensmell-inspect-js --core selected-core.osmell --copy transfer-core.osmell
```

The report exposes odor ID, metadata, supplied provenance and ordered
representations with raw `scheme`, `data`, `provenance` display fields and complete
`representation_json` slices. Only the exact `perceptual` type plus provisional
`org.opensmell.perceptual.measurements`0.1 receives quantitative inspection.
Other type/scheme/version combinations stay opaque, including chemical/semantic
payloads. No normalization, unit conversion, identity inference or mapping occurs.

Measurement display fields distinguish absent, explicit null and supplied values.
Use `value.json`, never `Number(value.json)`, when exact precision matters.
All number tokens remain text. Range checks apply only to safe integral tokens
and usable explicit min/max scales; fractions, exponents, unsafe integers and
negative zero produce `numeric_limit` warnings without decimal interpretation.
Null/missing values or bounds produce `unavailable_measurement` warnings.
Unknown fields and representations remain in original bytes; returned views are
partial reports, not editable or round-trip JSON object models.

The envelope/metadata checks mirror the listed structural fields of Core0.1,
**not full Python schema/registry conformance**. In particular the reader does not
validate chemical/semantic schemes, extensions, scientific provenance or the
reserved observation-export consistency convention. Embedded source data is not
decoded or authenticated. Use the installed Python extraction/planning entry to
check that convention before downstream use. `inspected` means listed checks
only; `partial` marks opaque/numerically limited/unavailable content. Neither is
a certificate of source authenticity, scientific validity or device suitability.
The same exit codes, exclusive-copy behavior and rejection rules apply to Core.

## Node-only quantitative planning (experimental)

The separate `@opensmell/graph-reader/planning` CJS/ESM entry and installed
`opensmell-plan-core-js` CLI passively compile one explicit Core perceptual0.1
selection. No Python, Explorer, child process or device is required for planning.
The existing reader/browser API stays unchanged; this new subpath is Node-only.

```js
import {planCoreBytes} from '@opensmell/graph-reader/planning';
import {readFile,writeFile} from 'node:fs/promises';
const bytes = await planCoreBytes(await readFile('sample.osmell'), await readFile('profile.json'),
                                  {representationIndex:0,duration:5});
await writeFile('plan.json',bytes,{flag:'wx'});
```

```sh
opensmell-plan-core-js sample.osmell --representation-index 0 --profile profile.json --duration 5 --output plan.json
```

Use an explicit ordinary perceptual mapping-profile0.1, including the existing
`org.opensmell.experimental.core-perceptual-policy` unit-presence/scale and
`value-minus-min-over-range` normalization policy. Bindings must exactly match
policy properties; each bound property needs exactly one measurement. Units are
compared, never converted. Missing values are not imputed; zero remains zero.
Durations/channels/intensities are checked against supplied capabilities, not a
live endpoint. No semantic mapper, implicit selection or dispatch is provided.

The returned bytes are an ordinary experimental offline-plan0.1 accepted and
recomputed by Python's normal encode-frame/lifecycle entries. Retained exact Core
bytes, unknown representations, provenance and opaque JSON number tokens survive,
including unsafe odd integers in unknown fields. Keep the bytes as the artifact;
plain JSON.parse/stringify may round opaque numbers. The source projection digest
identifies Node's compact lossless serialization, **not** Python's sorted JSON
dump. Original Core/profile byte hashes agree; digests are not signatures.

Interpreted numeric fields use conservative finite binary64 values within the
safe integer magnitude bound; nonzero underflow and unsafe interpreted integers
refuse. Integer channel fields require integer JSON tokens (1.0 refuses, as in
Python). Other finite number lexemes remain opaque and unchanged. Raw Core4MiB,
profile1MiB, result8MiB, JSON depth64/token4300 limits apply; BOM, duplicates,
overflowed exponents, mismatched units/scales, absent/duplicate bindings and
unsupported selections refuse before output. Existing output files refuse.

Observation-export Core envelopes now revalidate the retained exact graph,
all registered structural graph contracts and the complete expected export before
planning. Unknown type/version/result payloads remain opaque. Hash-consistent
invalid known resources and stale export metadata refuse; integer/float JSON
values remain distinct. This is graph/export consistency, not cohort/CSV
re-import or source authentication. See the [retained-export guide](../../docs/javascript-planning.md#retained-observation-exports).
The reader's conservative envelope/content checks also apply; this is not full
Python registry parity or a browser planner. No stable RFC/protocol change,
physical output, calibrated mapping or independent adoption is claimed.

## Prepared quantitative experiments (Node-only, experimental)

The @opensmell/graph-reader/experiment subpath exports CJS/ESM loadPreparedExperiment
and runPreparedExperiment. The installed opensmell-run-experiment-js command
uses both private SDKs with an explicitly chosen trusted software command.
Core quantitative single/composed selection dossiers0.1/0.2 are fully preflighted before any
client factory. Other dossier source conventions refuse. Exact snapshots and
trial IDs are retained; Stop/refusal/unknown halts the tail. No Python consumer
runtime, physical device or new protocol is implied. See the
[installed consumer guide](https://github.com/YAAASSS/OpenSmell/blob/main/docs/javascript-experiment.md).

The [explicit comparison recipe](https://github.com/YAAASSS/OpenSmell/blob/main/docs/quantitative-comparison.md)
uses two independently retained observation exports and the same installed consumer.

## Retained Scent-literal dossiers

The experiment API/CLI also accepts the existing prepared Scent-literal0.1/0.2
subset with independent bounded XML1.0/UTF-8 namespace/projection/UUID and literal
policy verification before transport. See
https://github.com/YAAASSS/OpenSmell/blob/main/docs/node-scent-experiments.md
for complete kit commands, limits, vendored parser/license metadata and software
proof. This is not a new importer, XML conformance or physical-odor claim.

Passive Scent authoring: `require('@opensmell/graph-reader/scent-planning').planScentBytes(graphBytes, policyBytes)` (also ESM), or `opensmell-plan-scent-js GRAPH --policy POLICY --output NEW_FILE`. Returns ordinary offline-plan0.1 with exact original snapshots; no transport or inferred values. See [guide](../../docs/node-scent-experiments.md#passive-node-policy-planning).

Passive dossier preparation: experiment API exports `prepareExperimentProfiles(tableBytes, graphBytes, profilesBytes, newDirectory)` and `prepareScentExperiment(tableBytes, graphBytes, policiesByTrialId, newDirectory)`. CLI `opensmell-prepare-experiment-js TABLE --graph FILE --profiles FILE --output-directory NEW_DIR`. Existing0.2 contract, all-row preflight before exclusive creation, no transport. Parent must exist; late I/O may leave incomplete output. See the [Node comparison recipe](../../docs/node-scent-experiments.md#node-only-caller-owned-aba-preparation-and-run).

## Passive source import (experimental)

CJS/ESM `@opensmell/graph-reader/scent-import` exports synchronous
`importScentBytes(xmlBytes, declarationBytes, effectIds): Uint8Array`.
The `opensmell-import-scent-js XML --source DECLARATION_JSON --effect ID
[--effect ID ...] --output NEW_FILE` bin produces the existing retained
MPEG-V2010 flat untimed Scent graph, usable by scent-planning/experiment.
Choose1..16 distinct direct SEM Effect IDs and declare nonblank source_name,
license,reference. Exact XML/declaration bytes and unselected unknowns survive;
no timing/DTD/entities/schema fetching, intensity inference, device choice,
transport or XSD conformance claim. XML256KiB/declaration64KiB/graph1MiB;
CLI validates before exclusive write (exit0 imported,1 invalid,2 usage/I/O).
Output is newly owned; existing output is preserved. New I/O failures may leave
partial files. Author explicit policies against the actual resulting source
fingerprint; existing policies are never rebound. The developer kit guide
NODE_SCENT_EXPERIMENTS.md gives the Node-only raw XML -> dossier -> software run.

## Installed Scent workspace (experimental)

`@opensmell/graph-reader/scent-workspace` exports CJS/ESM initScentWorkspace(directory)
and async prepareScentWorkspace(directory,effectIds,newDirectory). The installed
opensmell-init-scent-js NEW_DIRECTORY copies editable authored XML/declaration,
CSV, literal A/B policies, README and existing independent software endpoint.
It never imports/plans/runs. opensmell-prepare-scent-js WORKSPACE --effect ID
[--effect ID ...] --output-directory NEW_DIR passively compiles fixed a1/b/a2
choices with policy-a/policy-b/policy-a via existing APIs. No source fingerprint
rebinding or executable selection from metadata. Run the normal experiment CLI
separately, choosing copied device.cjs and explicit software identity. Creation
requires a new directory and existing parent; late IO may leave incomplete output,
never overwrite/retry. Creation hashes are informational, not edited-file validity.
See generated README and docs/node-scent-workspace.md for full flow and limits.

## Independent passive trial analysis (experimental)

CJS/ESM @opensmell/graph-reader/analysis exports async analyzeExperiment(directory,
reportBytes,observationsBytes,bindingsBytes):Promise<Uint8Array>. Installed bin:
opensmell-analyze-experiment-js DOSSIER --report FILE --observations FILE
--bindings FILE --output NEW_FILE. Existing trial-analysis0.1, exact originals;
Node receipt0.1 and untargeted valid perceptual0.1 Observations/stimuli only.
Unsupported resource/version/scheme/target/invalid measurement refuses before
output; opaque fields inside supported contracts stay retained losslessly.
No Python, process, transport, network, statistics, normalization or acquisition.
Report8MiB/observations1MiB/bindings64KiB/output32MiB;4096 resources/bindings,
16384 numeric rows, conservative safe interpreted numbers. Exit0 joined,3 partial,
1 invalid/unsupported,2 usage/I/O; exclusive file, possible late-I/O partial NEW
file, no overwrite/retry. Complete receipt is software state, not measured odor.
See NODE_TRIAL_ANALYSIS.md in the kit for the normal source-to-analysis path.
