# Runnable authored mixture workspace

The installed SDK supplies wholly authored component Core files, an illustrative
Observation graph and explicit choices. No external scientific data is relabeled
synthetic. There is no chemical identification, presentation, measurement,
recipe validation, odor prediction or physical device action.

## Installed wheel, without a checkout

```sh
opensmell init-mixture-workspace inputs
opensmell prepare-mixture-workspace inputs --output-directory prepared
opensmell inspect-mixture-association prepared/association.osmell
```

Initialization only copies packaged files, with no preparation or child launch.
Preparation uses the existing composition/association APIs, retaining every input
and choice in a new persistent directory. It does not launch Node, map, send,
acquire data or open a device. No Node/browser/scientific dependency is required.
Read the workspace's English README for inspection and exact component recovery.

`choices.json` explicitly selects the mixture UUID URN, Observation ID and two
ordered positive decimal-string relative mass parts (component-a then component-b).
Packaged values are `["1.00", "3"]`. These are symbolic component declarations,
not identified chemicals or normalized fractions. The original Observation's
stimulus/target/results remain unchanged; the extra edge is caller-declared.
The authored zero response stays an opaque example value, never a new rating.

Change the copied choices to `["2", "1"]`, or replace input data while retaining
its real provenance, then prepare into a DIFFERENT new directory:

```sh
opensmell prepare-mixture-workspace prepared --output-directory edited
```

Old prepared associations remain fixed. Creation hashes in workspace.json are
not current edit validation or signatures; preparation rechecks current inputs
and all choices with the normal APIs. Caller replacement sources are not labeled
synthetic by preparation. The original source documents remain authoritative.

## Same entry in the extracted kit

Install the included wheel as directed in START_HERE.md. From the extracted kit:

```sh
python try_kit.py --mixture --output-directory my-mixture
python try_kit.py --mixture --input-directory my-mixture --output-directory another-mixture
```

No checkout or original temporary fixture directory is required. Move the whole
workspace and reprepare from its retained copies, or recover the original graph,
mixture and component through the ordinary installed commands. The passive
preparation marker is workspace.json; execution remains not_attempted.

After locally installing the included Node reader package, explicitly choose
opaque transfer verification (Node22+):

```sh
python try_kit.py --mixture --input-directory my-mixture --output-directory checked-mixture --verify-node
```

This invokes the fixed installed reader only, not an endpoint or caller command.
Expected Node exit3/partial means unknown association semantics, not an error.
node-returned.osmell must equal association.osmell exactly and is revalidated by
Python. node-transfer.json records this separate software check; failure retains
its evidence beside the already prepared workspace. A successful transfer does
not prove an odor, mixture authenticity, physical compatibility or outside adoption.
No Node process runs without --verify-node. Mixing comparison, mapping or
--simulate options with --mixture refuses before preparation.

## Files and bounds

The five packaged inputs are README.md, component-a.osmell, component-b.osmell,
observations.osmell and choices.json. A prepared output retains the four data/
choice files, mixture.osmell, association.osmell and the guide plus workspace.json.
Only fixed input filenames are read; choices contain no path or executable.
This starter intentionally chooses two components; general composition supports
2..8 through [the original API/CLI](mixtures.md).

choices.json is strict version0.1 JSON ≤16KiB with exactly odor_id, observation_id,
parts and version. Component128KiB, graph2MiB, mixture1MiB and association8MiB
limits remain. Invalid parts/selection/source or late binding refuses before new
output creation. Directories/files/symlinks already at the output path refuse;
there is no overwrite/resume/automatic source rebinding. A later write failure
may leave incomplete output, not a durable transaction. Hashes are unauthenticated.
The existing [Draft RFC-0019 association](mixture-observations.md) stays experimental
and unregistered; no Core/registry/transport/firmware maturity changes.
