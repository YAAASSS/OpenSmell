# Authored mixture workspace (experimental)

The INITIAL packaged components, IDs, response value and target are wholly authored software
fixtures. They are not chemicals, observations of people, sensor samples, odor
ratings, an external dataset or a recipe approved for physical preparation.
Initialization only copies files; no import, device, Node or child process runs.
Replacement inputs keep their own provenance. Preparation makes no synthetic or
empirical claim about caller replacement data.

With the installed SDK active, from this directory:

```sh
opensmell prepare-mixture-workspace . --output-directory ../prepared
opensmell inspect-mixture ../prepared/mixture.osmell
opensmell inspect-mixture-association ../prepared/association.osmell
```

`choices.json` explicitly chooses a new mixture UUID URN, one existing Observation
ID and ordered positive decimal-string relative mass parts for component-a then
component-b. Both component identities are symbolic declarations, not chemical
identification. All original input bytes and choices are copied to the NEW output.
The original Observation stimulus/target/results remain unchanged; the separate
edge is caller-declared and proves no presentation or measurement of the mixture.

Edit `parts` from `["1.00", "3"]` to `["2", "1"]`, or edit component/Observation
source bytes, then prepare into a DIFFERENT new output directory. Old prepared
files remain fixed. A changed input is never silently rebound into an old result.
To prepare from a moved prepared workspace, use that directory as input; its
retained editable sources and choices are sufficient, without the original paths.
`workspace.json` fingerprints files at creation, not the current validity of edits.
Inspect the reserved association convention before interpreting its declared edge.

Recover originals after moving the prepared directory:

```sh
opensmell extract-association-source ../prepared/association.osmell --source graph --output recovered-observations.osmell
opensmell extract-association-source ../prepared/association.osmell --source mixture --output recovered-mixture.osmell
opensmell extract-mixture-component recovered-mixture.osmell --index 0 --output recovered-a.osmell
```

After locally installing the independent Node22+ reader package, optional opaque
exchange uses `opensmell-inspect-js ../prepared/association.osmell --copy returned.osmell`
(exit3 / partial expected: these resource semantics are intentionally unknown).
`opensmell inspect-mixture-association returned.osmell` revalidates the new convention.

This two-component starter is narrower than the general2..8 component SDK API.
Only relative mass parts are supported; no normalization, unit conversion,
descriptor averaging, chemical equivalence, actuator mapping or physical outcome.
Malformed parts, bad selection, duplicate IDs and stale associations refuse.
Outputs are exclusive. Later I/O failure may leave incomplete output, not a durable
transaction. Existing files are never overwritten. All APIs remain experimental;
Draft RFC-0019 and unknown scheme/resource maturity remain unchanged.
