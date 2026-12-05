# Historical sensor-class baseline (optional example)

Run the installed SDK's retained sensor CSVs through an actual scikit-learn
pipeline, with caller-selected train/test observations from distinct batches.
This example predicts supplied historical **class tokens**, not odors, chemical
identity, concentrations, actuator settings or drift compensation. It is not a
full-dataset benchmark or an independent developer adoption claim.

## Try the extracted kit

Install the kit's wheel as in START_HERE.md. In your chosen virtual environment,
explicitly install the optional pinned analysis stack; the example never runs pip
or fetches data. These dependencies are NOT SDK dependencies and are NOT bundled
in the existing closed offline SDK target. Offline analysis requires separately
preparing these wheels; the closed SDK kit alone does not provide scikit-learn.

```sh
python -m pip install --only-binary=:all: -r sensor-analysis-requirements.txt
python prepare_sensor_analysis.py --output-directory synthetic-analysis-inputs
python sensor_baseline.py --train synthetic-analysis-inputs/train.osmell synthetic-analysis-inputs/train.csv --test synthetic-analysis-inputs/test.osmell synthetic-analysis-inputs/test.csv --output-directory synthetic-analysis-result
```

The authored synthetic example has four training observations (two classes,
two per class), two test observations, two informative features and126 constant
features. Its expected confusion matrix is `[[1,0],[0,1]]`. This is a structural
software check with invented values, not an accuracy claim about sensor data.
No source corpus is copied or downloaded by these scripts.

In a checkout the two scripts are examples/sensor_analysis/prepare_synthetic.py
and examples/sensor_analysis/baseline.py, with requirements.txt in that directory.
Use a locally built wheel outside the checkout for the installed proof.

## Supply your retained historical inputs

Use the [selected sensor importer](sensor-import.md) / extracted SENSOR_IMPORT.md
to import explicit source lines and produce their exact feature CSVs:

```sh
opensmell import-gas-sensor /caller/batch1.dat --batch 1 --rows 1 2 85 86 --source /caller/source.json --output train.osmell
opensmell sensor-feature-table train.osmell --output train.csv
opensmell import-gas-sensor /caller/batch2.dat --batch 2 --rows 1 2 71 72 --source /caller/source.json --output test.osmell
opensmell sensor-feature-table test.osmell --output test.csv
python sensor_baseline.py --train train.osmell train.csv --test test.osmell test.csv --output-directory analysis
```

The row numbers above illustrate caller choices, **not a recommended split**;
inspect your source labels and choose rows explicitly before any score is seen.
Do not tune the split/model on the reported test score. The source declaration
must describe acquisition, preparation, terms and any caller selection policy;
it is retained exactly with unknown fields. Respect the source terms discussed
in SENSOR_IMPORT.md. Downloaded historical records are not bundled in the kit.

Exactly one retained graph/CSV pair per partition, up to16 observations each.
Training requires at least two classes with at least two observations per class;
test must explicitly contain exactly those classes (one or more each). No random
split, class balancing, pairing, missing-value repair or implicit row selection.
Rows absent from a retained graph cannot be recovered or analyzed by this entry.

Before loading the optional scientific libraries, the example reconstructs each
complete import via the installed gas_sensor_feature_csv API and requires exact
CSV byte equality. Edited, reordered, mixed or incomplete CSVs and stale graphs
refuse before output. To change a selection/value, explicitly reimport/export a
new source graph and CSV; do not hand-edit a CSV and claim source consistency.
Existing bounds remain: graph1MiB; this consumer bounds each CSV to2MiB.

Train/test batches and parent-input fingerprints must differ. Shared observation
IDs, parent rows and identical exact source-line hashes refuse. These conservative
checks may reject legitimate byte-identical repeated records; choose a different
explicit trial rather than bypassing them. Different declared batches/hashes do
not authenticate acquisition independence, chronology or instrument calibration.
This example does not validate drift, a shared physical target or causal effects.

## Fixed scientific policy and output

All128 ordered source features become binary64 inputs. Numeric interpretation
occurs here explicitly; original lexical tokens stay in the retained CSV/graph.
Class token is the target. Concentration, batch, source row and IDs are metadata,
never predictor columns. Feature units remain unspecified: standardization is an
explicit mathematical policy, not physical unit conversion or calibration.

The pinned pipeline is StandardScaler followed by NearestCentroid with Euclidean
distance, uniform priors and no shrinkage. Fit uses ONLY training rows, including
scaler mean/population variance (ddof0). Constant features have scale1. Both
partitions use that fitted transform. There is no tuning, imputation or feature
selection. Ties follow the pinned estimator's deterministic class-order behavior;
no probability/confidence or deployment/generalization guarantee is supplied.

A NEW output directory contains exact inputs/train.osmell, train.csv, test.osmell
and test.csv, a copy of baseline.py, a readable model.json (means, variances,
scales, feature order, class centroids), predictions.csv and report.json. The
report records source selections/hashes, per-class support, accuracy, balanced
accuracy, confusion matrix with true rows/predicted columns, warnings and actual
Python/library versions. No executable model pickle is written. Unsupported
numeric results refuse before output. Source/model refusal creates no directory;
later IO failure may leave status.json incomplete. Files are best effort, not an
atomic database or authentication. Require complete status and report.

Move the result, remove original input copies and rerun from retained inputs:

```sh
python moved-analysis/baseline.py --train moved-analysis/inputs/train.osmell moved-analysis/inputs/train.csv --test moved-analysis/inputs/test.osmell moved-analysis/inputs/test.csv --output-directory reanalysis
```

In the recorded runtime, report/model/predictions are identical. Pinned Python
packages are not a guarantee of byte-identical numerics across CPUs/platforms;
versions and sources make differences inspectable. Scientific dependencies are
trusted native code and may probe system libraries (for example ldconfig through
threadpoolctl). This optional analysis example is not a no-child sandbox. The
installed passive SDK APIs retain their existing no-transport/no-child proofs.
There is no physical command, flash, odor measurement or new sensor acquisition.

The baseline follows the primary scikit-learn documentation on
[train-only preprocessing](https://scikit-learn.org/stable/common_pitfalls.html),
[StandardScaler](https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.StandardScaler.html)
and [NearestCentroid](https://scikit-learn.org/1.7/modules/generated/sklearn.neighbors.NearestCentroid.html).
The recipe pins1.7.2 for Python3.10+ example compatibility, not a claim that it is
the latest release. Existing SDK schemas/protocols/RFC maturity are unchanged.

## Repository verification

```sh
python -m pip download --only-binary=:all: -r examples/sensor_analysis/requirements.txt --dest /caller/analysis-wheels
python -m tools.verify_installed_sensor_baseline dist/kit.zip --analysis-wheelhouse /caller/analysis-wheels --output /caller/NEW-synthetic-proof
python -m tools.verify_installed_sensor_baseline dist/kit.zip --analysis-wheelhouse /caller/analysis-wheels --train /caller/train.osmell /caller/train.csv --test /caller/test.osmell /caller/test.csv --output /caller/NEW-historical-proof
```

Prepare the optional wheels explicitly first. The verifier installs them and the
local SDK wheel in a fresh environment outside the checkout, runs the
copied entry, checks source retention/refusals, removes input copies, moves the
output and re-executes its retained script. SDK build dependencies are inherited;
the scientific stack comes from the explicit local wheelhouse. This is separate
from the closed offline SDK dependency proof. The
existing interoperability CI job exercises synthetic data only. No new CI job,
corpus redistribution, physical compatibility or adoption evidence is implied.
