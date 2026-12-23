# Independent Node passive trial analysis (experimental)

Install the local graph-reader npm pack. An existing ordinary0.1/0.2 dossier,
its Node experiment0.1 receipt, separately supplied quantitative observations
and explicit trial_id/observation_id CSV bindings are required. No Python,
transport/client, source acquisition or hardware command is used by analysis.

```sh
npx --no-install opensmell-analyze-experiment-js my-dossier --report new-receipt.json --observations supplied.osmell --bindings associations.csv --output new-analysis.json
```

The first bounded profile accepts legacy stimulus/observation resources in a
Generic ResourceGraph0.1, untargeted observations, valid nonempty results under
org.opensmell.perceptual.measurements0.1, and valid optional stimulus conditions,
references/identifiers and opaque extra fields. No measurements/results is also
allowed as explicit absence; it does not create a numeric row. Unknown resources,
explicit resource type_version, categorical/other schemes, targeted observations
and invalid measurements refuse the whole entry before output. This differs
from Python's broader partial projection. No unknown contract is guessed/dropped.
Original unknown fields within accepted contracts and all original bytes survive.

Numbers interpreted for value/scale must fit the existing conservative safe
binary64 range; booleans, overflow/underflow and unsafe interpreted magnitude
refuse. Uninterpreted integers remain lossless in source context/snapshots. Unit
absence, explicit null and declared strings remain distinct; zero is retained.
No imputation, unit conversion, aggregation, confidence/statistical/efficacy claim.

Every dossier plan/source/profile/table is recompiled by the independent consumer.
Receipt context, exact original plan snapshots, ordered trial metadata, distinct
request/execution IDs, states and correlated lifecycle observations are checked.
A completed aggregate with a noncomplete step, stale input or contradictory state
refuses. Receipt declarations remain unauthenticated, not execution replay or a
new measurement. No source metadata selects a transport, executable or filename.

Explicit bindings are one-use per Observation. Duplicate associations exclude
all competing rows, unmatched IDs remain issues, unbound trials/observations and
unmeasured observations make coverage partial. Supplied values stay beside
stopped/unknown/unattempted/progress states without becoming successful outcomes.
Joined means coverage of this accepted projection, not scientific validity.

The emitted file is the EXISTING trial-analysis0.1 contract. With the Python SDK
installed separately, independently reconstruct all inputs/analysis, or share via
the existing passive renderer (choose NEW outputs):

```sh
opensmell restore-analysis new-analysis.json --output-directory restored
opensmell render-analysis new-analysis.json --output review.html
```

Exact receipt/Observation/CSV inputs and dossier context are retained. The whole
observation input is embedded, including unselected/unknown fields; review data
rights/confidentiality before sharing. Hashes identify bytes, not signatures.
Node serialization is not promised byte-identical to Python; known semantic
fields are independently compared and original input bytes remain exact.
Python restoration/HTML retain their separate input limits and requirements.

## Normal kit example, with explicitly authored observations

After the NODE_SCENT_WORKSPACE.md starter has created my-dossier/new-receipt.json:

```sh
npx --no-install opensmell-analyze-experiment-js my-dossier --report new-receipt.json --observations data/authored-scent-observations.osmell --bindings data/authored-scent-bindings.csv --output authored-analysis.json
```

These nine values were written for the example; they are NOT acquired by the
new software run. They are never substituted for external caller observations.
Both original values and the separate receipt remain retained. The same analysis
entry handles completed, stopped and lost-link receipts; no automatic retry.
The extracted installed-kit gate compares the entire known result to Python,
restores exact inputs/CSV and renders that Node artifact with the existing CLI.

CJS/ESM @opensmell/graph-reader/analysis exposes async
analyzeExperiment(directory,reportBytes,observationsBytes,bindingsBytes), returning
a fresh Uint8Array. It never writes a public output or opens a transport. CLI
validates in memory before exclusive file creation. Exit0 joined,3 partial,
1 invalid/unsupported,2 usage/I/O. Existing files/symlinks are preserved; late I/O
can leave a partial NEW file. No cleanup/overwrite/retry/resume.

Profile bounds: report8MiB, observations1MiB, bindings64KiB, output32MiB;
4096 resources,4096 bindings,16384 numeric rows. The existing CSV quoted-field
subset accepts BOM/CRLF and embedded quoted newlines, rejects ragged/blank rows,
ambiguous headers and quote-in-unquoted-field variants. No new CSV dialect.
Python transport-sequence receipts and broader Observation contracts remain
supported by Python; this Node slice refuses them explicitly. Physical electrical,
olfactory and independent outside-adoption evidence are not established.
