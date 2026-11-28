# Quantitative workspace from the installed wheel (experimental)

An external developer can now try the quantitative data-to-dossier path using
only the installed SDK and its normal dependencies. No checkout fixtures, Node,
browser or optional scientific library is needed. This is a declared synthetic
software walkthrough, not new participant data, calibrated odor delivery or
independent adoption. The historical semantic `init-workspace` starter remains.

```sh
opensmell init-quantitative-workspace my-quantitative-workspace
cd my-quantitative-workspace
```

Open the generated `README.md` and follow its installed commands. It includes
the full installed walkthrough:
streaming selection of original records2,1,3,4 -> cohort import -> observation
table -> three explicit per-trial plans -> separately selected installed simulator.
Expected:3 accepted observations (one unmeasured),1 refusal,6 numeric measurements;
first/third policy CH0=.26,CH1=0,CH2=.89 and second CH0=.2,CH1=.8. Durations are
5s,0.1s,0.2s. Zero remains zero, absent ratings remain absent, unknown fields and
raw context remain retained. No default profile or scientific eligibility rule.

The generated instructions include completion, a separate Stop-first run with
its unattempted tail, the existing completion/Stop/link-closure lifecycle trial,
and exact recovery of the small selected CSV. Acceptance, software completion,
unknown execution, physical output and measured odor results remain distinct.
The installed simulator has no physical mode. Choose its command and pinned
identity separately; initialization never imports, plans, spawns or sends.

The directory must be new, even if an existing one is empty. Initialization
creates only `README.md`, `observations.csv`, `source.json`, `profiles.json`,
`trials.csv`, `associations.csv` and `workspace.json`. The manifest format is experimental
`org.opensmell.experimental.quantitative-starter-workspace`0.1, with original
file hashes/lengths and explicit limits. It is not a prepared dossier or approval
to execute edited files. Later filesystem failures may leave incomplete output;
no crash-safe persistence guarantee is made. Paths/files are not overwritten.

The fixed trial resource IDs belong to the exact packaged CSV basename/bytes,
source declaration and documented selection order. After edits, re-import and
explicitly choose accepted observation IDs, durations and profiles before
repreparing into a new dossier. Hashes are consistency checks, not signatures.
The authored starter resources are marked byte-preserving in Git attributes so
automatic checkout line-ending conversion does not silently invalidate those IDs.
The selector's full-input fingerprint does not make an unembedded source
recoverable; `extract-keller-source` recovers only the small selected CSV.
Existing selector/cohort/table/dossier/frame/live bounds apply independently;
this tiny fixture makes no dataset-scale, hardware or outside-adoption claim.
Core/device contracts and Draft RFC maturity are unchanged.

The developer-kit archive includes this guide as `QUANTITATIVE_STARTER.md` and
advertises the same installed command in `START_HERE.md`. The wheel supplies all
workspace inputs; the kit does not need another copied template tree. Use the
Python-only path without npm, or keep the separate Python/Node kit trials.

SDK initialization is equally passive:

```python
from opensmell.experimental.starter import init_quantitative_workspace
report = init_quantitative_workspace('new-quantitative-workspace')
assert report['execution'] == 'not_attempted'
```

## Reproduce the clean installed proof

The same first pinned dependency target as the existing offline kit is used:
Linux x86_64,CPython3.12,glibc>=2.28. Dependency acquisition is explicit; the
verifier itself installs only local wheels into a clean venv, disables user and
system sites, excludes Node from `PATH` and checks optional packages are absent.
No checkout data or endpoint script is copied into the workspace.

The walkthrough also runs passive `analyze-experiment` with explicit associations
to the separately supplied historical synthetic input graph. It exports six CSV
numeric rows with trial counts4/2/0 alongside three completed software receipts;
the third historical observation has categorical context but no numeric data.
`joined` means projection coverage, not newly measured outcomes. Completion
never manufactures a measurement; no units/scales are converted or pooled.

```sh
python -m build --wheel
python -m tools.offline_dependencies --output dist/quantitative-dependencies
python -m tools.verify_installed_quantitative_starter dist/opensmell-0.1.0-py3-none-any.whl --dependency-directory dist/quantitative-dependencies --evidence-directory dist/quantitative-proof
```

It executes the actual packaged README command blocks, checks explicit analysis/CSV export, source recovery,
distinct profiles, missing/zero/refusal semantics and exact inventory, then moves
the dossier and removes original paths. A separately chosen trusted test wrapper
deliberately loses the second installed simulator reply: `completed,unknown,
not_attempted`, two renders, no retry. Collision and hash-consistent stale policy
checks prove no child starts. Retained evidence includes runtime versions,
workspace, dossier, receipts and command/traffic records. CI repeats this proof
with no network interfaces in the existing clean offline job; other platforms
retain their separate test scope.

Exit: close this first quantitative starter once the installed path and CI pass.
Do not expand a template catalog or infer mappings, eligibility or physical
effects. Human electrical/olfactory observations and independent adoption remain
separate whole-kit evidence gates.
