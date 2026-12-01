# Quantitative planning from installed Node (experimental)

The locally packed JavaScript SDK now exposes a separate Node-only planning
entry, documented in [the package guide](https://github.com/YAAASSS/OpenSmell/blob/main/packages/javascript/README.md#node-only-quantitative-planning-experimental).
It maps only explicitly selected Core perceptual measurements0.1 under the
existing caller-owned unit/scale/normalization profile. No Python in the Node
consumer, UI, child process, hardware or scientific dependency is required.

Build/install the private local package as in the existing JavaScript guide,
then use new files outside the checkout:

```sh
opensmell-plan-core-js sample.osmell --representation-index 0 --profile profile.json --duration 5 --output plan.json
```

CJS/ESM API: `planCoreBytes(coreBytes, profileBytes, {representationIndex, duration})`
from `@opensmell/graph-reader/planning`, resolving fresh Uint8Array offline-plan0.1
bytes. Inputs/options are snapshotted before asynchronous work. The browser and
existing inspection entries are unchanged. No npm publication or release occurs.

Use the existing explicit `org.opensmell.experimental.core-perceptual-policy`
profile. The [Core quantitative guide](core-perceptual-planning.md) describes
units (absent versus null versus text), scales and illustrative normalization.
Bindings/policy sets match exactly, bound measurements are unique/present, and
supplied channel/duration/intensity limits apply. No fallback or unit conversion.

Node plans can pass through the normal installed Python boundary:

```sh
opensmell encode-frame plan.json --capabilities target.json --output frame.json
opensmell lifecycle-trial plan.json --software-command-json '["python","-I","-m","opensmell","simulate-device"]' --expected-device-id opensmell-local-simulator-001 --output trial.json
```

The second command is a separate software-execution choice, requiring an explicit
five-second plan and Python resolving to the installed SDK. Use its absolute
path when needed. Expected completion/Stop/unknown are software observations,
not physical diffusion, emergency Stop, calibrated delivery or measured odor.
The original input files need not remain; exact Core bytes and profile document
stay in the normal artifact. Python recomputes the projection and plan before IO.

Opaque unsafe numeric tokens survive in the selected projection and all original
Core bytes remain Base64-retained. Interpret only conservative finite binary64
fields in safe integer magnitude range; reject nonzero underflow, duplicates,
unsafe interpreted fields and unsupported source conventions before output.
Do not JSON.parse/stringify the entire returned artifact: opaque large integers
can round. Inspection of known plan fields is separate from byte-preserving storage.

The declared source projection digest covers Node's compact lossless JSON
serialization, not Python's sorted/ensure-ASCII JSON dump. The two digests can
differ for equivalent projection objects; original Core/profile byte hashes and
semantic projection/commands agree. Python's boundary recomputes consistency,
not authentication of these declarations. No new normative hash contract.

## Retained observation exports

The same installed planner now accepts Core exported by the installed Python
`export-observation-core` command. It validates canonical Base64, the retained
exact graph byte count/hash (2MiB bound), graph0.1 envelope, unique resource IDs
and all registered structural contracts: unversioned stimulus/target/observation,
Molecule0.1 and Annotation0.1. Unknown types/versions, result schemes and extensions
stay opaque, as in Python's interchange registry. Structural references may be
unresolved; this does not authenticate identity or provenance. Molecule identifiers
and opaque SMILES are not chemical verification. Annotation/result payloads are
not interpreted merely because their containers are recognized.

Node selects the declared recognized Observation/result and validates the selected
quantitative measurements under its conservative numeric subset. It reconstructs
and compares the **entire** expected Core export, including metadata, provenance,
result context, operation and limits. A changed known field in an unrelated graph
resource refuses even if source hashes were recalculated. Unknown source fields
remain retained. JSON integer values compare exactly; float values compare in
binary64 with integer/float distinction, matching Python's JSON value model.
Outer key order and equivalent float spellings may differ without losing original
Core/graph bytes. Hash consistency is not authentication.

```sh
opensmell export-observation-core cohort.osmell --observation-id YOUR_OBSERVATION_ID --result-index 0 --odor-id urn:caller:odor --output selected.osmell
opensmell-plan-core-js selected.osmell --representation-index 0 --profile explicit-profile.json --duration 5 --output node-plan.json
```

The caller must supply a profile matching the selected measurements' properties,
unit presence, scales, normalization, capabilities and duration. No profile, result
or chemical identity is inferred. Then use the ordinary frame/lifecycle boundary
or the explicit standalone Node software example below. The entire original graph
is retained inside Core inside the plan, so separate source paths can be removed.
Missing/unmeasured results refuse rather than becoming zero. See
[observation export](observation-core.md) for initial selection and source recovery.

The graph cohort/CSV extensions remain declarations: just like Python's export
boundary, this validates graph structure and export consistency, **not** a cohort
re-import, empirical truth, source license authenticity or inferred equivalence.
Use `extract-keller-source` for the separate cohort recomputation. No global limit,
Core contract, wire protocol or RFC maturity changes. Existing Core4MiB/profile1MiB/
artifact8MiB, depth64/token4300 bounds remain; browser inspection stays unchanged.

## Reproduce the actual installed interop proof

```sh
node tools/test_node_core_planning.cjs
python -m build --wheel
python -m tools.verify_installed_node_planning dist/opensmell-0.1.0-py3-none-any.whl --output /new/node-planning-proof
```

The proof also imports a supplied synthetic cohort with installed Python, exports two selected results, and runs Node planning with no Python/child planning. It checks exact nested graph/Core bytes and an odd opaque integer, same Python projection/plan, Node completion/Stop/unknown, original-path removal, Python frames/lifecycle, and hash-consistent invalid-context/molecule/duplicate refusals before output or process.

The proof packs/installs the real dependency-free Node package outside checkout,
uses CJS/ESM/CLI with no executables on PATH and child-process methods forbidden,
then compares two plans with fresh installed Python plans. An odd opaque integer
2**65+1 stays exact. After input paths are removed, normal frame/sequence/lifecycle
entries demonstrate completion/Stop/unknown. Collision/unsupported-index and a
mutated retained projection/no-child refusal are recorded. Python verification
inherits build dependencies, not a new clean Python closure claim. CI retains
these real artifacts with the existing portable proof, without new workflows.

Exit: close retained observation-export planning after installed cohort/export/Node/software/Python proof.
SDK/format, data, hardware and adoption remain distinct whole-kit axes; human
hardware/olfactory and independent adoption remain unobserved.

## Standalone Node software walkthrough

The kit includes `try_core.cjs`, both private npm tarballs and `software/device.cjs`.
Install both tarballs in a new project (Node22+, no Python runtime needed):

```sh
npm install --offline --ignore-scripts --no-audit --no-fund /kit/packages/opensmell-graph-reader-0.1.0-experimental.0.tgz /kit/packages/opensmell-lifecycle-client-0.1.0-experimental.0.tgz
```

Copy `try_core.cjs` and `software/device.cjs` from the kit into that project.
Supply your Core/profile files explicitly, or the kit quantitative example.
Run with an absolute trusted Node executable and copied simulator path:

```sh
node try_core.cjs sample.osmell profile.json 0 '["/absolute/path/to/node","/absolute/path/to/device.cjs"]' opensmell-node-simulator-001 new-proof
```

The profile must permit explicit durations0.1 and5 seconds. This sample computes
three plans before creating an exclusive new output directory or launching the
selected software command. It uses the installed planner and lifecycle SDKs;
no Python, Explorer, network or physical port is involved. The subprocess is an
explicit trusted software choice, not a sandbox; do not substitute hardware.

`new-proof/plan-0.json` through `plan-2.json` retain original offline-plan bytes,
including opaque numeric tokens. `receipt.json` records separately observed
completion, Stop and unknown after close. Acceptance alone is never completion.
Only known plan fields are parsed for sending; original artifacts are never
re-emitted from a rounded JSON tree. Live capabilities still gate each render.
No retries or automatic recovery occur. An execution error keeps an incomplete
receipt and earlier evidence; choose a new directory for a deliberate new trial.
Existing output and unsupported selections refuse before any software process.

`tools.verify_installed_node_planning` executes this actual copied consumer from
a fresh project with both packed SDKs and no Python on PATH, as well as the
separate Python consistency proof. It compares retained plan bytes and checks
collision/invalid-selection refusal with a must-not-launch software command.

## Optional actual publisher-data trial

Supply the exact pinned local XLSX described in [installed scientific preparation](installed-keller-reference.md), then run:

```sh
python -m tools.verify_installed_node_planning dist/opensmell-0.1.0-py3-none-any.whl --workbook /caller/12868_2016_287_MOESM1_ESM.xlsx --output /new/public-node-proof
```

This explicitly prepares source observations2500/0/2501 in caller order, exports
the first two measured observations and exercises the same installed Node/Python
consistency/software path. First commands areCH0=.26,CH1=.38,CH2=.89 under the
illustrative caller profile. These are historical ratings, not new measured
software outcomes or calibrated delivery. The publisher workbook is never
downloaded or bundled. A supplied invalid workbook fails; there is no synthetic
fallback. CI supplies no workbook and reports the separate synthetic scope.
Python is needed for preparation and independent proof, not Node planning.
