# Retained numeric LSL sample to OpenSmell Observations

Experimental **copied application example** using installed SDK resource models.
It complements the [numeric capture guide](lsl-numeric.md)
(`LSL_NUMERIC.md` in the extracted kit). No SDK API, dependency, normative scheme,
protocol or RFC maturity changes. Numeric LSL channels are **not odor ratings**.
The ordinary SDK observation table correctly retains this application result as
opaque, with `partial` coverage and zero perceptual measurements.

## Try from the extracted kit

Install the kit's local Python wheel and runtime dependencies as described in
START_HERE.md. Complete the numeric LSL source/capture recipe first to obtain
`numeric.json`. Capture alone needs the explicit optional pylsl runtime;
all commands below need only the installed OpenSmell SDK and standard library.
Keep `lsl_numeric_observations.py` beside `lsl_numeric_capture.py`.

Create **your explicit policy**. This example deliberately selects sample 0,
channel 1 then channel 0 of the authored software fixture. It binds exact record
bytes, expected channel labels and unit presence, origin and caller properties.
It does not choose a stimulus, physical sensor, molecule, scale or actuator.
Use a new policy for a different source or selection; do not silently relabel it.

```python
import hashlib, json
from pathlib import Path
policy = {
    "version": "0.1",
    "record_sha256": hashlib.sha256(Path("numeric.json").read_bytes()).hexdigest(),
    "sample_index": 0,
    "declared_origin": "software_fixture",
    "channels": [
        {"index": 1, "expected_channel": {"label": "synthetic.b"},
         "property": "fixture.b"},
        {"index": 0, "expected_channel": {"label": "synthetic.a", "unit": "arbitrary"},
         "property": "fixture.a"}
    ]
}
with Path("selected-policy.json").open("x") as stream:
    json.dump(policy, stream, indent=2)
```

Run the copied entry outside the repository:

```bash
python lsl_numeric_observations.py project numeric.json --policy selected-policy.json --output numeric-graph.json
opensmell validate numeric-graph.json
opensmell observation-table numeric-graph.json --output ordinary-opaque-table.json
python lsl_numeric_observations.py table numeric-graph.json --output selected-numeric.csv
python lsl_numeric_observations.py recover-capture numeric-graph.json --output recovered-numeric.json
python -I -S lsl_numeric_capture.py inspect recovered-numeric.json
```

Move `numeric-graph.json` to another directory; remove the original record,
policy and contract paths and stop the source. The same table/recovery commands
still work. With a copied bridge/capture script pair and the installed SDK, no
pylsl or stream access is needed. The first selected sample exports `fixture.b`
value `0.0` with absent unit, then `fixture.a` value `-0.0` with declared
`arbitrary` unit. Absence, empty declared unit and nonempty unit remain distinct.
Raw source timestamps and receiver arrival clocks are separate CSV columns;
duplicate/regressing source stamps in other selections are never repaired.

## Contract and refusal boundaries

One explicit zero-based retained sample and 1..16 unique channel indexes are
selected, in caller order. Each property is distinct/nonblank (up to256 chars).
Expected channel metadata must exactly match label/unit presence/value. Units
are copied, never replaced or inferred. Origin must equal the retained contract's
nonblank `origin` declaration; it is not authenticated. The software fixture
therefore remains `software_fixture`. Policies may retain unknown fields.

The installed SDK serializes existing Stimulus, ObservationTarget and Observation
models. Stimulus is explicitly **unspecified**, target identifies a declared LSL
source occurrence, and result scheme `org.opensmell.example.lsl-numeric-values`
version0.1 is local to this example. Its `measurements` retain property/value/
channel/label/unit; no perceptual scale is invented. IDs depend on full record
and policy byte hashes plus resource role, not physical identity or equality
between samples. Even a policy whitespace change yields new occurrence IDs.

Graph extensions retain the **entire exact capture and policy bytes**, hashes and
byte counts, including unselected samples/channels, full XML, unknown JSON/XML,
original origin, clocks and runtime declarations. Recovery/export parses through
the installed SDK and reproduces the complete projection from those snapshots.
A changed derived value, unit, clock, origin, reference or extension refuses;
changing an input requires a new projection. This is consistency checking,
not signatures or proof of authentic measurement. Fully rewriting the sources
and hashes can create a different unauthenticated dataset.

Incomplete/invalid/lost/error captures, stale policy hashes, invalid indexes,
duplicate channels/properties, missing origin and label/unit mismatch refuse
before output. Every output uses exclusive creation; a collision never replaces
existing bytes. Input bounds: capture2MiB, policy32KiB, output graph4MiB. Larger
records can exceed independent readers' smaller limits (the Node reader1MiB).
No process, LSL, network or device is launched by this bridge. Output writes are
not a durable database transaction. Table CSV is a projection; retain the graph
for full exact-source recovery.

## Evidence and limits

`tests/test_lsl_observations.py` checks exact recovery, signed zero, units,
selection order, stale/incomplete/refusal boundaries and passive no-process use.
The existing optional LSL CI gate builds/extracts a kit, installs its wheel,
actually runs separate authored source/receiver processes, removes original
contract/source paths, projects using the copied entry, moves the graph, exports
and recovers. The ordinary SDK table remains deliberately opaque. The installed independent
Node reader reports partial coverage and transfers the exact graph bytes. The CI artifact
retains the graph, CSV, recovered record and trial result.

This is repository-maintained software reproducibility. No source authentication,
calibration, clock mapping, causal cue/sample association, physical stimulus,
olfactory result or independent third-party adoption is established. Close this
bounded bridge after its usable proof; a general numeric scheme/recorder and
more diagnostics are deferred pending an observed interoperability need.
