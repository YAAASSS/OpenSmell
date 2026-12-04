# Selected electronic sensor records (experimental)

Import explicit physical lines from one supplied **UCI270 Gas Sensor Array Drift
at Different Concentrations** batch into a Generic ResourceGraph, then inspect,
transfer and recover those selected source lines using installed tools. This is
a data interoperability path, with no rendering, classification, calibration,
physical IO or odor prediction. Local Explorer is not involved.

## Installed entry and SDK

After installing the current checkout's wheel, supply a local batch file and
source/license/preparation declaration. No downloader runs inside the SDK/CLI:

```sh
opensmell import-gas-sensor batch1.dat --batch 1 --rows 445 1 --source source.json --output sensors.osmell
opensmell inspect sensors.osmell --json
opensmell extract-gas-sensor-record sensors.osmell --row 445 --output retained-row-445.dat
```

Rows are **one-based physical LF/CRLF lines**, including blank/unselected lines in
the count. Supply1..16 distinct rows in caller order and an explicit batch1..10;
the filename does not choose the batch. A selected blank/malformed line refuses
the whole import, not an implicit skip. Omit --output for stdout; '-' reads stdin.
Existing output paths refuse, and invalid input is checked before output creation.
Exit0 success,1 invalid/unsupported,2 IO/collision. No automatic retry/resume.

```python
from opensmell.experimental.gas_sensor import (
    import_gas_sensor_batch, extract_gas_sensor_record,
)

graph_bytes = import_gas_sensor_batch(batch_bytes, rows=[445, 1], batch=1,
                                      source_raw=declaration_json_bytes)
assert extract_gas_sensor_record(graph_bytes, row=445) == exact_original_line_445
```

Both APIs are passive and use explicit bytes, not paths or commands in data.
The declaration is a JSON object with nonempty name, url, license and preparation,
plus kind dataset or synthetic. Unknown fields and the entire exact declaration
are retained. Declarations/hashes do not authenticate a source or resolve rights.

## What the projection means

