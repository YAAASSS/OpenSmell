# Explicit Scent application planning (experimental)

A passive installed bridge selects ONE retained untimed MPEG-V2010 Scent effect
and produces a self-contained offline plan using literal caller-owned commands.
It does not interpret source intensity/range as actuator fractions, infer duration,
resolve vocabulary/chemistry or create an odor Observation. No Core, registry,
wire protocol or RFC maturity changes. Supplied capabilities are configuration,
not observations of a connected device. The historical import limits still apply.

## Installed entry

With the checkout wheel installed, from the repository:

```sh
opensmell import-mpegv-scent examples/mpegv/authored.xml --source examples/mpegv/source.json --effect authored_a --effect authored_b --output source.osmell
opensmell prepare-scent-plan source.osmell --policy examples/mpegv/plan-policy.json --output prepared.json
opensmell inspect-scent-plan prepared.json > view.json
opensmell extract-scent-plan-source prepared.json --source graph --output recovered.osmell
opensmell extract-scent-plan-source prepared.json --source policy --output recovered-policy.json
python examples/mpegv/try_scent_plan.py prepared.json
```

The last command explicitly executes the exact revalidated plan in the installed
Python software simulator and polls for an actual correlated `completed` reply.
Preparation/inspection never opens a transport. The example permits at most1s.
Source `activate` must be true/1; inactive descriptions refuse, rather than being
silently dropped or turned into a Stop. No multi-effect sequence is inferred.

The policy0.1 format is `org.opensmell.experimental.scent-plan-policy` and requires
`source_sha256` of the complete retained graph, `effect_id`, exact `scent_uri`,
`value_policy:literal-commands-ignore-source-intensity`, duration in explicit
application seconds,1..16 literal channel/intensity commands and a DeviceProtocol0.1
capabilities response. Existing RenderingPlan/DeviceCapabilities checks apply:
finite positive duration, unique channels, finite0..1 intensities and capability
bounds. Missing/mismatched bindings refuse before output. To use another import,
explicitly review/update the source SHA and selected effect/URI; never silently
rebind an old policy. The example's URI, channel and .25 value are authored software
choices, not a scent-to-channel equivalence or calibration.

Python API: `prepare_scent_plan(source_bytes,policy_bytes)`,
`inspect_scent_plan(prepared_bytes)`, `extract_scent_plan_source(prepared_bytes,
'graph'|'policy')` in `opensmell.experimental.scent_plan`. The prepared artifact
retains both exact source graph and policy bytes (unknown fields included),
reconstructs the full reserved projection before inspect/extract, and exposes the
ordinary RenderingPlan dictionary. Recover XML through the existing importer
from the recovered graph. Move the artifact and delete original input copies:
recovery and revalidation remain self-contained. Hashes are not authentication.

## Independent installed Node consumer

Install the kit's locally packed `@opensmell/lifecycle-client` with
`npm install --offline --ignore-scripts --no-audit --no-fund packages/opensmell-lifecycle-client-0.1.0-experimental.0.tgz`. Export `view.json` with the installed inspection command
above; the Node example receives this explicit view, not an unvalidated source
projection. It does NOT revalidate the Python application policy. With the
installed SDK available to `python`, explicitly select its software endpoint:

```sh
node examples/mpegv/try_scent_plan.cjs view.json '["python","-I","-m","opensmell","simulate-device"]' opensmell-local-simulator-001
```

This executes a caller-supplied trusted command without a shell, not a sandbox.
The Node lifecycle client separately checks live software capabilities, consumes
one request ID and polls correlated replies. Completion is software observation,
not an electrical/olfactory result. The ordinary kit verifier checks actual wheel
and npm installation, moved recovery, identical Python/Node plans and completion,
stale input refusal and exclusive outputs. It does not claim independent adoption.

In the extracted kit use `data/authored-scent.xml`,
`data/authored-scent-source.json`, `data/scent-plan-policy.json`,
`try_scent_plan.py` and `try_scent_plan.cjs` in place of repository example paths.

Prepared artifact<=2MiB, source graph<=1MiB, policy<=64KiB. Unknown source/policy
content remains exact; interpretation is restricted to this application profile.
CLI exits0 success,1 invalid,2 I/O/collision. Output is exclusive; later I/O can
leave a partial file. No durable transaction, timeline, retries, physical command,
flashing, diffusion or odor measurement is provided. MPEG-V full conformance and
newer-edition compatibility remain unclaimed. See MPEGV_SCENT.md in the kit or
[mpegv-scent.md](mpegv-scent.md) for historical source-profile limits.
