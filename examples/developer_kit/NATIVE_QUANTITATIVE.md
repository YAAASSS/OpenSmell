# Quantitative dossier -> native dry-load sketch -> installed Node

Experimental **software bench only**. Build the actual sketch with the pinned
headers as in NATIVE_BENCH.md first; do not flash or substitute a physical-device
command. The host mocks serial, input, PWM and time. Human electrical/olfactory
bench results remain NOT RUN. The following path joins the Core data, installed
Python preparer, portable dossier, installed Node consumer and actual native
firmware source. Python prepares; Node execution needs no Python runtime.

## Prepare, then move

From the extracted optional native kit, install the wheel and both local npm
packages using START_HERE.md. Select the supplied **synthetic** Core fixture,
representation index, profile and duration explicitly:

```sh
python prepare_native_quantitative.py --core data/core_perceptual_only.osmell --representation-index 0 --profile native/hardware/esp32/dry_load_quantitative_profile.json --duration 1 --output prepared-native
```

This only prepares first/second/third trials, all with the chosen duration.
It never compiles, launches or sends. The example profile explicitly maps flower
rating 0..10 to CH0 fraction: the fixture's 2.5 gives 0.25. Other retained
measurements/representations stay in the source; they are not extra commands.
The declared CH0 subset accepts 0.1..5 seconds. The actual native endpoint
advertises three channels, not a single-channel device. This policy is illustrative,
not calibrated actuator/flow/odor equivalence. A different source requires the
caller's own explicit compatible policy; no property/unit inference occurs.

Move or rename prepared-native to moved-native. The fixed dossier retains the
exact Core source, selected graph, CSV, profile and plans. Original fixture/profile
paths are no longer needed. Keep both installed npm packages reachable from the
Node project containing the example. Fresh output names are required for every run.

## Observe completion through the installed entry

Use the explicit absolute trusted native host path from native build/build.json:

```sh
node node_modules/@opensmell/graph-reader/experiment-cli.cjs moved-native --software-command-json '["/absolute/path/to/native-build/dry-load-host","--realtime","--simulate-enable"]' --expected-device-id opensmell-esp32-dry-load-001 --output new-completed.json
```

This is the installed opensmell-run-experiment-js CLI (the node/file form also
works on Windows). Windows uses dry-load-host.exe and JSON backslash escaping;
see WINDOWS_NATIVE.md for compilation. Expected states: completed/completed/completed.
The native-only simulate-enable flag supplies the fake low->high enable input;
it is not a hardware enable instruction.

## Explicit Stop, loss and refusal through the installed API

The included client uses the same installed Node loader/lifecycle APIs:

```sh
node try_native_experiment.cjs moved-native --native-host /absolute/path/to/native-build/dry-load-host --expected-device-id opensmell-esp32-dry-load-001 --action stop-second --output new-stopped.json
node try_native_experiment.cjs moved-native --native-host /absolute/path/to/native-build/dry-load-host --expected-device-id opensmell-esp32-dry-load-001 --action lose-second --output new-unknown.json
node try_native_experiment.cjs moved-native --native-host /absolute/path/to/native-build/dry-load-host --expected-device-id opensmell-esp32-dry-load-001 --action refuse-unarmed --output new-refused.json
```

| Explicit software action | Expected trial states | Exit |
| --- | --- | --- |
| complete | completed, completed, completed | 0 |
| stop-second | completed, stopped, not_attempted | 1 |
| lose-second | completed, unknown, not_attempted | 1 |
| refuse-unarmed | rejected, not_attempted, not_attempted | 1 |

Stop is requested after the second acceptance. If a deliberately very short trial
finishes first, its observed completed state is preserved and the tail still
cancels. Loss closes the software link after acceptance: it **does not** prove
Stop or de-energization. Refusal starts a separate unarmed mock host. No retry,
automatic reconnection, persistent exactly-once or sandbox guarantee. The caller
chooses a trusted executable; retained data never chooses one. Each run reloads
all plans, verifies the full dossier and checks every plan against live capabilities
before first render. Invalid late plans and output collision launch no endpoint.
Receipts retain exact input bytes and trial IDs; writes are best effort snapshots,
not a crash-safe database. Repeating with a new filename is an intentional new run.

## Reproduce the extracted software proof

From a source checkout with build dependencies, a pinned local ArduinoJson checkout
and an explicit C++17 compiler (no physical IO):

```sh
python -m tools.build_developer_kit --native-arduinojson /path/to/ArduinoJson --output new-native-kit.zip
python -m tools.verify_native_kit new-native-kit.zip --compiler /usr/bin/g++ --output new-native-proof
```

The existing Linux/Windows verifier compiles extracted sources, prepares with the
actually installed wheel, moves the dossier and removes the original input copies.
It invokes the installed Node CLI and included API client with no Python on PATH.
On Windows that PATH retains only the explicitly selected compiler runtime
directory, required for MinGW DLLs; an available python/python3/py there refuses
the proof. The guide already requires this native runtime directory at use.
It checks the table above, late live duration mismatch/no render, hash-consistent
stale plan/no child, collisions and supplied 0.1/5 second duration boundaries.
quantitative/pins.json records a **separate deterministic replay of the retained
first CH0 plan** on the same compiled source: fake PWM [64,0,0], completion then
[0,0,0]. These native-only !pins/!advance controls are not wire-protocol commands,
actuator measurements or telemetry in the Node receipts. native.json retains the
broader independent source/GPIO safety proof. Python build dependencies are inherited
in this verifier; it does not establish a new clean dependency closure, electrical
compatibility, odor reproduction or third-party adoption. Existing compiler-only,
PTY, firmware and other kit checks remain separate.
