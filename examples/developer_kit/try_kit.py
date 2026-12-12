"""Try the installed OpenSmell kit: declared synthetic CSV to software observations.

Run explicitly after installing the included wheel and local JavaScript package.
No repository/application imports, external dataset download or physical access.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check_manifest():
    manifest = json.loads((ROOT / "manifest.json").read_bytes())
    if manifest["format"] != "org.opensmell.experimental.developer-kit" or manifest["version"] != "0.1":
        raise ValueError("Unsupported kit manifest")
    for name, identity in manifest["files"].items():
        target = (ROOT / name).resolve()
        if not target.is_relative_to(ROOT) or target == ROOT:
            raise ValueError("Manifest path outside kit")
        data = target.read_bytes()
        if len(data) != identity["byte_length"] or digest(data) != identity["sha256"]:
            raise ValueError(f"Kit bytes differ from manifest: {name}")
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mixture", action="store_true", help="Prepare a persistent wholly authored mixture/Observation workspace")
    parser.add_argument("--input-directory", type=Path, help="Mixture only: edited or moved source workspace; otherwise use packaged authored inputs")
    parser.add_argument("--verify-node", action="store_true", help="Mixture only: explicitly verify fixed installed Node reader opaque transfer")
    parser.add_argument("--comparison", action="store_true", help="Prepare a persistent reference or explicitly selected caller comparison workspace")
    parser.add_argument("--output-directory", type=Path, help="New persistent comparison or mixture workspace; never overwrite or resume")
    parser.add_argument("--report", type=Path, help="Write full software observations to a new JSON file")
    parser.add_argument("--csv", type=Path, help="Caller CSV: comparison uses prepared quantitative512KiB; older mode OdorNet8MiB")
    parser.add_argument("--source", type=Path, help="Explicit source/license declaration JSON")
    parser.add_argument("--profile", type=Path, help="Explicit mapping profile JSON")
    parser.add_argument("--rows", type=int, nargs="+", help="1–1000 unique positive data-record indexes")
    parser.add_argument("--simulate", action="store_true", help="Explicitly try caller plans on fixed Python/Node software endpoints")
    parser.add_argument("--graph", type=Path, help="Caller Generic ResourceGraph; comparison2MiB, single-resource mode1MiB")
    parser.add_argument("--observation", nargs=3, action="append", metavar=("ID", "RESULT_INDEX", "ODOR_ID"),
                        help="Comparison only: two explicit Observation/result/caller odor selections from --graph")
    parser.add_argument("--csv-selection", nargs=3, action="append", metavar=("RECORD", "RESULT_INDEX", "ODOR_ID"),
                        help="Comparison only: two explicit prepared quantitative CSV record/result/odor selections")
    parser.add_argument("--resource-id", help="Explicit graph resource to map")
    parser.add_argument("--duration", type=float, help="Explicit comparison seconds; graph default5, graph simulation requires5")
    args = parser.parse_args()
    if args.mixture:
        if (not args.output_directory or args.comparison or args.simulate or any(x is not None for x in
                (args.report, args.csv, args.source, args.profile, args.rows, args.graph, args.observation,
                 args.csv_selection, args.resource_id, args.duration))):
            parser.error("--mixture requires --output-directory; mapping, simulation and comparison options are separate")
        manifest = check_manifest()
        from mixture_trial import execute
        return execute(args, ROOT, manifest)
    if args.input_directory is not None or args.verify_node:
        parser.error("--input-directory and --verify-node require --mixture")
    if args.comparison:
        if (not args.output_directory or args.duration is None or any(x is not None for x in
                (args.report,args.rows,args.resource_id))):
            parser.error("--comparison requires --output-directory and explicit --duration; --rows/report/resource-id modes are separate")
        if args.csv is not None or args.source is not None or args.csv_selection is not None:
            if (args.csv is None or args.source is None or args.profile is None
                    or args.csv_selection is None or len(args.csv_selection)!=2
                    or args.graph is not None or args.observation is not None):
                parser.error("CSV comparison requires --csv, --source, --profile and exactly two --csv-selection RECORD RESULT_INDEX ODOR_ID triples; graph choices are separate")
        elif any(x is not None for x in (args.graph,args.profile,args.observation)):
            if args.graph is None or args.profile is None or args.observation is None or len(args.observation)!=2:
                parser.error("Caller comparison requires --graph, --profile and exactly two --observation ID RESULT_INDEX ODOR_ID selections")
        if not math.isfinite(args.duration) or args.duration <= 0:
            parser.error("Comparison duration must be finite and positive")
        if args.output_directory.exists() or args.output_directory.is_symlink():
            parser.error("Comparison workspace exists; choose a NEW directory")
        manifest=check_manifest()
        from comparison_trial import execute
        return execute(args,ROOT,manifest)
    if args.csv_selection is not None:
        parser.error("--csv-selection requires --comparison")
    if args.observation is not None:
        parser.error("--observation requires --comparison")
    if args.output_directory is not None:
        parser.error("--output-directory requires --comparison or --mixture")
    if args.duration is None:args.duration=5
    if args.graph is not None or args.resource_id is not None:
        if not all((args.graph, args.resource_id, args.profile, args.report)) or any(x is not None for x in (args.csv, args.source, args.rows)):
            parser.error("Graph mode requires --graph, --resource-id, --profile, --report; CSV options are separate")
        if not math.isfinite(args.duration) or args.duration <= 0:
            parser.error("Graph duration must be finite and positive")
        manifest = check_manifest()
        from graph_trial import execute
        return execute(args, ROOT, manifest)
    custom = any(x is not None for x in (args.csv, args.source, args.profile, args.rows))
    if custom and not all(x is not None for x in (args.csv, args.source, args.profile, args.rows)):
        parser.error("--csv, --source, --profile and --rows are required together")
    if args.simulate and (not custom or not args.report):
        parser.error("--simulate requires caller inputs and a new --report path")
    if custom and (not 1 <= len(args.rows) <= 1000 or any(x < 1 for x in args.rows) or len(set(args.rows)) != len(args.rows)):
        parser.error("Select 1–1000 unique positive rows")
    if args.report and args.report.exists():
        parser.error("Report already exists; choose a new output path")
    manifest = check_manifest()
    if custom:
        from cohort_trial import execute
        return execute(args, ROOT, manifest)
    with tempfile.TemporaryDirectory(prefix="opensmell-kit-trial-") as temporary:
        work = Path(temporary)

        def run(arguments, expected=0):
            result = subprocess.run([str(x) for x in arguments], cwd=work,
                                    capture_output=True, text=True, timeout=30)
            if result.returncode != expected:
                raise RuntimeError(f"Exit {result.returncode} (expected {expected}): {arguments}\n"
                                   f"{result.stdout}\n{result.stderr}")
            return json.loads(result.stdout) if result.stdout.strip() else None

        def cli(*arguments, expected=0):
            return run([sys.executable, "-I", "-m", "opensmell", *arguments], expected)

        batch_path = work / "cohort.json"
        cli("import-odornet-batch", ROOT / "data/synthetic_odornet_batch.csv",
            "--rows", "1", "2", "3", "9", "--source", ROOT / "data/source.json",
            "--output", batch_path, expected=3)
        batch = json.loads(batch_path.read_bytes())
        if batch["counts"] != {"accepted": 2, "rejected": 2}:
            raise ValueError("Unexpected cohort outcomes")
        records = []
        profile = ROOT / "profiles/semantic.json"
        for row, commands in ((1, [{"channel": 0, "intensity": 0.25}]),
                              (3, [{"channel": 1, "intensity": 0.6}])):
            core, graph, transferred = (work / f"record-{row}{suffix}" for suffix in
                                        ("-core.osmell", "-graph.osmell", "-transfer.osmell"))
            cli("extract-csv-record", batch_path, "--row", row, "--output", core)
            cli("bridge-core", core, "--output", graph)
            resource = json.loads(graph.read_bytes())["org.opensmell.experimental.core-import"]["primary_resource_id"]
            inspection = run(["node", ROOT / "inspect.cjs", graph, transferred])
            if transferred.read_bytes() != graph.read_bytes():
                raise ValueError("JavaScript transfer changed graph bytes")
            validation = cli("validate", transferred, "--json")
            if validation["results"][0]["status"] != "valid":
                raise ValueError("Transferred graph failed installed Python validation")
            recovered = work / f"record-{row}-recovered.osmell"
            cli("extract-core", transferred, "--output", recovered)
            if recovered.read_bytes() != core.read_bytes():
                raise ValueError("Original Core source was not recovered intact")
            plan = cli("plan", transferred, "--profile", profile, "--resource-id", resource, "--duration", "5")
            if plan["execution"] != "not_attempted" or plan["plan"]["commands"] != commands:
                raise ValueError("Unexpected passive plan")
            observations = {}
            for endpoint, options in (("python", []), ("node", ["--node", ROOT / "software/device.cjs"])):
                report = run([sys.executable, "-I", "-m", "opensmell.experimental.lifecycle_demo",
                              "--graph", transferred, "--profile", profile, "--resource-id", resource, *options])
                if [report["results"][key]["state"] for key in ("completion", "stop", "disconnect")] != ["completed", "stopped", "unknown"]:
                    raise ValueError("Software lifecycle proof failed")
                if report["physical_validation"] is not False:
                    raise ValueError("Unexpected physical claim")
                observations[endpoint] = report
            plan_path = work / f"record-{row}-plan.json"
            plan_path.write_text(json.dumps(plan["plan"]))
            javascript_observations = {}
            for endpoint, command, identity in (
                ("node", ["node", str(ROOT / "software/device.cjs")], "opensmell-node-simulator-001"),
                ("python", [sys.executable, "-I", "-u", str(ROOT / "software/python_device.py")], "opensmell-local-simulator-001"),
            ):
                javascript_observations[endpoint] = run(["node", ROOT / "try_client.cjs", json.dumps(command), identity, plan_path])
            records.append({"javascript_client_observations": javascript_observations,"row": row, "core_sha256": digest(core.read_bytes()),
                            "graph_sha256": digest(graph.read_bytes()), "javascript": inspection,
                            "validation": validation, "plan": plan, "software_observations": observations})
        report = {"experimental": True, "physical_validation": False, "result": "passed",
                  "kit_source": manifest["source"], "manifest_sha256": digest((ROOT / "manifest.json").read_bytes()),
                  "runtime": {"python": sys.version, "node": subprocess.check_output(["node", "--version"], text=True).strip()},
                  "source_kind": "synthetic", "batch": batch, "records": records,
                  "limits": ["Repository-maintained software endpoints; no third-party adoption or physical output evidence.",
                             "Manifest hashes identify bytes, not source authenticity; synthetic labels are not measurements.",
                             "Local development kit, not a release or complete offline dependency distribution."]}
        encoded = json.dumps(report, indent=2) + "\n"
        if args.report:
            with args.report.open("x", encoding="utf-8") as output:
                output.write(encoded)
        print(encoded, end="")


if __name__ == "__main__":
    raise SystemExit(main())
