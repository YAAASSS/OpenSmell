# Standalone Node sensor-model inference

Experimental copied consumer for the [retained sensor baseline](sensor-baseline.md).
Node22+ reads the nonexecutable scaler/centroid JSON without Python, scikit-learn,
npm installation or SDK runtime dependencies. It never fits a model, executes
retained code, opens a device or guesses feature units/chemical identity.

## Normal command from the extracted kit

First prepare a complete baseline with its existing Python/optional scientific
recipe. That is a separate explicit training step; only the consumer is Node-only.
Keep `sensor_predict.cjs` beside `sensor_json.cjs` (the existing lossless JSON helper).

```bash
node sensor_predict.cjs /caller/baseline --output-directory /caller/node-predictions
```

The CLI predicts the **retained test partition** of that baseline, in caller
selection order. It reads fixed files only, checks report/status/inventory and
byte hashes, the supported model parameters, declared train/test separation,
class tokens and known source-line/table/result bindings. No new test split,
training, tuning, imputation or field selection occurs. Concentration, batch,
source IDs and true class are metadata, never input features.

A NEW directory contains `predictions.json`, `predictions.csv`, `status.json` and
`source/` with every exact original baseline file: report/status/model, four
input graph/CSV files, Python reference predictions and retained baseline.py.
The Python script is copied as opaque provenance and **never executed**.
Unknown source/declaration/report/model JSON fields, including integers unsafe
for JavaScript arithmetic, survive in these original bytes. They are not rounded
and reserialized into a replacement graph or model.

Move the output, remove the original baseline and repeat from its retained source:

```bash
node sensor_predict.cjs moved-node-predictions/source --output-directory node-again
```

In the same recorded Node runtime, JSON and CSV results are identical. Sources
and results have no original-path dependency. Each row keeps Observation ID,
source batch/row/line hash, true source class token, Node-predicted class token,
Python reference class and agreement. JSON also includes all class distances,
exact ties, model hash and actual Node version.

Exit0: complete predictions agree with the retained Python reference. Exit3:
valid inference completed but at least one class differs; the difference is
retained, not silently corrected. Exit1: invalid/stale input or output collision,
with no new result directory for validation failures. Unsupported feature order,
partial files, changed model/CSV/source hashes and inconsistent known projections
refuse. Mutually rewriting sources/hashes can declare a different unauthenticated
dataset; these checks are not signatures or scientific authenticity.

Output uses exclusive directory creation and an incomplete status until writes
finish. Existing outputs never get replaced. Filesystem IO is best effort, not a
transaction/durability guarantee. Retain the whole directory for full provenance.

## Reusable CommonJS API for new caller-owned vectors

The API is useful independently of the retained-test command. The caller supplies
exactly128 finite JavaScript Number values in the model's declared order, and is
responsible for their acquisition, units and feature computation. The API does
not validate a source graph or associate the values with a measured outcome.

```javascript
const fs = require('node:fs');
const {predict} = require('./sensor_predict.cjs');
const model = fs.readFileSync('/caller/baseline/model.json');
const values = Array(128).fill(0); // explicitly authored input, not a sensor reading
const result = predict(model, values);
console.log(result.predicted_class_token, result.squared_distances);
```

Each input is standardized with the retained training mean/scale, then compared
to the retained standardized class centroids with squared Euclidean distances.
Uniform priors/no shrinkage are required. No training parameters are recomputed.
An exact minimum-distance tie selects the first retained model class; all tied
tokens are reported. This follows the bounded nearest-centroid use case of the
[pinned scikit-learn1.7 documentation](https://scikit-learn.org/1.7/modules/generated/sklearn.neighbors.NearestCentroid.html).
No confidence, probability, deployment or generalization guarantee is supplied.

Floating-point evaluation order can differ from NumPy/scikit-learn. Class
agreement is measured on the supplied trials, not promised for every near-boundary
vector or bit-identical distance. Overflow/nonfinite standardization/distances,
booleans/strings, invalid dimensions, repeated classes, unsupported policies,
negative variance or zero/negative scale refuse. Constant training features
require variance0/scale1. A disagreement remains visible instead of changing
parameters to match the reference.

## Scope and evidence

CLI inputs are bounded: report1MiB, status1KiB, model256KiB, each graph1MiB,
each CSV2MiB, reference predictions/code64KiB. At most16 retained Observations
per partition,128 ordered features,2..6 distinct class tokens. Known numeric
source tokens must round-trip without decimal loss; concentration is not used
as a predictor and feature units stay unspecified. JSON nesting/token limits
come from the existing lossless reader helper.

The CLI verifies the known source/table/result subset and byte bindings. It does
**not** rerun the complete SDK importer, UUID derivation, all graph extension
semantics or training. Keep the original SDK baseline preparation and exact source
files; ordinary sensor scheme/RFC maturity remains unchanged.

The existing optional scientific baseline CI proof now checks actual installed
Python training -> copied Node consumer outside the checkout, a Node-only PATH,
child-process calls denied, exact source retention, moved identical repeat,
stale-file refusal and no-overwrite. Unit fixtures additionally cover new vectors,
negative/zero/constant features, exact ties, unsupported/reordered parameters,
incomplete and rehashed inconsistent inputs and explicit prediction disagreement.
Authored unit reference models are distinguished from actual scikit-learn runs.

A local research comparison also used the separately supplied pinned
[UCI270 source](https://archive.ics.uci.edu/dataset/270/gas+sensor+array+drift+dataset+at+different+concentrations):
first two selected records per class from batch1 for training and batch2 for test,
12 records each. Node agreed with Python on all12 predictions; only6 matched the
source class. This tiny illustrative split is not a full-corpus benchmark or
odor-prediction/calibration claim. Both the page's CC BY4.0 panel and research-only
body notice are retained in preparation context; the discrepancy is not resolved
or relicensed. Corpus bytes are not bundled or committed. Reproduce the exact
preparation with `tools.prepare_sensor_reference_trial` and an explicitly acquired
matching archive; no downloader runs in the consumer.

Close this first portable inference slice after its installed/synthetic/source
proof. No generic model format, scientific model catalogue, new SDK dependency,
physical command/output, odor measurement or independent adoption is established.
