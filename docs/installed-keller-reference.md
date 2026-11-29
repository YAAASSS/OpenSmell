# Installed pinned scientific preparation (experimental)

`opensmell prepare-keller-reference` and the experimental SDK prepare three
explicit observations from the exact documented Keller/Vosshall2016 publisher
supplement. A user with the wheel and normal dependencies needs no checkout,
copied script, Node or optional Excel/scientific library. The developer kit
includes this guide as `INSTALLED_KELLER_REFERENCE.md` and links it from
`START_HERE.md`. This is one frozen
reference preparation, not a general Excel importer or source catalog.

Obtain Additional file1 explicitly from the publication linked in the
[existing source guide](perceptual-csv-import.md#pinned-published-source-trial)
and review its rights notice. No source file or scientific rows are bundled or
automatically downloaded. The API requires bytes with SHA256
`efcb1b07558431c869c5578abcd3fa1e4405a38cc68a8b1c1621594c673d9f62`.
The CLI reads a local file up to20MiB, with no caller-supplied hash override.

```sh
opensmell prepare-keller-reference /path/to/12868_2016_287_MOESM1_ESM.xlsx --output-directory public-prepared
opensmell import-keller-cohort public-prepared/observations.csv --source public-prepared/source.json --rows 1 2 3 --output public-cohort.osmell
opensmell observation-table public-cohort.osmell --output public-table.json
```

The new directory contains `observations.csv`, `source.json` and
`preparation.json`: exact projected CSV bytes, source attribution/license/scale
and worksheet selection, plus a passive inventory with hashes/lengths and limits.
The original workbook is fingerprinted, **not embedded or recoverable**. These
hashes identify bytes, not authenticated authorship or scientific validity.

Default selection stays source observations2500,2501,0 in that order, worksheet
rows2504,2505,4, header row3; only columns C,D,E,F,M,N,P,Q,S:AL. Header padding is
stripped; numeric XML text remains text, missing cells stay blank, never zero.
Selected formulas refuse instead of evaluating cached values. ColumnR familiarity
is intentionally omitted: worksheet header labels1..100, article methods0..100.
The declaration retains this unresolved discrepancy; no rescaling, joins,
averaging, demographic inference or detection inference occurs. Unselected cells
are not a promised lossless workbook projection.

Expected prepared CSV:618bytes, SHA256
`57e9cd4b41bc69d8813726ae80442b177ae52b4e6100ac56872c546db94f991c`.
The cohort has3 accepted observations, including one with no numeric results;
the table has numeric counts8/0/3. An accepted observation does not promise a plan.
An explicit caller perceptual profile binding flower/grass/wood toCH0/1/2 maps
first observation to.26/.38/.89. These historical source ratings and illustrative
channel choices do not prove calibrated odor delivery or a new trial outcome.

For planning, inspect the cohort context's explicit observation IDs and follow
[the normal profile/plan path](perceptual-csv-import.md). A software endpoint and
its expected identity must be chosen separately through the normal execution
entries. Preparation itself never plans, launches a child or opens a device.

For another explicit selection within that exact workbook:

```sh
opensmell prepare-keller-reference /path/to/12868_2016_287_MOESM1_ESM.xlsx --observations 1 2500 2501 --output-directory caller-prepared
```

Select1..100 unique nonnegative zero-based source indices, in caller order.
Missing source rows, duplicate/invalid indices or a projected CSV over512KiB
refuse before output; existing downstream graph/context bounds still apply.
No sample eligibility, person/chemical equivalence or missing values are inferred.
Default CSV digest above describes only the historical selection, not every choice.

SDK:

```python
from opensmell.experimental.keller_reference import prepare_keller_reference, write_keller_reference
csv_bytes, declaration = prepare_keller_reference(workbook_bytes, observations=[1,2500,2501])
report = write_keller_reference(workbook_bytes, 'new-public-preparation', observations=[1,2500,2501])
assert report['execution'] == 'not_attempted'
```

Validation completes before exclusive directory creation. Existing directories,
files or symlinks refuse without replacement. The report marker stays incomplete
if a later filesystem write fails; no crash-safe database guarantee. CLI exits:
0 prepared,1 invalid source/selection,2 filesystem error/collision. Inputs are not
rewritten. The historical standalone script remains independent and unchanged;
its frozen CSV/declaration behavior is checked for parity. Existing consumers,
Core/device contracts, bounds and Draft RFC maturity remain unchanged.

## Reproduce the installed public-source proof

```sh
python -m build --wheel
python -m tools.offline_dependencies --output /new/dependencies
python -m tools.verify_installed_keller_reference dist/opensmell-0.1.0-py3-none-any.whl --dependency-directory /new/dependencies --workbook /path/to/12868_2016_287_MOESM1_ESM.xlsx --output /new/public-proof
```

Acquisition of normal dependency wheels is a separate explicit connected step.
The verifier installs local wheels into a fresh no-inheritance venv on the existing
Linux x86_64/CPython3.12 clean target, excludes Node/optional imports, checks actual
API/CLI parity and historical CSV digest, removes copied original/preparation
paths, recovers selected CSV from the cohort, compiles an explicit policy, refuses
the unmeasured selection and runs installed simulator completion/Stop/link loss.
It never downloads or redistributes the publisher workbook. Software receipts are
not physical or measured olfactory evidence; independent adoption is unobserved.

Without `--workbook`, the verifier reports `passed-negative-only` and
`public_trial:not_run`: installed wrong-hash/missing-input refusal only. CI uses
that mode without network interfaces, plus structural/formula/parity unit fixtures
whose test hash is patched internally. Those fixtures are not publisher evidence
and no public hash override is exposed. The actual publisher trial must be run
and reported separately; absence of a source is never silently replaced by a
synthetic success claim.
