# ESP32 dry-load compilation record (experimental)

The optional source kit also includes the actual PlatformIO project configuration.
Use this separate entry to compile the proposed **classic ESP32 / esp32dev**
dry-load target and keep a manual-bench record without an OpenSmell checkout.
No firmware is uploaded or executed and no port is opened. Electrical and olfactory
results remain NOT RUN; compiled bytes are not proof that the proposed circuit works.

## Explicit build only

First provide a trusted, installed **PlatformIO Core 6.1.18** executable and its
normal ESP32 build dependencies. This path is distinct from the native offline
C++ bench: PlatformIO may obtain pinned platform/framework/library/toolchain
resources from its configured registries. It is not a new offline toolchain bundle.
Do not install anything or connect a board on behalf of this recipe.
The first automated target is Linux; Windows native simulation remains separately
verified as in WINDOWS_NATIVE.md, without a Windows ESP32 build claim here.

From the extracted optional kit root:

```sh
python board_bench.py --platformio /absolute/path/to/pio --output new-board-build
```

The script verifies the native source inventory before reserving a new output
and before invoking PlatformIO. It copies only platformio.ini, the actual sketch
and its lifecycle header into an isolated project, checks the explicit frontend
version, and invokes only `run --environment esp32-dry-load`. It never uses an
upload target, device address, serial client, endpoint or automatic retry.
The configuration pins espressif32 6.9.0, Arduino framework
3.20017.241212+sha.dcc1105b and ArduinoJson 7.2.1. Platform/toolchain details are
also in compile.log; this is not a promise of bit-reproducible machine code.

Expected new directory:

| File | Meaning |
| --- | --- |
| build.json | Target/board, frontend version, exact source/inventory hashes, compile command, artifact lengths and SHA256 |
| compile.log | Actual compiler/frontend output; inspect errors and dependency versions |
| artifacts/firmware.bin and firmware.elf | Built application bytes/debug ELF; no execution observed |
| artifacts/bootloader.bin and partitions.bin | Outputs from the same declared target build; no upload instructions implied |
| project/ | Exact selected source plus disposable PlatformIO build work |

A failed compile leaves status incomplete and a detail in build.json, with any
compiler log retained. Use a fresh directory after diagnosing it. Existing output
refuses without invoking the compiler or replacing a prior build. Inventory and
SHA256 establish local byte consistency, not authenticity or a locked snapshot.
Trust the kit, compiler and toolchain independently. The bundled native
ArduinoJson headers are for the native harness; PlatformIO resolves its own pinned
library from the project configuration.

## Use the record in a separately authorized manual bench

Keep build.json, compile.log and artifacts together. Retain the kit's manifest.json
and native/inventory.json too; they identify the declared source occurrence.
Use the firmware.bin SHA256 and target from build.json when filling the existing
native/hardware/esp32/DRY_LOAD_RESULTS.md operator record. That record must still
say NOT RUN until a human supplies board/component/instrument identities and
actual electrical observations. Follow native/hardware/esp32/DRY_LOAD.md for the
proposed BOM, wiring and manual procedure. This compilation entry does not arrange
or authorize flashing, wiring, energy application or an odor experiment.

Separately, NATIVE_QUANTITATIVE.md connects the same sketch source to explicit
CH0 quantitative plans through the installed Node consumer using fake IO. Its
receipts and separate deterministic mock PWM replay are not electrical results
for the binary compiled here.

## Reproduce the actual extracted compilation proof

With the declared frontend/toolchain already available, from a source checkout:

```sh
python -m tools.verify_board_kit new-native-kit.zip --platformio /absolute/path/to/pio --output new-board-proof
```

The existing Linux firmware CI exercises the extracted entry, paths with spaces,
real ESP32 compilation, exact source/binary hash checks, output collision and
changed configuration refusal. The ordinary three-target compilation and native
Linux/Windows proofs remain enabled. No separate automation, release or tag is
created. Keep only the four artifacts, build.json, compile.log and source/kit
manifests for handoff; intermediate project/.pio work can be large.
