# Installed Node Scent starter (experimental)

Wholly authored XML and literal A/B/A policies, not empirical measurements or
odor reproduction. Initialization only copied files. Install both local Node
packages in your project; Node >=22 and npm are required, no Python or repository
checkout. From the project root (replace my-scent with this workspace path):

```sh
npx --no-install opensmell-prepare-scent-js my-scent --effect authored_a --effect authored_b --output-directory my-dossier
```

This second passive step imports explicit XML/declaration and prepares ordinary
prepared-experiment0.2 with three exact plans, retaining original source/CSV and
policy bytes. Fixed trial IDs a1,b,a2 bind policy-a,policy-b,policy-a; CH0 .25/.75/.25
at .1s in the unchanged fixture. No intensity, timing or device is inferred.
No process/transport is launched. The creation manifest is informational; edited
inputs are revalidated normally, not authenticated by copied template hashes.

Only when you explicitly want a software run, choose the supplied trusted program:

```sh
npx --no-install opensmell-run-experiment-js my-dossier --software-command-json '["node","my-scent/device.cjs"]' --expected-device-id opensmell-node-simulator-001 --output new-receipt.json
```

This endpoint is the existing independent software simulator, not hardware.
Review copied code before execution. Runtime command and identity come from your
invocation, never source metadata. The receipt is separate from original plans
and does not create an Observation or prove an odor. No automatic replay/resume.
On Windows use ordinary JSON quoting for your shell or call the bin files with
node and explicit absolute paths. Initialization/preparation work with graph-reader
alone; execution also needs @opensmell/lifecycle-client. No registry access is
needed when installing the supplied local packs with --offline --ignore-scripts.

For your own data, preserve provenance and explicitly choose effect IDs, exact
source fingerprint/URI, literal commands, capabilities, duration and trial resource
IDs. Changing XML/declaration/effect order invalidates old fingerprints; no policy
rebinding. Unsupported timing/DTD/namespace/selected extension and mismatches refuse
before dossier output. General tables/IDs use prepareScentExperiment from the
installed experiment API, not implicit policy selection by this bounded starter.

All original XML/declaration/policy/CSV inputs remain in the moved dossier;
keep this editable workspace to prepare a NEW dossier after deliberate edits.
Exclusive new directories with existing parents; collisions preserve prior files.
Late I/O can leave incomplete output. No cleanup, overwrite or retry. Inputs:
XML256KiB, declaration64KiB, each policy64KiB, CSV64KiB; existing imported graph,
profile/frame/trial/total-duration bounds apply. No external adoption or physical
validation is claimed. device.cjs is never read or run during preparation.
