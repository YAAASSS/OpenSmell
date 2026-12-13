# Retained Scent plans in ordinary sequences and dossiers (experimental)

Export the checked Scent application plan into the EXISTING offline-plan0.1
format. Its `scent-literal` application mapping profile embeds the entire original
prepared Scent artifact. The existing planner/frame exporter/sequence/dossier
loader now revalidate its source graph, exact policy, selected effect, explicit
URI/duration and capabilities before any lazy transport factory is invoked.
No alternate execution engine, protocol, semantic annotation or time/intensity
conversion is introduced. Existing byte/duration/channel/framing limits remain.

## Installed normal entry

With the repository wheel installed, first import the authored example:

```sh
opensmell import-mpegv-scent examples/mpegv/authored.xml --source examples/mpegv/source.json --effect authored_a --effect authored_b --output source.osmell
opensmell prepare-scent-plan source.osmell --policy examples/mpegv/plan-policy.json --output prepared.json
opensmell export-scent-plan prepared.json --output offline.json
opensmell run-sequence offline.json --software-command-json '["python","-I","-m","opensmell","simulate-device"]' --expected-device-id opensmell-local-simulator-001 --output sequence.json
```

Export/prepare are passive. Run-sequence is an explicit software invocation.
It preserves the exact offline artifact, including the complete prepared source
and policy, in per-step context and keeps acceptance/observed execution separate.
No physical transport is selected by source data. The general frame exporter can
also encode this artifact against separately supplied capabilities without opening
any transport; encoding establishes neither hardware compatibility nor execution.

Python applications call `export_scent_plan(prepared_bytes)` from
`opensmell.experimental.scent_plan`. The ordinary envelope exposes `profile.document`
for the existing prepare-experiment --trial-profiles entry. Never rebuild a profile
by dropping its `prepared` snapshot or silently altering source/duration/capabilities.
No binding list is needed for this mapper: the retained literal policy supplies
all commands. Other semantic/perceptual profiles and old artifacts are unchanged.

## Explicit A/B/A comparison dossier

The copied SDK-only recipe accepts an explicit graph and TWO caller policies:

```sh
python examples/mpegv/prepare_comparison.py source.osmell examples/mpegv/plan-policy.json examples/mpegv/plan-policy-b.json --output-directory comparison
opensmell run-experiment comparison --software-command-json '["python","-I","-m","opensmell","simulate-device"]' --expected-device-id opensmell-local-simulator-001 --action complete --output python-receipt.json
opensmell run-experiment comparison --software-command-json '["node","examples/lifecycle_adapter/device.cjs"]' --expected-device-id opensmell-node-simulator-001 --action complete --output node-receipt.json
```

The authored A/B policies explicitly choose CH0 .25/.75 and .1s on the same
source/effect. This is application policy, not a measured odor comparison or a
claim about relative source intensity. A/B/A order is caller design, not randomized
or scientifically validated. The recipe composes the existing SDK
prepare_experiment_profiles API and returns an ordinary prepared-experiment0.2
with source.osmell, profiles.json, trials.csv and three offline plans. The normal
prepare-experiment CLI can also compile these explicit inputs.

Move the dossier and remove original input copies. The existing loader recomputes
all trial bindings and file hashes before opening software pipes; the receipt
retains manifest, input sources, policy snapshots and per-step plans. Recover the
original prepared artifact from a profile's canonical `prepared` base64 snapshot,
then use extract-scent-plan-source to recover its exact original graph or policy.
Unknown source/policy bytes survive. Snapshot hashes are consistency checks, not
signatures or source authentication. No Observation or acquired measurement is
created by a completed software run.

To demonstrate Stop, explicitly prepare5s policy variants and use the existing
run-experiment --action stop-first. The kit verifier uses those variants for Stop
and .1s policies for completion: terminal stopped then two not_attempted steps,
separately for Python and Node reference endpoints. Unknown after a lost reply
remains unknown, with no automatic retry or inferred completion. Existing request
ID consumption, live capability checks, preflight-all and total120s limits apply.

## Extracted kit

Use data/authored-scent.xml, data/authored-scent-source.json,
data/scent-plan-policy.json and data/scent-plan-policy-b.json for the inputs,
prepare_scent_comparison.py for the recipe and software/device.cjs for Node.
The ordinary/clean-kit verifier exercises actual installed wheel and Node endpoint,
moved exact source recovery, A/B/A completed receipts with distinct execution IDs,
Stop/unattempted tails, collisions and stale refusal. Targeted tests separately
inject lost software replies and ensure no later step is sent.

Node here is an independent SOFTWARE ENDPOINT, driven by the installed Python
client. The installed JavaScript Core dossier loader does not yet support this
application mapping profile; do not claim independent Node Scent mapping. The
separate Node plain-plan client from SCENT_PLAN.md remains usable explicitly.

Source and policy limits of SCENT_PLAN.md apply, plus existing offline8MiB,
combined16MiB, profile bundle1MiB and dossier1..16/total120s bounds. Embedding the
retained sources increases size; a valid large Scent input may exceed a downstream
bound and is refused, never stripped. Outputs are exclusive, not durable filesystem
transactions. Trust explicitly selected commands; no sandbox or physical/olfactory
or independent adoption evidence is established. MPEG-V2010 subset only; no full
conformance, newer-edition, chemical equivalence or implicit actuator semantics.
