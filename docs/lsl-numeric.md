# Bounded numeric LSL capture (optional copied example)

Capture an explicitly selected numeric software/scientific stream into a portable
record, then inspect/export it without LSL, OpenSmell or site packages. This is
separate from LSL_MARKERS.md / [execution markers](lsl-markers.md): a sample is
not a rendering command, acceptance, execution or measured olfactory outcome.
No command, serial/GPIO access, flash or physical diffusion occurs here.

The first subset is an irregular double64 stream with1..16 explicitly expected
channels. This is a copied application convention, not a normative SDK schema,
universal recorder or XDF replacement. For general multistream recording and
clock-offset retention, use the primary [LSL recording guidance](https://labstreaminglayer.readthedocs.io/info/time_synchronization.html).
The example does not collect clock offsets or synchronize streams.

## Try the extracted kit

After the ordinary wheel installation, explicitly install the optional runtime
in the chosen environment. No script installs packages or downloads data:

```sh
python -m pip install pylsl==1.18.7 numpy==2.2.6
```

Use the platform pylsl wheel with its bundled liblsl as described in LSL_MARKERS.md.
The observed target is Linux x86_64 CPython3.12; a generic pylsl wheel may require
a separately supplied liblsl. The record includes actual library_info(), not just
the Python package version. Optional wheels remain separate from the closed SDK
offline kit. Other numeric formats/platforms are not demonstrated by this trial.

Choose a fresh source ID. In one terminal start the independent authored source:

```sh
python lsl_numeric_source.py --source-id my-owned-numeric-trial --output sent.json
```

When it prints ready, start the bounded receiver in the other terminal within
the source's8-second consumer window (prepare both commands before starting):

```sh
python lsl_numeric_capture.py capture --source-id my-owned-numeric-trial --contract data/lsl_numeric_contract.json --samples 4 --duration 5 --discovery-timeout 2 --output numeric.json
```

Both scripts are in examples/lsl_numeric in a checkout (capture.py/source.py and
contract.json). Extracted filenames above are deliberately independent of the
checkout. The source imports only pylsl and the standard library, not the SDK or
receiver. It emits four invented two-channel samples, including zero, negative
values and signed zero. Its explicit timestamps include a duplicate and a
regression to prove that the receiver does not sort, dejitter or monotonize them.
These are software fixture values, not newly acquired sensor measurements.

Move numeric.json and remove the original contract path. Passive inspection and
CSV export work without any installed third-party libraries:

```sh
python -I -S lsl_numeric_capture.py inspect moved/numeric.json --csv features.csv
```

The long CSV has sample/channel indices, original source timestamp, separate
receiver arrival local_clock, label, unit presence/value and numeric value. Signed
zero survives; order is unchanged. The channel with no unit remains absent, not
an inferred dimensionless unit. An explicitly empty unit is distinct from absent.
There is no concentration, calibration, resampling, imputation or odor mapping.

## Supply an explicit stream contract

Edit a COPY of data/lsl_numeric_contract.json before capture. Explicit expected
name/type/irregular double64 layout, ordered distinct labels, and unit strings
(including empty) or absent members must match the complete received metadata.
Unknown JSON fields and exact original contract bytes are retained. The source ID
is separately required; it is a selection label, not authentication or physical
identity. This example restricts discovery to the local machine configuration.
It does not scan for a preferred device or choose the first available stream.

Discovery asks for minimum2 within the explicit window and accepts exactly one
candidate; absent or ambiguous selection refuses. A later source with the same
ID outside that window cannot be ruled out. Before subscribing to sample data,
the receiver requests COMPLETE inlet.info() XML, checks name/type/layout/labels/
unit presence and source ID, and verifies the resolved UID did not change. The
discovery summary alone does not provide complete channel metadata.

The complete received XML text is retained with hash/length, including unknown
fields; it is not asserted to be the original network-byte serialization. Bounded
unsupported XML/metadata is retained opaquely in an invalid record, without being
interpreted as a supported stream. Metadata above the bound refuses without
truncation. Do not treat source-supplied metadata as scientific ground truth.

Inlet flags are explicitly processing_flags=0 and recover=False, with small
buffers/chunks. No clock correction is requested or applied. Each accepted finite
sample retains its values, raw source timestamp and separate receiver arrival
local_clock. The two clocks are NOT interchangeable, wall-clock time or evidence
of cue-to-sample alignment. Repeated/regressing stamps remain as received. No
lost-sample count, sampling-frequency accuracy, causal response, calibration or
cross-stream pairing is inferred. Closing the inlet discards any unrequested tail.

Bounds: contract16KiB, XML128KiB, record2MiB,1..16 channels,1..1024 requested
samples, capture deadline0.1..30s and discovery0.1..5s. Connection, metadata and
sample pulls share the capture deadline after discovery, with bounded native
calls. This is not a hard realtime/cancellation guarantee for OS/native IO.
Only finite numbers are supported; unsupported samples produce invalid state
and retain the accepted prefix, not a repaired or purportedly complete record.

## Completion, failures and passive verification

Complete means ONLY that the requested count arrived and the inlet closed. It
does not mean end of stream, lossless acquisition, synchronized clocks or a new
physical/olfactory result. A timeout retains incomplete; detected loss retains
lost; metadata/sample mismatch retains invalid. Other failures retain error.
No reconnect/retry/automatic substitution occurs. Native loss detection need not
be immediate; a missing tail may reach the deadline without a detected LostError.

An invalid contract/request or existing output refuses before optional import or
discovery. Once capture starts, a new file is checkpointed as incomplete, then
after every accepted sample and final state. A process kill/IO failure may leave
partial or malformed bytes; do not assume durability/atomic transactions. The
passive inspector reports valid incomplete/invalid records with exit3 and refuses
complete CSV export for them. The original accepted prefix remains in the JSON.
Complete returns0; invalid input/collision/unsupported record returns1.

The record wraps its complete payload in a consistency hash. Passive inspection
verifies that hash, exact contract snapshot, full XML/metadata projection, count,
policy, finite numeric values and completion claims. This detects stale edits,
not an attacker who replaces a self-consistent unsigned record. Unknown content
stays in snapshots. No new Core/SDK/registry/protocol/RFC interpretation is added.

The source --mode short / wrong-unit / duplicate options are deterministic
software refusal fixtures. Do not use them to simulate physical evidence. The
existing optional LSL CI job verifies separate processes on a fresh extracted kit,
exact values/timestamps, unknown XML, absent units, partial/missing/ambiguous/
metadata mismatch/collision/stale guards, and moved inspect/CSV under python -S.

```sh
python -m tools.build_developer_kit --output dist/kit.zip
python -m tools.verify_installed_lsl_numeric dist/kit.zip --dependency-directory /caller/pinned-lsl-wheels --output-directory /caller/NEW-numeric-proof
```

Prepare the pylsl1.18.7/NumPy2.2.6 wheels explicitly as for the existing marker
proof. The verifier installs them and the local wheel outside the checkout; SDK
build dependencies are inherited, separate from the clean offline SDK target.
The actual source and receiver are repository-owned, not outside adoption.
No physical port, device command, flash or odor diffusion is authorized/performed.