The published [UCI270 page](https://archive.ics.uci.edu/dataset/270/gas+sensor+array+drift+dataset+at+different+concentrations)
(DOI [10.24432/C5MK6M](https://doi.org/10.24432/C5MK6M)) describes a class;
concentration header followed by ordered feature1..128 tokens. Its class labels
and ppmv concentration are source declarations. The
[dataset paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC4510048/) describes processed
responses from a16-sensor array, not raw resistance time series or odor ratings.

This path reuses the repository's research convention
org.opensmell.experimental.sensor-array.features0.1: eight supplied features per
sensor (delta_r, normalized_delta_r, three rising and three decaying EMA fields),
in source order. It does **not** recompute a normalization, feature, concentration
or chemical classification. Negative feature values, declared zero and lexical
source tokens remain distinct. Feature units are not guessed or relabeled ppmv.
The only declared ppmv condition is the source concentration, not an actuator dose.

Known Stimulus, ObservationTarget and Observation resources are reused. Each
selected row gets its own stimulus/observation occurrence. IDs bind this input
fingerprint, declaration bytes, batch and row; they are generated abstractions,
not UCI-native IDs or cross-file person/chemical joins. The composite array target
is also generated. Stimulus.source is absent: the source supplies a class label, not a source-native
chemical resource reference. No Chemical resource or chemical equivalence is inferred.

The result scheme remains **opaque and experimental** to ordinary readers. No
schema/registry/Core or RFC maturity is promoted. Import and extraction validate
this application projection, while generic inspection validates only known graph
structure and reports its own limited coverage. No default mapper or device plan
is created from sensor features.

## Source retention, bounds and consistency

Input batch bytes are bounded to8MiB, each physical line to16KiB, raw declaration
to64KiB and selected rows to16. The graph must stay within the existing1MiB Node
reader bound; a large declaration/selection may require fewer rows. Nothing
truncates to fit. Source numbers must be finite and round-trip their decimal value
through the supported numeric projection; unsupported precision/underflow refuses
rather than silently rounding. Raw source bytes still retain lexical spelling,
CRLF, scientific notation and signed zero. Selected indices must be exactly1..128
in order: extra/missing/duplicate features or unsupported class labels refuse.

The whole batch gets SHA256, byte count and physical line count. **Only selected
exact lines** (with byte offsets/hashes) and the declaration are embedded under
org.opensmell.experimental.gas-sensor-import0.1. The unselected batch is NOT
recoverable from this graph and is not semantically validated; keep it separately.
This bounded choice permits actual multi-megabyte batches without widening the
independent reader's bound. Extraction never claims to reconstruct the whole file.

Move the graph, remove the original input paths, and extraction still recovers
any selected line exactly. It recomputes the complete projection from retained
records/declaration and refuses a changed value, ID, reference, scheme or snapshot.
An unembedded parent fingerprint, line number or offset cannot be authenticated
without the parent input. An unsigned self-consistent import is not a signature.
To change supplied data, reimport explicit source bytes into a NEW file. Ordinary
unknown graph conventions remain untouched by the generic readers.

## Extracted kit walkthrough and independent Node

The ordinary/native kit includes SENSOR_IMPORT.md, an **authored synthetic**
data/synthetic_gas_sensor.dat and declaration in data/synthetic_gas_sensor_source.json.
After installing its wheel and locally packed graph-reader npm package:

```sh
opensmell import-gas-sensor data/synthetic_gas_sensor.dat --batch 1 --rows 2 1 --source data/synthetic_gas_sensor_source.json --output synthetic-sensors.osmell
node node_modules/@opensmell/graph-reader/cli.cjs synthetic-sensors.osmell --copy transferred-sensors.osmell
opensmell extract-gas-sensor-record transferred-sensors.osmell --row 2 --output selected-line.dat
```

Node returns partial/exit3 for the opaque sensor scheme/numeric limits,
while copying the entire exact graph. Python extraction from that transferred,
moved graph revalidates the projection and recovers the line. This is independent
software interoperability, not third-party adoption or physical sensor validation.
The SDK API is also checked with a no-child guard in existing ordinary/clean and
native Linux/Windows kit gates; no new CI job is added. Only synthetic records are
bundled in CI/artifacts, never downloaded UCI data.

## Use the retained features in pandas, R or another CSV consumer

A separate installed passive entry exports a specialized CSV view ONLY after
recomputing the complete sensor import from its retained lines/declaration:

```sh
opensmell sensor-feature-table transferred-sensors.osmell --output features.csv
```

SDK: `gas_sensor_feature_csv(graph_bytes)` from
`opensmell.experimental.gas_sensor` returns the identical UTF8 CSV bytes. It does
not change observation-table: the generic observation projection still leaves
sensor features opaque. No ordinary reader or scheme registry changes semantics.

The CSV has128 rows per retained Observation in caller selection/source feature
order. Each row includes graph/input/declaration/source-line hashes, batch/source
row and generated observation/stimulus/target IDs, feature index1..128, sensor
position1..16, the existing feature name and **value_token** copied from the exact
retained line. source_class_token and concentration_ppmv_token also keep original
text. Signed zero, scientific notation, signs and decimal spelling are not
normalized or parsed into new floating measurements by this view.

concentration_unit is ppmv, as explicitly declared by the source contract.
feature_unit is empty and feature_unit_presence is unspecified: the exporter never
guesses per-feature units, scales, calibration or odor meaning. Do not treat ppmv
as a feature unit or an actuator dose. These128 rows are features of ONE supplied
observation, not128 independent measurements or new outcomes of an OpenSmell run.
No aggregation, imputation, normalization, classification or rendering occurs.

Keep the original graph alongside this CSV for complete declaration, unknown
fields and exact selected source recovery; the CSV is not a new lossless graph
serialization or source authentication. A stale/unsupported import refuses before
CSV creation and an existing destination is preserved. Omit --output for stdout;
'-' reads a graph from stdin. Existing1MiB graph/selected-line limits still apply.

For explicit token-preserving analysis in pandas, read text without default NA
coercion; no pandas dependency is added to the SDK:

```python
import pandas as pd
features = pd.read_csv('features.csv', dtype=str, keep_default_na=False)
assert (features['feature_unit_presence'] == 'unspecified').all()
# Choose numeric interpretation/calibration separately for your analysis.
```

R or another CSV tool can likewise load columns as text; R was not executed in
this implementation proof. The existing kit gates compare API/CLI CSV bytes,
all source tokens and a separate Node CSV consumer after moving/removing input
paths, including stale export and collision refusal. This is repository-owned
software interoperability, not independent adoption or measured odor evidence.

## Reproduce with separately supplied UCI data

On2026-12-04, UCI metadata lists CC-BY-4.0, while its older descriptive text states
research-only use and asks for citations to Vergara et al. and Rodriguez-Lujan et
al. Record **both** notices in license/preparation context; this importer neither
resolves that discrepancy nor re-licenses the data. Source acquisition and any
redistribution remain separate explicit choices. No corpus is in this kit.

From the source checkout, provide a built kit, your batch and declaration:

```sh
python -m tools.verify_installed_sensor dist/kit.zip --batch-file /caller/batch1.dat --source /caller/source.json --batch 1 --rows 445 1 --output /new/local-evidence
```

This installs local wheel/npm packages outside the checkout, compares SDK/CLI
bytes, transfers via installed Node, removes input copies, moves the graph and
recovers exact rows and exports their exact-token feature CSV, also consumed by
a separate Node program. It checks stale projection/export, missing selection
and collisions.
The output may contain caller selected source records: keep it local unless
separately authorized to redistribute. Python build dependencies are inherited;
clean dependency closure is verified separately by the existing offline kit job.
Omit --batch-file/--source to use the declared synthetic fixture instead.
