# Start a Scent workspace from installed Node packages (experimental)

Install the local experimental @opensmell/graph-reader and
@opensmell/lifecycle-client packs in a Node >=22 project (the kit's normal offline
npm install command works). No registry release or external adoption is implied.
No Python, checkout fixtures, copied kit scripts or scientific package is needed.

```sh
npx --no-install opensmell-init-scent-js my-scent
npx --no-install opensmell-prepare-scent-js my-scent --effect authored_a --effect authored_b --output-directory my-dossier
npx --no-install opensmell-run-experiment-js my-dossier --software-command-json '["node","my-scent/device.cjs"]' --expected-device-id opensmell-node-simulator-001 --output new-receipt.json
```

These are three separate actions. Initialization only copies packaged authored
XML/declaration, CSV, A/B policies, README and the existing independent software
simulator. It never imports, plans or launches a process. Preparation reuses
importScentBytes and prepareScentExperiment, with explicit effect order and fixed
a1/b/a2 -> policy-a/policy-b/policy-a assignment. The normal consumer independently
revalidates the ordinary0.2 dossier before its separately requested software run.
Graph-reader alone suffices for initialization/preparation; execution needs the
lifecycle client too. npx --no-install uses installed bins; direct node invocation
of scent-workspace-cli.cjs / scent-prepare-cli.cjs is equivalent. Use appropriate
JSON quoting for your shell or absolute executable/program paths on Windows.

The fixture gives literal CH0=.25/.75/.25 at .1s, not normalized XML intensity,
randomization, empirical measurements or odor reproduction. Exact XML/declaration,
policy and CSV bytes remain retained in the movable dossier. The editable source
workspace can be removed after preparation; choose a trusted software endpoint
separately. Runtime commands never come from retained metadata. No automatic
replay/resume, hardware connection, flash or physical output. Review copied code
before choosing it as executable input. Sources/reports are not authenticated.

For edits, author explicit source fingerprints, exact effect/URI, trial resource
IDs, literal commands, capabilities and durations. Altering XML/declaration/effect
order invalidates old fingerprints; preparation refuses rather than rebinding.
General custom trial IDs/tables use the installed prepareScentExperiment API with
explicit per-trial raw policies. No dialect guessing or fallback selection.
Source intensity tokens are retained source intent, not mapped into commands.

CJS and ESM `@opensmell/graph-reader/scent-workspace` expose:

- initScentWorkspace(directory): synchronous creation report, no planning/run.
- prepareScentWorkspace(directory,effectIds,newDirectory): Promise of the ordinary
  dossier manifest, after full importer/compiler validation, no planning engine fork.

Fixed named inputs must be regular files; symlinks refuse. XML<=256KiB,
declaration/each policy/CSV<=64KiB. Existing graph/profile/frame/trial/total-duration
bounds still apply. New output directories with existing parents only; existing
paths refuse. Late IO can leave incomplete output; no automatic cleanup/retry.
workspace.json only fingerprints initial template copies; it is not trusted to
validate caller edits. device.cjs is never read/run by preparation. English
README stays with the editable source; no product interface/SDK internals in trials.

The installed kit gate creates this starter without Python on Node PATH, prepares,
removes original inputs, moves the dossier, and independently reloads it with
Python before existing complete/Stop/link-loss/collision/stale proofs. This closes
one first usable installed workspace, not a template/dialect catalogue.
