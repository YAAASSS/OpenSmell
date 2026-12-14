# Retained Scent comparison and supplied Observation analysis

Experimental copied application recipe using ONLY the installed SDK. It connects
ordinary Scent A/B/A dossiers, separately supplied execution receipts, caller
Observation graphs and explicit trial/observation bindings. No new SDK format,
mapper, renderer or analysis semantics are introduced.

## Normal installed entry

With this checkout's wheel installed, first import the source, then prepare:

```sh
opensmell import-mpegv-scent examples/mpegv/authored.xml --source examples/mpegv/source.json --effect authored_a --effect authored_b --output source.osmell
python examples/mpegv/scent_workspace.py prepare --graph source.osmell --policy-a examples/mpegv/plan-policy.json --policy-b examples/mpegv/plan-policy-b.json --observations examples/mpegv/authored-observations.osmell --bindings examples/mpegv/authored-bindings.csv --output-directory work
```

The five inputs are mandatory and copied byte-for-byte into work/inputs/. The
workspace contains an ordinary work/dossier/ prepared-experiment0.2 plus README.
Preparation does not launch a process, choose a transport, acquire an observation
or generate a receipt. It prevalidates the inputs with the existing SDK compiler
and analysis validator, using an INTERNAL unexecuted declaration only; that is
not saved as a receipt. Expected preflight issue codes include missing receipts
and unfinished execution. No measured values are synthesized from a plan.

The included Observation/binding files are WHOLLY AUTHORED SOFTWARE TEST DATA,
not participant measurements or observations elicited by the simulator. The
stimulus is explicitly unspecified. Source provenance says so and unknown fields
are retained. The recipe never relabels caller replacements as authored/synthetic.
A/B/A order and URI-to-command policy remain caller design, not scientific proof.

Choose software execution separately, using the existing installed entry:

```sh
opensmell run-experiment work/dossier --software-command-json '["python","-I","-m","opensmell","simulate-device"]' --expected-device-id opensmell-local-simulator-001 --action complete --output python-receipt.json
python examples/mpegv/scent_workspace.py analyze work --report python-receipt.json --output-directory analysis-python
```

For the independent Node software endpoint, explicitly select:

```sh
opensmell run-experiment work/dossier --software-command-json '["node","examples/lifecycle_adapter/device.cjs"]' --expected-device-id opensmell-node-simulator-001 --action complete --output node-receipt.json
python examples/mpegv/scent_workspace.py analyze work --report node-receipt.json --output-directory analysis-node
```

Node is an endpoint driven by the Python client, not an independent Scent mapper.
Commands are trusted, not sandboxed. The supplied .1s plans produce separately
correlated software receipts. The kit verifier compares both measurement CSVs;
it does not compare varying execution IDs or claim physical reproduction.

## Move, recover and reanalyze

Move the ENTIRE workspace; remove original input copies if desired. inputs/
contains exact source.osmell, policy-a.json, policy-b.json, observations.osmell and
bindings.csv. Analysis first recompiles retained source/policies and checks the
current dossier against them, then calls the ordinary SDK analysis. Mismatched
policies/source/dossier/receipt refuse before a new analysis output is created.
No external source paths or commands are read from these inputs.

Each analysis directory has analysis.json, trials.csv and measurements.csv.
Exact report, observations, bindings and dossier context are in the SDK snapshots.
A new analysis output is required for every reanalysis; collisions never replace
old results. The same receipt reanalyzed after moving produces identical tables.
Source/policy edits require preparing a NEW workspace. Caller observation/binding
edits are explicit new analysis inputs: their bytes/provenance are preserved in
the NEW result, while earlier analysis snapshots stay unchanged. These hashes are
consistency checks, not signatures, acquisition evidence or authentication.

The direct installed entry composes without any recipe extension as well:

```sh
opensmell analyze-experiment work/dossier --report python-receipt.json --observations work/inputs/observations.osmell --bindings work/inputs/bindings.csv --output-directory analysis-direct
```

The workspace recipe additionally checks retained source/policy inputs against the
dossier. The direct SDK entry validates the dossier/receipt and supplied Observation
join under its existing contract. It does not impose that additional workspace
input check.

## Uncertainty and limits

The example has nine supplied values: three per explicitly bound observation.
Zero stays zero; missing and null units remain different via unit_presence.
Unknown data remains in source/context. Duplicate one-use observation bindings
are reported as ambiguous and excluded from joined rows; no ID is guessed.
Completed does not make an observation measured. Values supplied beside stopped,
unknown or not_attempted receipts remain supplied values with those states, never
proof of acquisition. Missing measurements are never filled with zero.

To inspect Stop, explicitly prepare5s policy variants and use the existing
run-experiment --action stop-first. The installed verifier checks stopped then
not_attempted/not_attempted and nine original supplied values; targeted tests
inject second-reply loss and preserve completed/unknown/not_attempted. No retry,
clock mapping, causal attribution, normalization, significance or efficacy claim.

Recipe analyze returns0 joined,3 partial,1 on validation/I/O failure (argparse
usage errors2). The SDK's analysis status joined denotes complete projected
coverage, not scientific validity. prepare returns0 on successful passive writing,
even when coverage would be partial without a supplied receipt.

Existing input limits apply: source1MiB, each policy64KiB, observations8MiB,
bindings64KiB, report64MiB, dossier profiles1MiB, combined plans16MiB and total120s.
Symlink input files refuse. Output creation is exclusive, not a durable transaction;
a later I/O error can leave an incomplete folder. Caller preparation provenance
is not certified. Historical MPEG-V2010 subset remains experimental; no new
Core/registry/RFC maturity/protocol/firmware, physical or third-party adoption claim.

## Extracted kit

Use scent_workspace.py, data/authored-scent.xml,
data/authored-scent-source.json, data/scent-plan-policy.json,
data/scent-plan-policy-b.json, data/authored-scent-observations.osmell,
data/authored-scent-bindings.csv and software/device.cjs in place of repository
paths. SCENT_WORKSPACE.md is this guide. The normal kit verifier exercises actual
installed wheel/Node endpoints, direct analyze-experiment, moved equal reanalysis,
caller replacement provenance, original exact bytes, Stop/partial coverage and
stale/collision refusals. No external corpus download or new SDK dependency.
