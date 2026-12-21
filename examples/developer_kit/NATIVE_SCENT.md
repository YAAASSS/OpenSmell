# Explicit Scent comparison on the native software sketch (experimental)

This optional source-kit path connects an already imported Scent graph, explicit
raw A/B policies, installed Node preparation and the actual dry-load sketch
compiled for a host process. No ESP32 binary is run, no physical port or GPIO is
accessed. The host clock, enable input and PWM outputs are mocks. A completed
software execution is not electrical delivery or an odor measurement.

Install the local SDK packages as in START_HERE.md, then follow NATIVE_BENCH.md
to build the pinned native sources with native_bench.py. The optional native kit retains ArduinoJson
7.2.1 headers/license, sketch source and inventory; packing never compiles or
runs them. Then, from the extracted kit root:

```sh
node prepare_native_scent.cjs --graph data/authored-scent-dossier/source.osmell --policy-a native-scent-policy-a.json --policy-b native-scent-policy-b.json --output-directory scent-native
node node_modules/@opensmell/graph-reader/experiment-cli.cjs scent-native --software-command-json '["/absolute/path/to/dry-load-host","--realtime","--simulate-enable"]' --expected-device-id opensmell-esp32-dry-load-001 --output new-scent-native.json
```

Use the executable path recorded by native_bench.py. On Windows, use the .exe
path with JSON-escaped backslashes and keep its declared compiler runtime DLL
directory on PATH. The explicit host is trusted code selected by the caller,
never a filename read from retained source data. Python is used for compilation,
not required for the installed Node preparation/consumer.

The authored A/B/A fixture has IDs first,second,third, CH0=.25/.75/.25 and1s per
trial. This is a caller-designed sequence, not randomization or scientific
validation. Policies bind exact graph bytes and literal commands. No XML
intensity, chemistry or duration is inferred; no fingerprint is rebound. The
recipe requires an explicit dry-load identity, channels0..2 and duration0.1..5s
within supplied capabilities. The client separately validates all plans against
live *software* capabilities before its first render. Source/policy originals
remain in the movable ordinary0.2 dossier. All preflight precedes exclusive
creation; existing parent required, later I/O can leave incomplete output.

For explicit control cases, use the existing client recipe with a NEW output:

```sh
node try_native_experiment.cjs scent-native --native-host /absolute/path/to/dry-load-host --expected-device-id opensmell-esp32-dry-load-001 --action stop-second --output new-scent-stop.json
```

Actions complete,stop-second,lose-second,refuse-unarmed are software-only. The last
action omits fake enable; rejection halts the tail. Deliberate loss after second
acceptance is unknown, never reclassified as Stop or completion. No retry/resume.

The extracted native-kit gate executes these installed paths, deletes original
input paths and independently reloads the Node-prepared dossier with Python.
It retains separate application receipts and a separate deterministic replay of
the three exact plans through another native process. Replay expects mock PWM
CH0=64/191/64 and zero after each fake-clock deadline. This is not telemetry from
the receipt runs and not electrical/olfactory validation. A real ESP32/manual
bench still requires the separate BOARD_BUILD.md/DRY_LOAD.md human procedure.
