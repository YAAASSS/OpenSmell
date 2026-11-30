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

Retained `org.opensmell.experimental.observation-core-export` inputs refuse in
this first slice because Node does not recompute their source graph convention.
Use Python for those inputs. No stripping/guessing occurs. Other unknown source
representations/fields remain in the original byte snapshot. Core4MiB/profile1MiB/
artifact8MiB, depth64/numeric-token4300 and framing/live bounds are independent;
no global limits are raised. This is a conservative subset, not full registry parity.

## Reproduce the actual installed interop proof

```sh
node tools/test_node_core_planning.cjs
python -m build --wheel
python -m tools.verify_installed_node_planning dist/opensmell-0.1.0-py3-none-any.whl --output /new/node-planning-proof
```

The proof packs/installs the real dependency-free Node package outside checkout,
uses CJS/ESM/CLI with no executables on PATH and child-process methods forbidden,
then compares two plans with fresh installed Python plans. An odd opaque integer
2**65+1 stays exact. After input paths are removed, normal frame/sequence/lifecycle
entries demonstrate completion/Stop/unknown. Collision/unsupported-index and a
mutated retained projection/no-child refusal are recorded. Python verification
inherits build dependencies, not a new clean Python closure claim. CI retains
these real artifacts with the existing portable proof, without new workflows.

Exit: close this first Node quantitative planning slice after installed/CI proof.
SDK/format, data, hardware and adoption remain distinct whole-kit axes; human
hardware/olfactory and independent adoption remain unobserved.
