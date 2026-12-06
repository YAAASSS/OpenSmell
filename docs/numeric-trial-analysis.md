# Explicit numeric Observation / trial association

Experimental copied application entry, using the installed SDK's existing dossier,
receipt and one-use ID binding checks. It joins a graph from the
[numeric sample bridge](lsl-numeric-observations.md) to separately supplied Python
or Node experiment receipts. It never acquires samples or launches an endpoint.
No SDK API/dependency, receipt version, normative scheme or device protocol changes.

## Try in the extracted kit

Install its Python wheel and both local JavaScript tarballs as described in
START_HERE.md. Prepare a numeric graph with `LSL_NUMERIC_OBSERVATIONS.md` first.
The graph retains one explicitly selected sample, all original capture bytes and
the caller's channel/property/unit/origin policy. Keep the three copied scripts
`numeric_trial_analysis.py`, `lsl_numeric_observations.py` and
`lsl_numeric_capture.py` together. The association entry needs no pylsl.

Separately prepare a software comparison and its Python/Node receipts:

```bash
python try_kit.py --comparison --duration 0.1 --output-directory comparison --simulate
```

This explicit `--simulate` command runs only the fixed software endpoints. Neither
these runs nor numeric timestamps establish that the samples came from those
trials. For a caller-owned dossier use its actual retained receipt instead.

Choose the association yourself. This example explicitly selects trial `first`
and the sole Observation of the bridge graph; it does not search for matching
timestamps, odor IDs, properties or values:

```python
import csv, json
from pathlib import Path
observation = json.loads(Path("numeric-graph.json").read_bytes())["resources"][2]["id"]
with Path("numeric-bindings.csv").open("x", newline="") as stream:
    writer = csv.writer(stream)
    writer.writerow(["trial_id", "observation_id", "caller_note"])
    writer.writerow(["first", observation, "Independent authored fixture association, not causal evidence"])
```

Use the copied entry outside the repository:

```bash
python numeric_trial_analysis.py analyze comparison/dossier --report comparison/reports/python.json --observations numeric-graph.json --bindings numeric-bindings.csv --output-directory numeric-python
python numeric_trial_analysis.py analyze comparison/dossier --report comparison/reports/node.json --observations numeric-graph.json --bindings numeric-bindings.csv --output-directory numeric-node
python numeric_trial_analysis.py reanalyze numeric-python --output-directory numeric-python-again
```

For this three-trial example, **exit3 and status `partial` are expected**: only the
first trial has a caller-supplied Observation. Numeric counts are `[2,0,0]`; the
third command repeats a plan but creates no additional Observation. `numeric.csv`
has the two selected properties (`0.0`, `-0.0`) in policy order and the receipt
state beside each value. The Python and Node numeric CSV files are identical
for these completed software receipts. Requests/execution IDs remain distinct in
`trials.csv` and the retained original receipts.

Exit0 means complete coverage of this bounded join, not scientific validation.
Exit1 means invalid/stale input or an output collision. Ambiguous/unmatched binding
rows are retained and excluded from numeric rows, with partial coverage; they do
not silently become successful associations. A missing Observation creates no
numeric row, rather than a measured zero.

## Move, preserve and reanalyze

Each new output directory contains:

- `analysis.json`: numeric application result, original SDK analysis/coverage,
  exact retained dossier snapshots, receipt/graph/binding bytes, unknown content
  and explicit limits;
- `dossier/`: complete verified dossier inputs, manifest and exact plan bytes;
- `report.json`, `observations.json`, `bindings.csv`: the original supplied bytes;
- `numeric.csv`, `trials.csv`: derived views with selected values and separately
  reported receipt states.

Move the whole directory and remove the original dossier, graph, receipt and
binding paths. `reanalyze` works from the moved directory alone. It reuses the
SDK loader/receipt checks, reproduces the numeric graph from its capture/policy,
then checks the retained analysis and CSV bytes against fresh passive computation.
Editing a derived CSV, source, plan, receipt or analysis refuses before creating
a new output. For intentional input changes call `analyze` with a fresh explicit
input set and output directory. No reconnect, retry or automatic resume occurs.

Source snapshots are read once through the SDK dossier loader and reconstructed
in a private temporary directory for subsequent checks; caller paths are not
re-read for export. The normal entry validates before reserving its output.
Output directories are exclusively created. A failed write can leave an
`incomplete` marker; these are best-effort filesystem writes, not database
transactions or crash durability. Every original input remains separately retained.

## Keep acquisition and execution separate

`source_timestamp` remains the raw remote LSL stamp and `arrival_lsl_clock` the
receiver's local LSL clock. No offset estimation, ordering repair, resampling or
time-based matching is performed. The numeric graph's declared origin and exact
unit presence survive. No odor rating, chemical identity, stimulus or calibration
is inferred; stimulus stays unspecified in the bridge graph.

A supplied Observation can be associated with a stopped, rejected, unknown,
unattempted or unfinished trial. The value is retained beside that declaration;
it is **not evidence that the trial acquired it or caused it**. Completion never
generates a measurement. Reusing the same Observation in two binding rows is
ambiguous even if trial IDs differ; all its numeric joins are excluded. Unbound
trials remain in the table with zero joined-value count, not measured zero values.

The existing SDK `analyze-experiment` remains unchanged and correctly reports the
application numeric result as opaque. This copied entry interprets only the exact
revalidated bridge graph, discharges its two expected opaque-projection issues in
its own coverage, and keeps the full original SDK result/issues unchanged inside
`analysis.json`. Other receipt, binding and coverage issues remain visible.

Bounds reuse the existing contracts: one bridge graph <=4MiB, receipt <=64MiB,
bindings <=64KiB/4096 rows, normal dossier <=16 trials with combined plans <=16MiB.
Analysis JSON/derived CSV reads are bounded at256MiB. Sources and hashes establish
consistency, not authentication. A party can manufacture a mutually consistent
unauthenticated dataset; no cryptographic measurement attestation is claimed.

## Evidence and exit criterion

The existing optional LSL CI gate now runs actual separate authored LSL
source/receiver processes, the extracted installed bridge, and actual installed
Python/Node software comparison receipts through this normal entry. It verifies
equal numeric CSV, a real installed Python Stop receipt, an owned separate
software fixture that exits before its second render reply (unknown + unattempted
tail), ambiguous exclusions, moved self-contained reanalysis after original paths
are removed, collision and changed-CSV refusal. The loss fixture is retained in
the proof; it does not demonstrate physical link-loss detection.

`tests/test_numeric_trial_analysis.py` also checks passive no-process operation,
unknown/rejected/stopped/unattempted declarations, a complete one-trial join,
Node receipt fixtures, exact snapshots, missing/duplicate bindings and altered
source/receipt/plan/CSV refusal. No physical commands, flash, odor diffusion,
clock synchronization, causal attribution or outside adoption is established.

Close this bounded acquisition-to-experiment link after its usable proof; do not
expand it into an LSL recorder, association heuristic or diagnostics catalogue.
