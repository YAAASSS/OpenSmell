"""Install an extracted kit in a fresh environment outside the checkout and try it.

Python dependencies are inherited from the development environment. This verifies
local package installation, not a complete offline third-party wheelhouse.
"""
from __future__ import annotations

import argparse
import csv
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import venv
import zipfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument('--offline',action='store_true',help='Require bundled dependencies; clean venv and offline install')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="opensmell-extracted-kit-") as temporary:
        work = Path(temporary)
        kit = work / "kit"
        kit.mkdir()
        with zipfile.ZipFile(args.archive) as archive:
            names = archive.namelist()
            if len(set(names)) != len(names) or any(not (kit / name).resolve().is_relative_to(kit) for name in names):
                raise ValueError("Unsafe or duplicate archive paths")
            archive.extractall(kit)
        env = {k: v for k, v in os.environ.items() if k not in {"PYTHONPATH", "PYTHONHOME"}}
        environment = work / "venv"
        if not args.offline:
            venv.EnvBuilder(with_pip=True, system_site_packages=True).create(environment)
        python = environment / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        npm = shutil.which("npm")
        if not npm:
            raise RuntimeError("npm is required")

        def run(command, expected=0, environment=env):
            result = subprocess.run([str(x) for x in command], cwd=kit, env=environment,
                                    capture_output=True, text=True, timeout=120)
            if result.returncode != expected:
                raise RuntimeError(f"{command}\n{result.stdout}\n{result.stderr}")
            return result

        wheel, = (kit / "packages").glob("*.whl")
        packages = sorted((kit / "packages").glob("*.tgz"))
        if len(packages) != 2:
            raise ValueError("Both JavaScript packages are required")
        if args.offline:
            run([__import__('sys').executable, kit/'install_offline.py', '--venv', environment])
            run([__import__('sys').executable, kit/'install_offline.py', '--venv', environment], expected=1)
            if 'include-system-site-packages = false' not in (environment/'pyvenv.cfg').read_text().lower():
                raise ValueError('Offline environment permits inherited site packages')
            clean = json.loads(run([python, '-I', '-c', 'import sys,site,json,importlib.metadata as m; print(json.dumps({"isolated":sys.prefix!=sys.base_prefix,"user_site":site.ENABLE_USER_SITE,"jsonschema":m.distribution("jsonschema").locate_file("").as_posix()}))']).stdout)
            if not clean['isolated'] or clean['user_site'] or not Path(clean['jsonschema']).is_relative_to(environment):
                raise ValueError('Offline installation inherited external packages')
        else:
            run([python, "-m", "pip", "install", "--no-index", "--no-deps", "--ignore-installed", wheel])
        location = run([python, "-I", "-c", "import opensmell; print(opensmell.__file__)"]).stdout.strip()
        if not Path(location).is_relative_to(environment):
            raise ValueError("Python import did not resolve to the installed kit wheel")
        # Normal archive entry advertises the wheel-owned Python-only path.
        if not (kit/'QUANTITATIVE_STARTER.md').is_file() or 'init-quantitative-workspace' not in (kit/'START_HERE.md').read_text():
            raise ValueError('Kit must expose the quantitative workspace entry')
        if not (kit/'INSTALLED_KELLER_REFERENCE.md').is_file():
            raise ValueError('Kit must expose installed scientific reference preparation')
        wrong_workbook = work/'not-reference.xlsx'; wrong_workbook.write_bytes(b'not the pinned source')
        run([python,'-I','-m','opensmell','prepare-keller-reference',wrong_workbook,
             '--output-directory',work/'must-not-prepare'],expected=1)
        if (work/'must-not-prepare').exists():
            raise ValueError('Wrong reference source must refuse before output')
        quantitative = work/'quantitative-workspace'
        initialized = json.loads(run([python, '-I', '-m', 'opensmell', 'init-quantitative-workspace', quantitative]).stdout)
        if initialized['execution'] != 'not_attempted' or not (quantitative/'associations.csv').is_file():
            raise ValueError('Installed kit quantitative workspace must remain passive and complete')
        run([npm, "install", "--offline", "--ignore-scripts", "--no-save", "--no-audit", "--no-fund", "--package-lock=false", *packages])
        from .sensor_import_proof import verify as verify_sensor
        sensor_proof = verify_sensor(kit,python,work/"sensor-proof",run)
        # Actual normal archive entry: compile with installed Node, verify with Python.
        node_plan = work/'kit-node-plan.json'
        run(['node',kit/'node_modules/@opensmell/graph-reader/plan-cli.cjs',
            'data/core_perceptual_only.osmell','--representation-index','0',
            '--profile','data/core_perceptual_profile.json','--duration','5','--output',node_plan])
        capability_file = work/'kit-target.json'
        capability_file.write_text(json.dumps(json.loads((kit/'profiles/perceptual.json').read_bytes())['capabilities']))
        run([python,'-I','-m','opensmell','encode-frame',node_plan,'--capabilities',capability_file,
            '--output',work/'kit-node-frame.json'])
        # Exercise the documented passive perceptual entry using only included
        # payloads and installed packages, not checkout paths or an app importer.
        perceptual = kit / "selected-observation.osmell"
        run([python, "-I", "-m", "opensmell", "import-keller", "data/synthetic_keller.csv", "--row", "1",
             "--source", "data/synthetic_keller_source.json", "--output", perceptual])
        reading = json.loads(run(["node", "inspect.cjs", perceptual, "selected-transferred.osmell"]).stdout)
        if reading["status"] != "partial" or (kit / "selected-transferred.osmell").read_bytes() != perceptual.read_bytes():
            raise ValueError("Kit perceptual graph did not retain bytes through the limited JS reader")
        selected_graph = json.loads(perceptual.read_bytes())
        observation_id = selected_graph["org.opensmell.experimental.perceptual-csv-import"]["primary_resource_id"]
        perceptual_plan = json.loads(run([python, "-I", "-m", "opensmell", "plan", "selected-transferred.osmell",
                                         "--resource-id", observation_id, "--profile", "profiles/perceptual.json",
                                         "--duration", "5"]).stdout)
        if {c["channel"]: c["intensity"] for c in perceptual_plan["plan"]["commands"]} != {0: .26, 1: 0, 2: .89}:
            raise ValueError("Kit perceptual entry lost measured zero or used the wrong profile")
        # New normal entry: generate two distinct explicit plans from included
        # data, then run the installed CLI and copied SDK consumer outside checkout.
        prepared = kit / "prepared-experiment"
        designed = json.loads(run([python, "-I", "-m", "opensmell", "prepare-experiment", "data/trials.csv",
            "--graph", "data/multisource_diphenyl_ether.osmell", "--profile", "profiles/perceptual.json",
            "--output-directory", prepared]).stdout)
        if designed["execution"] != "not_attempted":
            raise ValueError("Kit preparation must remain passive")
        core_plan = work / "selected-core-plan.json"
        run([python, "-I", "-m", "opensmell", "plan-core", "data/core_semantic_only.osmell",
             "--representation-index", "0", "--profile", "profiles/semantic.json", "--duration", ".1", "--output", core_plan])
        sequence_plans = []
        for label, rid, duration in (
            ("semantic", "e6ad8ce3-dc6e-5d94-9287-57665d48fc0b", ".1"),
            ("perceptual", "219ef28c-9b58-52f2-93a7-0807f5897857", ".1"),
            ("semantic", "e6ad8ce3-dc6e-5d94-9287-57665d48fc0b", "5"),
        ):
            raw = run([python, "-I", "-m", "opensmell", "plan", "data/multisource_diphenyl_ether.osmell",
                       "--profile", f"profiles/{label}.json", "--resource-id", rid, "--duration", duration]).stdout
            path = work / f"sequence-plan-{len(sequence_plans)}.json"
            path.write_text(raw); sequence_plans.append(path)
        for command, identity in (
            ([str(python), "-I", "-u", str(kit / "software/python_device.py")], "opensmell-local-simulator-001"),
            (["node", str(kit / "software/device.cjs")], "opensmell-node-simulator-001"),
        ):
            core_receipt = json.loads(run([python, "-I", "-m", "opensmell", "run-sequence", core_plan,
                "--software-command-json", json.dumps(command), "--expected-device-id", identity,
                "--output", work / f"{identity}-core.json"]).stdout)
            if core_receipt["status"] != "completed":
                raise ValueError("Selected Core kit path must complete through normal software entry")
            prepared_receipt = json.loads(run([python, "-I", "-m", "opensmell", "run-sequence",
                *[prepared/r["plan_file"] for r in designed["trials"]], "--software-command-json", json.dumps(command),
                "--expected-device-id", identity, "--output", work / f"{identity}-designed.json"]).stdout)
            if prepared_receipt["status"] != "completed":
                raise ValueError("Prepared kit trial table must execute through normal software entry")
            receipt = json.loads(run([python, "-I", "-m", "opensmell", "run-sequence", *sequence_plans[:2],
                "--software-command-json", json.dumps(command), "--expected-device-id", identity,
                "--output", work / f"{identity}-sequence.json"]).stdout)
            if (receipt["status"] != "completed" or [s["state"] for s in receipt["sequence"]["steps"]] != ["completed"] * 2
                    or receipt["sequence"]["steps"][0]["plan"]["commands"] == receipt["sequence"]["steps"][1]["plan"]["commands"]):
                raise ValueError("Extracted kit must run distinct plans through the installed sequence CLI")
            stopped = json.loads(run([python, "-I", "stop_after_acceptance.py", sequence_plans[2], sequence_plans[1],
                "--software-command-json", json.dumps(command), "--expected-device-id", identity]).stdout)
            if [s["state"] for s in stopped["steps"]] != ["stopped", "not_attempted"]:
                raise ValueError("Extracted kit SDK Stop must leave later plans unattempted")
        from .comparison_workspace_proof import verify as verify_workspace
        verify_workspace(kit,python,work/'comparison-workspace',run)
        from .mixture_workspace_proof import verify as verify_mixture_workspace
        verify_mixture_workspace(kit, python, work/'mixture-workspace', run)
        from .scent_workspace_proof import verify as verify_scent_workspace
        scent_proof = verify_scent_workspace(kit,python,work/'scent-observation-workspace',run)
        from .scent_plan_kit_proof import verify as verify_scent_plan
        verify_scent_plan(kit,python,work/'scent-plan-proof',run)
        from .mpegv_kit_proof import verify as verify_mpegv
        verify_mpegv(kit, python, work/'mpegv-source', run)
        output = kit / "trial.json"
        result = run([python, "try_kit.py", "--report", output])
        report = json.loads(result.stdout)
        if output.read_text() != result.stdout or report["result"] != "passed" or len(report["records"]) != 2:
            raise ValueError("Trial did not retain both records and its full software observations")
        # The self-test's temporary graph files have gone away. Export using
        # only its embedded plan/source/profile snapshots and the included target.
        selected = kit / "selected-plan.json"
        selected.write_text(json.dumps(report["records"][0]["plan"]))
        framed = json.loads(run([python, "-I", "-m", "opensmell", "encode-frame", selected,
                                 "--capabilities", kit / "profiles/esp32-led-capabilities.json"]).stdout)
        if (framed["transport"] != "not_opened" or framed["acceptance"] != "not_observed"
                or json.loads(framed["frame"]["line"])["commands"] != report["records"][0]["plan"]["plan"]["commands"]):
            raise ValueError("Kit's embedded plan could not export an unchanged offline frame")
        # Caller graphs from both import routes use the same normal entry.
        categorical = work / "caller-categorical.osmell"
        categorical.write_text(json.dumps(report["records"][0]["plan"]["source"]["document"]))
        for label, graph_path, rid, profile_path in (
            ("semantic", categorical, report["records"][0]["plan"]["request"]["resource_id"], kit / "profiles/semantic.json"),
            ("perceptual", perceptual, observation_id, kit / "profiles/perceptual.json"),
        ):
            profile_value = json.loads(profile_path.read_bytes())
            if label == "semantic":
                profile_value["bindings"][0]["intensity"] = .4
            else:
                profile_value["bindings"][0]["channel"], profile_value["bindings"][2]["channel"] = 2, 0
            changed = work / (label + "-changed.json")
            changed.write_text(json.dumps(profile_value))
            invocation_graph = [python, "try_kit.py", "--graph", graph_path, "--resource-id", rid,
                                "--profile", changed, "--report", work / (label + "-graph.json")]
            passive_graph = json.loads(run(invocation_graph).stdout)
            expected = {0:.4} if label == "semantic" else {0:.89,1:0,2:.26}
            if ({c["channel"]:c["intensity"] for c in passive_graph["plan"]["plan"]["commands"]} != expected
                    or passive_graph["execution"] != "not_attempted"):
                raise ValueError("Caller graph/profile was not used passively")
            invocation_graph[-1] = work / (label + "-graph-simulated.json")
            observed = json.loads(run(invocation_graph + ["--simulate"]).stdout)
            if observed["result"] != "software_verified" or len(observed["software_observations"]) != 4:
                raise ValueError("Both graph origins must verify both installed clients/endpoints")
            retained_graph = invocation_graph[-1].read_bytes()
            run(invocation_graph + ["--simulate"], expected=2)
            if invocation_graph[-1].read_bytes() != retained_graph:
                raise ValueError("Graph report overwritten")
            invocation_graph[-1] = work / (label + "-graph-refused.json")
            bad_index = invocation_graph.index("--resource-id") + 1
            invocation_graph[bad_index] = "not-a-resource"
            refusal = json.loads(run(invocation_graph, expected=3).stdout)
            if refusal["execution"] != "not_attempted" or refusal["error"]["phase"] != "planning":
                raise ValueError("Missing graph selection must remain refused")
        before = output.read_bytes()
        run([python, "try_kit.py", "--report", output], expected=2)
        if output.read_bytes() != before:
            raise ValueError("Existing report was overwritten")
        # Caller-owned files live outside the immutable kit. Change both row
        # order and profile values so the fixed synthetic self-test cannot pass
        # accidentally in place of the custom workflow.
        caller_csv, caller_source, caller_profile = (work / name for name in
                                                    ("caller.csv", "source.json", "profile.json"))
        with (kit / "data/synthetic_odornet_batch.csv").open(newline="") as source_file:
            rows = list(csv.reader(source_file))
        rows.append(["CCO", *(["0"] * 12), "Caller test record with no positive bindings"])
        with caller_csv.open("w", newline="") as target:
            csv.writer(target).writerows(rows)
        source_metadata = json.loads((kit / "data/source.json").read_bytes())
        source_metadata.update(name="Caller synthetic trial", custom_note="Preserve this unknown declaration")
        caller_source.write_text(json.dumps(source_metadata))
        profile = json.loads((kit / "profiles/semantic.json").read_bytes())
        profile["bindings"][0]["intensity"] = 0.4
        profile["bindings"][1]["intensity"] = 0.8
        caller_profile.write_text(json.dumps(profile))
        invocation = [python, "try_kit.py", "--csv", caller_csv, "--source", caller_source,
                      "--profile", caller_profile, "--rows", "3", "1", "4", "2", "99"]
        passive = json.loads(run(invocation + ["--report", work / "passive.json"], expected=3).stdout)
        if passive["execution"] != "not_attempted" or passive["counts"] != {"planned": 2, "planning_rejected": 1, "import_rejected": 2}:
            raise ValueError("Caller passive outcomes were dropped or executed")
        if [x["row"] for x in passive["records"]] != [3, 1, 4, 2, 99]:
            raise ValueError("Caller-selected order was lost")
        if passive["batch"]["source"].get("custom_note") != source_metadata["custom_note"]:
            raise ValueError("Unknown source declaration was lost")
        for record, expected in zip(passive["records"][:2],
                                    ([{"channel": 1, "intensity": 0.8}], [{"channel": 0, "intensity": 0.4}])):
            if record["plan"]["plan"]["commands"] != expected or record.get("software_observations"):
                raise ValueError("Caller profile was ignored or passive mode observed software")
        simulated_path = work / "simulated.json"
        simulated = json.loads(run(invocation + ["--simulate", "--report", simulated_path], expected=3).stdout)
        if simulated["counts"] != {"software_verified": 2, "planning_rejected": 1, "import_rejected": 2}:
            raise ValueError("Caller software trial lost per-record refusals")
        for record in simulated["records"][:2]:
            observations = record["software_observations"]
            if len(observations) != 4 or record["execution"] != "software_observed":
                raise ValueError("Both installed clients/endpoints were not observed")
            for name, observation in observations.items():
                states = ([observation["results"][key]["state"] for key in ("completion", "stop", "disconnect")]
                          if name.startswith("python_client") else
                          [observation[key]["state"] for key in ("completed", "stopped", "unknown")])
                if states != ["completed", "stopped", "unknown"] or observation["physical_validation"] is not False:
                    raise ValueError("Invalid caller software observation")
        retained = simulated_path.read_bytes()
        run(invocation + ["--simulate", "--report", simulated_path], expected=2)
        if simulated_path.read_bytes() != retained:
            raise ValueError("Caller report was overwritten")
        # A source/profile with a positive minimum duration cannot run the 0.1s
        # demonstration; it must remain planned/refused without launching a client.
        profile["capabilities"]["min_duration"] = 1
        caller_profile.write_text(json.dumps(profile))
        preflight = json.loads(run(invocation + ["--simulate", "--report", work / "preflight.json"], expected=3).stdout)
        if preflight["execution"] != "not_attempted" or preflight["counts"].get("simulation_preflight_rejected") != 2:
            raise ValueError("Incompatible simulation duration was not refused before execution")
        if args.offline:
            dependency = next((kit/'wheelhouse').glob('*.whl'))
            original = dependency.read_bytes()
            dependency.write_bytes(original+b'altered')
            refused_environment = work/'must-not-exist'
            run([__import__('sys').executable, kit/'install_offline.py', '--venv', refused_environment], expected=1)
            if refused_environment.exists():
                raise ValueError('Altered dependency created an environment before refusal')
            dependency.write_bytes(original)
        # A damaged kit must fail at the manifest gate, before running any endpoint.
        source = kit / "data/synthetic_odornet_batch.csv"
        source.write_bytes(source.read_bytes() + b"\n")
        failure = run([python, "try_kit.py"], expected=1)
        if "Kit bytes differ from manifest" not in failure.stderr:
            raise ValueError("Changed data was not diagnosed at the manifest gate")
        print(json.dumps({"result": "passed", "consumer": "fresh extracted kit outside checkout",
                          "records": [x["row"] for x in report["records"]], "counts": report["batch"]["counts"],
                          "endpoints": ["python", "node"], "original_bytes_preserved": True,
                          "report_no_overwrite": True, "modified_data_refused": True,
                          "caller_cohort": "passive and explicit simulation; partial refusals retained",
                          "perceptual_entry": "installed CSV/JS/plan from included files; missing versus zero preserved",
                          "caller_graphs": "both origins, changed profiles, passive plans/refusals and explicit both-client/endpoints",
                          "sequence_entry": "two distinct plans completed and cooperative SDK Stop on both software references",
                          "independent_node_scent": scent_proof["independent_node_scent"], "analysis_only_recovery": scent_proof["analysis_only_recovery"], "offline_installation": args.offline, "sensor_import": sensor_proof, "physical_validation": False}))


if __name__ == "__main__":
    main()
