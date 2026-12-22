"""Installed command-line tools for OpenSmell files and explicit native software replay.

File/plan/frame-export commands are passive. The explicitly selected native replay
launches trusted software over process pipes, never a serial port or physical device.
The CLI's strict text boundary additionally rejects duplicate JSON members.
"""

from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

from ._json import decode_bytes as _decode
from . import __version__
from .exceptions import OpenSmellError
from .schemes import get_definition
from .validation import validate_document
from .experimental.annotation import register_annotation_resource_type
from .experimental.generic_graph import (
    GENERIC_RESOURCE_GRAPH_FORMAT,
    GenericResource,
    create_default_resource_type_registry,
    generic_graph_from_dict,
)
from .experimental.molecule import register_molecule_resource_type
from .experimental.reference_discovery import discover_graph_references
from .experimental.planning import plan_with_profile
from .experimental.rendering import RenderRequest


def _graph_registry():
    registry = create_default_resource_type_registry()
    register_molecule_resource_type(registry)
    register_annotation_resource_type(registry)
    return registry


def _core_summary(document: dict[str, Any]) -> dict[str, Any]:
    validate_document(document)
    odor = document["odor"]
    representations = []
    warnings = []
    for index, representation in enumerate(odor["representations"]):
        scheme = representation["scheme"]
        known = get_definition(scheme["id"], scheme["version"]) is not None
        representations.append({
            "type": representation["type"],
            "scheme": scheme,
            "scheme_validation": "validated" if known else "unknown",
            "provenance": representation.get("provenance"),
        })
        if not known:
            warnings.append({
                "code": "unknown_scheme",
                "path": f"$.odor.representations[{index}].scheme",
                "message": "Envelope accepted; scheme payload semantics are not validated.",
            })
    return {
        "format": "opensmell-core",
        "version": document["opensmell"],
        "odor_id": odor["id"],
        "metadata": odor.get("metadata"),
        "representations": representations,
        "warnings": warnings,
    }


def _graph_summary(document: dict[str, Any]) -> dict[str, Any]:
    registry = _graph_registry()
    graph = generic_graph_from_dict(document, registry=registry)
    references = discover_graph_references(graph)
    ids = graph.ids()
    unresolved = [
        {"source_id": ref.source_id, "target_id": ref.target_id}
        for ref in references if ref.target_id not in ids
    ]
    warnings = []
    resources = []
    for index, (resource, raw) in enumerate(zip(graph.resources, document["resources"])):
        unknown = isinstance(resource, GenericResource)
        resources.append({
            "id": resource.id,
            "type": raw["type"],
            "type_version": raw.get("type_version"),
            "type_validation": "unknown" if unknown else "validated",
            "provenance": raw.get("provenance"),
        })
        if unknown:
            warnings.append({
                "code": "unknown_resource_type",
                "path": f"$.resources[{index}]",
                "message": "Envelope accepted; resource semantics and references are not inspected.",
            })
    if unresolved:
        warnings.append({
            "code": "unresolved_references",
            "path": "$.resources",
            "message": "Some known structural references target resources outside this file; this is permitted.",
        })
    return {
        "format": document["format"],
        "version": document["version"],
        "experimental": True,
        "resource_count": len(resources),
        "resource_types": dict(sorted(Counter(r["type"] for r in resources).items())),
        "resources": resources,
        "known_reference_count": len(references),
        "unresolved_references": unresolved,
        "warnings": warnings,
    }


def inspect_bytes(raw: bytes) -> dict[str, Any]:
    """Validate one UTF-8 file and describe it without rewriting its bytes.

    Unknown contracts are permitted by the format and explicitly disclosed.
    Provenance is reported as supplied, not independently authenticated.
    """
    document = _decode(raw)
    if not isinstance(document, dict):
        raise ValueError("document root must be a JSON object")
    if "opensmell" in document and "format" in document:
        raise ValueError("ambiguous envelope: both 'opensmell' and 'format' are present")
    if "opensmell" in document:
        summary = _core_summary(document)
    elif document.get("format") == GENERIC_RESOURCE_GRAPH_FORMAT:
        summary = _graph_summary(document)
    else:
        raise ValueError("unsupported document format; expected Core 0.1 or generic ResourceGraph 0.1")
    return {"sha256": hashlib.sha256(raw).hexdigest(), "byte_count": len(raw), **summary}


def _reference_graph_command(args):
    from .experimental.reference_graph import export_reference_graph, MAX_BYTES
    try:
        if args.file == "-":
            raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        else:
            with Path(args.file).open("rb") as source:
                raw = source.read(MAX_BYTES + 1)
        result = export_reference_graph(raw, args.output_directory)
        print(json.dumps(result, allow_nan=False))
        return 0
    except OSError as error:
        print(json.dumps({"status":"error", "error":str(error)})); return 2
    except (OpenSmellError, ValueError, TypeError, KeyError, RecursionError, OverflowError) as error:
        print(json.dumps({"status":"invalid", "error":str(error)})); return 1


def _replay_frame_command(args):
    from .experimental.native_replay import replay_frame
    try:
        if args.file == "-":
            raw = sys.stdin.buffer.read(24 * 1048576 + 1)
        else:
            with Path(args.file).open("rb") as source:
                raw = source.read(24 * 1048576 + 1)
        # Reserve before any selected executable can launch. A crash leaves an
        # incomplete marker; an existing report cannot cause a duplicate replay.
        with Path(args.output).open("x", encoding="utf-8") as output:
            def save(report):
                output.seek(0); output.truncate()
                json.dump(report, output, ensure_ascii=True, allow_nan=False, indent=2)
                output.write("\n"); output.flush()
            save({"status": "incomplete", "acceptance": "not_established", "physical_validation": False})
            try:
                report = replay_frame(raw, args.native_host, on_progress=save)
            except Exception as error:
                save({"status": "invalid", "acceptance": "not_established", "error": str(error), "physical_validation": False})
                raise
            save(report)
        print(json.dumps(report, ensure_ascii=True, allow_nan=False))
        return 0 if report["status"] == "accepted" else 3 if report["status"] in {"rejected", "incompatible"} else 1
    except OSError as error:
        print(json.dumps({"status": "error", "error": str(error)}), file=sys.stderr)
        return 2
    except (OpenSmellError, ValueError, TypeError, KeyError, RecursionError, OverflowError) as error:
        print(json.dumps({"status": "invalid", "error": str(error)}), file=sys.stderr)
        return 1


def _lifecycle_trial_command(args):
    from .experimental.lifecycle_trial import lifecycle_trial, MAX_BYTES
    try:
        if args.file == "-":
            raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        else:
            with Path(args.file).open("rb") as source:
                raw = source.read(MAX_BYTES + 1)
        command = _decode(args.software_command_json.encode())
        with Path(args.output).open("x", encoding="utf-8") as output:
            def save(report):
                output.seek(0); output.truncate()
                json.dump(report, output, allow_nan=False, indent=2)
                output.write("\n"); output.flush()
            save({"status": "incomplete", "acceptance": "not_attempted", "physical_validation": False})
            report = lifecycle_trial(raw, command, expected_device_id=args.expected_device_id, on_progress=save)
            save(report)
        print(json.dumps(report, allow_nan=False))
        return 0 if report["status"] == "passed" else 3 if report["status"] in {"rejected", "incompatible"} else 1
    except OSError as error:
        print(json.dumps({"status": "error", "error": str(error)}), file=sys.stderr)
        return 2
    except (OpenSmellError, ValueError, TypeError, KeyError, RecursionError, OverflowError) as error:
        print(json.dumps({"status": "invalid", "error": str(error)}), file=sys.stderr)
        return 1


def _combine_core_command(args):
    from .experimental.core_planning import project_core_selections, MAX_CORE_BYTES
    try:
        selections = []
        total = 0
        for name, index in args.selection:
            with Path(name).open('rb') as source:
                raw = source.read(MAX_CORE_BYTES - total + 1)
            total += len(raw)
            if total > MAX_CORE_BYTES:
                raise ValueError('Combined exact Core sources exceed4MiB')
            selections.append((raw, int(index)))
        graph, _ = project_core_selections(selections)
        output = (json.dumps(graph, indent=2, allow_nan=False, ensure_ascii=True)+'\n').encode()
        if args.output:
            with Path(args.output).open('xb') as target: target.write(output)
        else:
            sys.stdout.buffer.write(output)
        return 0
    except OSError as error:
        print(json.dumps({'status':'error','error':str(error)}),file=sys.stderr); return 2
    except (OpenSmellError,ValueError,TypeError,KeyError,RecursionError,OverflowError) as error:
        print(json.dumps({'status':'invalid','error':str(error)}),file=sys.stderr); return 1


def _prepare_experiment_command(args):
    from .experimental.experiment import prepare_experiment, prepare_experiment_profiles
    import csv
    try:
        inputs = []
        for name, bound in ((args.table, 65536), (args.graph, 8*1048576), (args.trial_profiles or args.profile, 1048576)):
            with Path(name).open("rb") as source:
                inputs.append(source.read(bound+1))
        compiler = prepare_experiment_profiles if args.trial_profiles else prepare_experiment
        report = compiler(*inputs, args.output_directory)
        print(json.dumps(report, allow_nan=False)); return 0
    except OSError as error:
        print(json.dumps({"status":"error","error":str(error)})); return 2
    except (OpenSmellError, ValueError, TypeError, KeyError, RecursionError, OverflowError, csv.Error) as error:
        print(json.dumps({"status":"invalid","error":str(error)})); return 1


def _observation_core_command(args):
    from .experimental.observation_core import export_observation_core, extract_observation_source
    from .experimental.observation_core import MAX_GRAPH_BYTES, MAX_CORE_BYTES
    try:
        bound = MAX_GRAPH_BYTES if args.command == "export-observation-core" else MAX_CORE_BYTES
        if args.file == "-":
            raw = sys.stdin.buffer.read(bound+1)
        else:
            with Path(args.file).open("rb") as source:
                raw = source.read(bound+1)
        if args.command == "export-observation-core":
            output = export_observation_core(raw, observation_id=args.observation_id,
                       result_index=args.result_index, odor_id=args.odor_id)
        else:
            output = extract_observation_source(raw)
        if args.output:
            with Path(args.output).open("xb") as target: target.write(output)
        else:
            sys.stdout.buffer.write(output)
        return 0
    except OSError as error:
        print(json.dumps({"status":"error","error":str(error)}),file=sys.stderr); return 2
    except (OpenSmellError,ValueError,TypeError,KeyError,RecursionError,OverflowError) as error:
        print(json.dumps({"status":"invalid","error":str(error)}),file=sys.stderr); return 1


def _render_analysis_command(args):
    from .experimental.analysis_html import render_analysis_html, MAX_BYTES
    import csv
    try:
        with Path(args.file).open("rb") as source:raw=source.read(MAX_BYTES+1)
        output=render_analysis_html(raw)
        with Path(args.output).open("xb") as target:target.write(output)
        print(json.dumps({"status":"rendered","execution":"not_attempted","physical_validation":False,"byte_count":len(output)}));return 0
    except OSError as error:
        print(json.dumps({"status":"error","error":str(error)}),file=sys.stderr);return 2
    except (OpenSmellError,ValueError,TypeError,KeyError,RecursionError,OverflowError,csv.Error) as error:
        print(json.dumps({"status":"invalid","error":str(error)}),file=sys.stderr);return 1


def _restore_analysis_command(args):
    from .experimental.analysis_restore import restore_analysis, MAX_BYTES
    import csv
    try:
        with Path(args.file).open("rb") as source:
            raw=source.read(MAX_BYTES+1)
        print(json.dumps(restore_analysis(raw,args.output_directory),allow_nan=False)); return 0
    except OSError as error:
        print(json.dumps({"status":"error","error":str(error)}),file=sys.stderr); return 2
    except (OpenSmellError,ValueError,TypeError,KeyError,RecursionError,OverflowError,csv.Error) as error:
        print(json.dumps({"status":"invalid","error":str(error)}),file=sys.stderr); return 1


def _analyze_experiment_command(args):
    from .experimental.trial_analysis import analyze_experiment, write_analysis_directory
    from .experimental.trial_analysis import MAX_REPORT_BYTES, MAX_OBSERVATION_BYTES, MAX_BINDING_BYTES
    import csv
    try:
        raws = []
        for path, bound in ((args.report, MAX_REPORT_BYTES), (args.observations, MAX_OBSERVATION_BYTES), (args.bindings, MAX_BINDING_BYTES)):
            with Path(path).open("rb") as source:
                raws.append(source.read(bound+1))
        result = analyze_experiment(args.directory, *raws)
        write_analysis_directory(result, args.output_directory)
        print(json.dumps({"status":result["status"], "execution":"not_attempted", "physical_validation":False,
                          "trial_count":len(result["tables"]["trials"]), "measurement_count":len(result["tables"]["measurements"]),
                          "issue_count":len(result["coverage"]["issues"])}))
        return 3 if result["status"] == "partial" else 0
    except OSError as error:
        print(json.dumps({"status":"error", "error":str(error)}), file=sys.stderr); return 2
    except (OpenSmellError, ValueError, TypeError, KeyError, RecursionError, OverflowError, csv.Error) as error:
        print(json.dumps({"status":"invalid", "error":str(error)}), file=sys.stderr); return 1


def _run_experiment_command(args):
    from .experimental.experiment_run import run_prepared_experiment
    from .experimental.process_transport import ProcessTransport
    import csv
    try:
        command = _decode(args.software_command_json.encode())
        if (not isinstance(command, list) or not 1 <= len(command) <= 64
                or any(not isinstance(arg, str) or "\0" in arg for arg in command)
                or not command[0].strip() or sum(map(len, command)) > 16384):
            raise ValueError("Explicit executable/argument array required (max64 items/16KiB)")
        stop = [False]
        with Path(args.output).open("x", encoding="utf-8") as output:
            def save(report):
                output.seek(0); output.truncate()
                json.dump(report, output, allow_nan=False, indent=2)
                output.write("\n"); output.flush()
                if args.action == "stop-first" and report.get("sequence"):
                    if any(s["state"] == "accepted" for s in report["sequence"]["steps"]):
                        stop[0] = True
            report = run_prepared_experiment(args.directory,
                lambda: ProcessTransport(command, startup_timeout=5),
                expected_device_id=args.expected_device_id,
                transport_context={"command":command}, on_progress=save,
                stop_requested=lambda: stop[0])
        print(json.dumps(report, allow_nan=False))
        return (0 if report["status"] == "completed" or
                (args.action == "stop-first" and report["status"] == "stopped") else
                3 if report["status"] in {"invalid", "rejected", "incompatible"} else 1)
    except OSError as error:
        print(json.dumps({"status":"error","error":str(error)}), file=sys.stderr); return 2
    except (OpenSmellError, ValueError, TypeError, KeyError, RecursionError, OverflowError, csv.Error) as error:
        print(json.dumps({"status":"invalid","error":str(error)}), file=sys.stderr); return 1


def _sequence_command(args):
    from .experimental.software_sequence import run_software_sequence, MAX_BYTES
    try:
        if not 1 <= len(args.files) <= 16:
            raise ValueError("A sequence requires 1–16 explicit plan files")
        inputs = []
        for name in args.files:
            with Path(name).open("rb") as source:
                inputs.append(source.read(MAX_BYTES + 1))
            if sum(map(len, inputs)) > 16 * 1048576:
                raise ValueError("Combined inputs exceed 16 MiB")
        command = _decode(args.software_command_json.encode())
        with Path(args.output).open("x", encoding="utf-8") as output:
            def save(report):
                output.seek(0); output.truncate()
                json.dump(report, output, allow_nan=False, indent=2)
                output.write("\n"); output.flush()
            report = run_software_sequence(inputs, command, expected_device_id=args.expected_device_id, on_progress=save)
        print(json.dumps(report, allow_nan=False))
        return 0 if report["status"] == "completed" else 3 if report["status"] in {"rejected", "incompatible", "stopped", "cancelled"} else 1
    except OSError as error:
        print(json.dumps({"status": "error", "error": str(error)}), file=sys.stderr)
        return 2
    except (OpenSmellError, ValueError, TypeError, KeyError, RecursionError, OverflowError) as error:
        print(json.dumps({"status": "invalid", "error": str(error)}), file=sys.stderr)
        return 1


def _encode_frame_command(args):
    from .experimental.frame_export import encode_plan_frame
    try:
        if args.file == "-":
            raw = sys.stdin.buffer.read(8 * 1048576 + 1)
        else:
            with Path(args.file).open("rb") as source:
                raw = source.read(8 * 1048576 + 1)
        with Path(args.capabilities).open("rb") as source:
            capabilities = source.read(1048576 + 1)
        report = encode_plan_frame(raw, capabilities, max_message_bytes=args.max_message_bytes)
        output = (json.dumps(report, ensure_ascii=True, allow_nan=False, indent=2) + "\n").encode()
        if args.output:
            with Path(args.output).open("xb") as target:
                target.write(output)
        else:
            sys.stdout.buffer.write(output)
    except OSError as error:
        print(json.dumps({"status": "error", "error": str(error)}), file=sys.stderr)
        return 2
    except (OpenSmellError, ValueError, TypeError, KeyError, RecursionError, OverflowError) as error:
        print(json.dumps({"status": "invalid", "error": str(error)}), file=sys.stderr)
        return 1
    return 0


def _init_workspace_command(args):
    from .experimental.starter import init_workspace, init_quantitative_workspace
    try:
        initialize = init_quantitative_workspace if args.command == "init-quantitative-workspace" else init_workspace
        print(json.dumps(initialize(args.directory),allow_nan=False)); return 0
    except OSError as error:
        print(json.dumps({"status":"error","error":str(error)}),file=sys.stderr); return 2


def _mixture_workspace_command(args):
    from .experimental.starter import init_mixture_workspace, prepare_mixture_workspace
    try:
        result = (init_mixture_workspace(args.directory) if args.command == "init-mixture-workspace"
                  else prepare_mixture_workspace(args.directory, args.output_directory))
        print(json.dumps(result, allow_nan=False))
        return 0
    except OSError as error:
        print(json.dumps({"status": "error", "error": str(error)}), file=sys.stderr)
        return 2
    except (OpenSmellError, ValueError, TypeError, KeyError, RecursionError, OverflowError) as error:
        print(json.dumps({"status": "invalid", "error": str(error)}), file=sys.stderr)
        return 1


def _plan_core_command(args):
    from .experimental.core_planning import plan_core_bytes, MAX_CORE_BYTES
    try:
        if args.file == "-":
            raw = sys.stdin.buffer.read(MAX_CORE_BYTES+1)
        else:
            with Path(args.file).open("rb") as source:
                raw = source.read(MAX_CORE_BYTES+1)
        with Path(args.profile).open("rb") as source:
            profile = source.read(1048576+1)
        artifact = plan_core_bytes(raw, profile, representation_index=args.representation_index, duration=args.duration)
        encoded = (json.dumps(artifact,indent=2,allow_nan=False,ensure_ascii=True)+"\n").encode()
        if len(encoded) > 8*1048576:
            raise ValueError("Serialized offline plan exceeds8MiB")
        if args.output:
            with Path(args.output).open("xb") as target: target.write(encoded)
        else:
            sys.stdout.buffer.write(encoded)
        return 0
    except OSError as error:
        print(json.dumps({"status":"error","error":str(error)}),file=sys.stderr); return 2
    except (OpenSmellError,ValueError,TypeError,KeyError,RecursionError,OverflowError) as error:
        print(json.dumps({"status":"invalid","error":str(error)}),file=sys.stderr); return 1


def _plan_command(args: argparse.Namespace) -> int:
    """Produce a passive planning artifact, not an executable wire request."""
    try:
        raw = sys.stdin.buffer.read() if args.file == "-" else Path(args.file).read_bytes()
        profile_raw = Path(args.profile).read_bytes()
    except OSError as error:
        print(json.dumps({"status": "error", "error": str(error)}, ensure_ascii=True))
        return 2
    try:
        source = inspect_bytes(raw)
        if source["format"] != GENERIC_RESOURCE_GRAPH_FORMAT:
            raise ValueError("plan currently requires a generic ResourceGraph; Core bridging is not automatic")
        document = _decode(raw)
        profile = _decode(profile_raw)
        # Check finite numbers in every extension before emitting strict JSON.
        json.dumps(profile, allow_nan=False)
        graph = generic_graph_from_dict(document, registry=_graph_registry())
        request = RenderRequest(resource_id=args.resource_id, duration=args.duration)
        plan = plan_with_profile(graph, request, profile)
    except (OpenSmellError, ValueError, TypeError, RecursionError, OverflowError) as error:
        print(json.dumps({"status": "invalid", "error": str(error)}, ensure_ascii=True))
        return 1
    print(json.dumps({
        "format": "org.opensmell.experimental.offline-plan",
        "version": "0.1",
        "status": "planned",
        "execution": "not_attempted",
        "capability_basis": "supplied_profile_not_live_device",
        "source": {"input": args.file, **source, "document": document},
        "profile": {"input": args.profile, "sha256": hashlib.sha256(profile_raw).hexdigest(),
                    "document": profile},
        "request": {"resource_id": request.resource_id, "duration": request.duration},
        "plan": {"duration": plan.duration, "commands": [
            {"channel": command.channel, "intensity": command.intensity} for command in plan.commands
        ], "extra": plan.extra},
        "limitations": ["Application-defined channel mapping; no universal odor primaries.",
                        "No hardware access, device acceptance, execution or odor reproduction is established."],
    }, ensure_ascii=True, allow_nan=False, indent=2))
    return 0


def _observation_table_command(args):
    from .experimental.observation_table import observation_table, MAX_BYTES
    try:
        if args.file == "-":
            raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        else:
            with Path(args.file).open("rb") as source:
                raw = source.read(MAX_BYTES + 1)
        report = observation_table(raw)
        encoded = (json.dumps(report, ensure_ascii=True, allow_nan=False, indent=2) + "\n").encode()
        if args.output:
            with Path(args.output).open("xb") as output:
                output.write(encoded)
        else:
            sys.stdout.buffer.write(encoded)
        return 3 if report["status"] == "partial" else 0
    except OSError as error:
        print(json.dumps({"status":"error", "error":str(error)}), file=sys.stderr)
        return 2
    except (OpenSmellError, ValueError, TypeError, RecursionError, OverflowError) as error:
        print(json.dumps({"status":"invalid", "error":str(error)}), file=sys.stderr)
        return 1


def _gas_sensor_command(args):
    from .experimental.gas_sensor import import_gas_sensor_batch, extract_gas_sensor_record, gas_sensor_feature_csv, MAX_INPUT_BYTES, MAX_GRAPH_BYTES, MAX_SOURCE_BYTES
    try:
        bound = MAX_INPUT_BYTES if args.command == "import-gas-sensor" else MAX_GRAPH_BYTES
        if args.file == "-":raw = sys.stdin.buffer.read(bound+1)
        else:
            with Path(args.file).open("rb") as stream:raw = stream.read(bound+1)
        if args.command == "import-gas-sensor":
            with Path(args.source).open("rb") as stream:source = stream.read(MAX_SOURCE_BYTES+1)
            output = import_gas_sensor_batch(raw,rows=args.rows,batch=args.batch,source_raw=source)
        elif args.command == "sensor-feature-table":output = gas_sensor_feature_csv(raw)
        else:output = extract_gas_sensor_record(raw,row=args.row)
        if args.output:
            with Path(args.output).open("xb") as stream:stream.write(output)
        else:sys.stdout.buffer.write(output)
        return 0
    except OSError as error:
        print(json.dumps({"status":"error","error":str(error)}),file=sys.stderr);return 2
    except (OpenSmellError,ValueError,TypeError,KeyError,RecursionError,OverflowError) as error:
        print(json.dumps({"status":"invalid","error":str(error)}),file=sys.stderr);return 1


def _select_keller_command(args):
    import csv
    from .experimental.csv_selection import select_keller_csv
    from .experimental.perceptual_import import MAX_SOURCE_BYTES
    try:
        with Path(args.source).open('rb') as stream:
            source = stream.read(MAX_SOURCE_BYTES + 1)
        report = select_keller_csv(args.file, rows=args.rows, source_raw=source, directory=args.output_directory)
        print(json.dumps(report, allow_nan=False)); return 0
    except OSError as error:
        print(json.dumps({'status':'error','error':str(error)}), file=sys.stderr); return 2
    except (OpenSmellError, ValueError, TypeError, csv.Error, RecursionError, OverflowError) as error:
        print(json.dumps({'status':'invalid','error':str(error)}), file=sys.stderr); return 1


def _prepare_keller_reference_command(args):
    from .experimental.keller_reference import write_keller_reference, MAX_XLSX_BYTES
    try:
        with Path(args.file).open('rb') as source:
            raw = source.read(MAX_XLSX_BYTES+1)
        report = write_keller_reference(raw, args.output_directory, observations=args.observations)
        print(json.dumps(report, allow_nan=False))
        return 0
    except OSError as error:
        print(json.dumps({'status':'error','error':str(error)}),file=sys.stderr)
        return 2
    except (ValueError, TypeError) as error:
        print(json.dumps({'status':'invalid','error':str(error)}),file=sys.stderr)
        return 1


def _perceptual_cohort_command(args):
    import csv
    from .experimental.perceptual_cohort import import_keller_cohort, extract_keller_source, MAX_CSV_BYTES, MAX_GRAPH_BYTES
    from .experimental.perceptual_import import MAX_SOURCE_BYTES
    try:
        limit = MAX_CSV_BYTES if args.command == "import-keller-cohort" else MAX_GRAPH_BYTES
        if args.file == "-":
            raw = sys.stdin.buffer.read(limit + 1)
        else:
            with Path(args.file).open("rb") as stream:
                raw = stream.read(limit + 1)
        if args.command == "import-keller-cohort":
            with Path(args.source).open("rb") as stream:
                source = stream.read(MAX_SOURCE_BYTES + 1)
            if len(source) > MAX_SOURCE_BYTES:
                raise ValueError("Source declaration exceeds 1 MiB")
            output = import_keller_cohort(raw, rows=args.rows, source=_decode(source))
        else:
            output = extract_keller_source(raw)
        if args.output:
            with Path(args.output).open("xb") as stream:
                stream.write(output)
        else:
            sys.stdout.buffer.write(output)
    except OSError as error:
        print(json.dumps({"status": "error", "error": str(error)}), file=sys.stderr)
        return 2
    except (OpenSmellError, ValueError, TypeError, csv.Error, RecursionError, OverflowError) as error:
        print(json.dumps({"status": "invalid", "error": str(error)}), file=sys.stderr)
        return 1
    return 0


def _import_perceptual_command(args):
    import csv
    from .experimental.perceptual_import import import_keller_csv, MAX_CSV_BYTES, MAX_SOURCE_BYTES
    from .experimental.generic_graph import generic_graph_to_dict
    from .experimental.core_interchange import interchange_registry
    try:
        if args.file == "-":
            raw = sys.stdin.buffer.read(MAX_CSV_BYTES + 1)
        else:
            with Path(args.file).open("rb") as input_file:
                raw = input_file.read(MAX_CSV_BYTES + 1)
        with Path(args.source).open("rb") as declaration:
            source_raw = declaration.read(MAX_SOURCE_BYTES + 1)
        if len(source_raw) > MAX_SOURCE_BYTES:
            raise ValueError("Source declaration exceeds 1 MiB")
        graph = import_keller_csv(raw, row=args.row, source=_decode(source_raw))
        output = (json.dumps(generic_graph_to_dict(graph, registry=interchange_registry()),
                             ensure_ascii=True, allow_nan=False, indent=2) + "\n").encode()
        if args.output:
            with Path(args.output).open("xb") as target:
                target.write(output)
        else:
            sys.stdout.buffer.write(output)
    except OSError as error:
        print(json.dumps({"status": "error", "error": str(error)}), file=sys.stderr)
        return 2
    except (OpenSmellError, ValueError, TypeError, csv.Error, RecursionError, OverflowError) as error:
        print(json.dumps({"status": "invalid", "error": str(error)}), file=sys.stderr)
        return 1
    return 0


def _import_csv_command(args):
    import csv
    from .experimental.csv_import import import_odornet_csv
    from .serializer import _serialize_document
    try:
        raw = sys.stdin.buffer.read() if args.file == "-" else Path(args.file).read_bytes()
        source = _decode(Path(args.source).read_bytes())
        document = import_odornet_csv(raw, row=args.row, source=source)
        output = (_serialize_document(document) + "\n").encode("utf-8")
        if args.output:
            with Path(args.output).open("xb") as target:
                target.write(output)
        else:
            sys.stdout.buffer.write(output)
    except OSError as error:
        print(json.dumps({"status": "error", "error": str(error)}), file=sys.stderr)
        return 2
    except (OpenSmellError, ValueError, TypeError, csv.Error, RecursionError, OverflowError) as error:
        print(json.dumps({"status": "invalid", "error": str(error)}), file=sys.stderr)
        return 1
    return 0


def _batch_csv_command(args):
    import csv
    from .experimental.csv_import import import_odornet_csv_batch, extract_batch_record
    code = 0
    try:
        raw = sys.stdin.buffer.read() if args.file == "-" else Path(args.file).read_bytes()
        if args.command == "import-odornet-batch":
            result = import_odornet_csv_batch(raw, rows=args.rows, source=_decode(Path(args.source).read_bytes()))
            output = (json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2) + "\n").encode()
            code = 3 if result["counts"]["rejected"] else 0
        else:
            output = extract_batch_record(raw, row=args.row)
        if args.output:
            with Path(args.output).open("xb") as target:
                target.write(output)
        else:
            sys.stdout.buffer.write(output)
    except OSError as error:
        print(json.dumps({"status": "error", "error": str(error)}), file=sys.stderr)
        return 2
    except (OpenSmellError, ValueError, TypeError, KeyError, csv.Error, RecursionError, OverflowError) as error:
        print(json.dumps({"status": "invalid", "error": str(error)}), file=sys.stderr)
        return 1
    return code


def _bridge_command(args):
    from .experimental.core_interchange import (
        bridge_core_bytes, extract_core_bytes, interchange_registry,
    )
    from .experimental.generic_graph import generic_graph_to_dict
    try:
        raw = sys.stdin.buffer.read() if args.file == "-" else Path(args.file).read_bytes()
        if args.command == "bridge-core":
            result = bridge_core_bytes(raw)
            output = (json.dumps(generic_graph_to_dict(result.graph, registry=interchange_registry()),
                                 ensure_ascii=True, allow_nan=False, indent=2) + "\n").encode("utf-8")
        else:
            output = extract_core_bytes(raw)
        if args.output:
            # Exclusive create prevents overwriting source or another deliverable.
            with Path(args.output).open("xb") as target:
                target.write(output)
        else:
            sys.stdout.buffer.write(output)
    except OSError as error:
        print(json.dumps({"status": "error", "error": str(error)}), file=sys.stderr)
        return 2
    except (OpenSmellError, ValueError, TypeError, RecursionError, OverflowError) as error:
        print(json.dumps({"status": "invalid", "error": str(error)}), file=sys.stderr)
        return 1
    return 0


def _text_result(result: dict[str, Any], *, detailed: bool) -> str:
    # Escape file-controlled text so terminal control characters are not emitted.
    def quoted(value: Any) -> str:
        return json.dumps(value, ensure_ascii=True)

    prefix = f"{quoted(result['input'])}: {result['status'].upper()}"
    if result["status"] != "valid":
        return f"{prefix} - {quoted(result['error']['message'])}"
    lines = [f"{prefix} ({result['format']} {result['version']})"]
    if detailed:
        lines.append(f"  SHA-256: {result['sha256']}")
        if "odor_id" in result:
            lines.append(f"  Odor: {quoted(result['odor_id'])}")
            lines.append(f"  Metadata: {quoted(result['metadata'])}")
            for rep in result["representations"]:
                lines.append(f"  Representation: {quoted(rep)}")
        else:
            lines.append(f"  Resources: {result['resource_count']}; known references: {result['known_reference_count']}")
            for resource in result["resources"]:
                lines.append(f"  Resource: {quoted(resource)}")
            for ref in result["unresolved_references"]:
                lines.append(f"  Unresolved reference: {quoted(ref)}")
    for warning in result["warnings"]:
        lines.append(f"  Warning {warning['code']}: {warning['path']} - {warning['message']}")
    return "\n".join(lines)


def _mixture_command(args):
    from .experimental.mixture import (compose_mass_parts, inspect_mass_parts,
                                       extract_component, LIMIT, COMPONENT_LIMIT)
    def read(path, limit):
        with Path(path).open("rb") as source:
            return source.read(limit + 1)
    try:
        if args.command == "compose-mixture":
            result = compose_mass_parts([(read(path, COMPONENT_LIMIT), parts)
                                         for path, parts in args.component], odor_id=args.odor_id)
        elif args.command == "inspect-mixture":
            print(json.dumps(inspect_mass_parts(read(args.file, LIMIT)), indent=2))
            return 0
        else:
            result = extract_component(read(args.file, LIMIT), args.index)
        with Path(args.output).open("xb") as target:
            target.write(result)
    except OSError as error:
        print(json.dumps({"status": "error", "error": str(error)}), file=sys.stderr)
        return 2
    except (OpenSmellError, ValueError, TypeError, KeyError, RecursionError, OverflowError) as error:
        print(json.dumps({"status": "invalid", "error": str(error)}), file=sys.stderr)
        return 1
    return 0


def _mixture_observation_command(args):
    from .experimental.mixture_observation import (
        associate_mixture, inspect_mixture_association, extract_association_source,
        GRAPH_LIMIT, MIXTURE_LIMIT, LIMIT,
    )
    def read(path, limit):
        with Path(path).open("rb") as source:
            return source.read(limit + 1)
    try:
        if args.command == "associate-mixture":
            result = associate_mixture(read(args.mixture, MIXTURE_LIMIT), read(args.graph, GRAPH_LIMIT),
                                       observation_id=args.observation_id)
        elif args.command == "inspect-mixture-association":
            print(json.dumps(inspect_mixture_association(read(args.file, LIMIT)), indent=2))
            return 0
        else:
            result = extract_association_source(read(args.file, LIMIT), args.source)
        with Path(args.output).open("xb") as target:
            target.write(result)
    except OSError as error:
        print(json.dumps({"status": "error", "error": str(error)}), file=sys.stderr)
        return 2
    except (OpenSmellError, ValueError, TypeError, KeyError, RecursionError, OverflowError) as error:
        print(json.dumps({"status": "invalid", "error": str(error)}), file=sys.stderr)
        return 1
    return 0


def _mpegv_command(args):
    from .experimental.mpegv import import_mpegv_scent, inspect_mpegv_scent, extract_mpegv_source, XML_LIMIT, SOURCE_LIMIT, LIMIT
    def read(path, limit):
        with Path(path).open("rb") as source:
            return source.read(limit+1)
    try:
        if args.command == "import-mpegv-scent":
            result = import_mpegv_scent(read(args.file, XML_LIMIT), read(args.source, SOURCE_LIMIT), effect_ids=args.effect)
        elif args.command == "inspect-mpegv-scent":
            print(json.dumps(inspect_mpegv_scent(read(args.file, LIMIT)), indent=2))
            return 0
        else:
            result = extract_mpegv_source(read(args.file, LIMIT), args.source)
        with Path(args.output).open("xb") as target:
            target.write(result)
    except OSError as error:
        print(json.dumps({"status":"error", "error":str(error)}), file=sys.stderr)
        return 2
    except (OpenSmellError, ValueError, TypeError, KeyError, RecursionError, OverflowError) as error:
        print(json.dumps({"status":"invalid", "error":str(error)}), file=sys.stderr)
        return 1
    return 0


def _scent_plan_command(args):
    from .experimental.scent_plan import prepare_scent_plan, inspect_scent_plan, extract_scent_plan_source, export_scent_plan, LIMIT, POLICY_LIMIT
    def read(path, limit):
        with Path(path).open("rb") as f: return f.read(limit+1)
    try:
        raw=read(args.file,LIMIT)
        if args.command == "prepare-scent-plan":
            result=prepare_scent_plan(raw,read(args.policy,POLICY_LIMIT))
        elif args.command == "export-scent-plan":
            result=export_scent_plan(raw)
        elif args.command == "inspect-scent-plan":
            print(json.dumps(inspect_scent_plan(raw),indent=2)); return 0
        else: result=extract_scent_plan_source(raw,args.source)
        with Path(args.output).open("xb") as f: f.write(result)
    except OSError as error:
        print(json.dumps({"status":"error","error":str(error)}),file=sys.stderr); return 2
    except (OpenSmellError,ValueError,TypeError,KeyError,RecursionError,OverflowError) as error:
        print(json.dumps({"status":"invalid","error":str(error)}),file=sys.stderr); return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="opensmell",
        description="Inspect, import and plan offline; explicitly selected software trials are opt-in.",
    )
    parser.add_argument("--version", action="version", version=f"OpenSmell {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("validate", "inspect"):
        subparser = commands.add_parser(command, help=f"{command.capitalize()} Core or experimental graph files")
        subparser.add_argument("files", nargs="+", help="UTF-8 file paths; '-' reads standard input once")
        subparser.add_argument("--json", action="store_true", help="Print one JSON report for all inputs")
    sensor = commands.add_parser("import-gas-sensor", help="Passively import explicit UCI270 batch lines; sensor features are not actuator commands")
    sensor.add_argument("file", help="One caller batch file or stdin (-), max8MiB")
    sensor.add_argument("--batch", type=int, required=True, help="Explicit source batch1..10")
    sensor.add_argument("--rows", type=int, nargs="+", required=True, help="1..16 unique positive physical source lines in caller order")
    sensor.add_argument("--source", required=True, help="Explicit source/license/preparation JSON, max64KiB")
    sensor.add_argument("--output", help="New graph file; never overwrite")
    sensor_extract = commands.add_parser("extract-gas-sensor-record", help="Revalidate sensor projection and recover one exact selected source line")
    sensor_extract.add_argument("file", help="Sensor graph or stdin (-), max1MiB")
    sensor_extract.add_argument("--row", type=int, required=True, help="Explicit retained physical source line")
    sensor_extract.add_argument("--output", help="New binary source line file; never overwrite")
    sensor_table = commands.add_parser("sensor-feature-table", help="Export revalidated retained sensor features to CSV with exact numeric tokens and provenance")
    sensor_table.add_argument("file", help="Sensor import graph or stdin (-), max1MiB")
    sensor_table.add_argument("--output", help="New CSV file; never overwrite")
    workspace = commands.add_parser("init-workspace", help="Create a new passive synthetic software starter using only installed resources")
    workspace.add_argument("directory", help="New workspace directory; never overwrite")
    quantitative_workspace = commands.add_parser("init-quantitative-workspace", help="Create a passive synthetic CSV, explicit trial profiles and walkthrough using only installed resources")
    quantitative_workspace.add_argument("directory", help="New workspace directory; never overwrite")
    commands.add_parser("simulate-device", help="Serve the SDK software simulator over bounded stdin/stdout JSON lines; no hardware")
    core_planning = commands.add_parser("plan-core", help="Plan one explicitly selected Core semantic/perceptual representation passively")
    core_planning.add_argument("file", help="Core0.1 file or stdin (-); max4MiB")
    core_planning.add_argument("--representation-index", type=int, required=True, help="Explicit zero-based semantic annotations0.1 representation index")
    core_planning.add_argument("--profile", required=True, help="Explicit semantic mapping/capability profile")
    core_planning.add_argument("--duration", type=float, required=True, help="Explicit requested duration in seconds")
    core_planning.add_argument("--output", help="New normal offline-plan JSON artifact; never overwrite")
    planning = commands.add_parser("plan", help="Create an offline JSON plan from a graph and explicit profile")
    planning.add_argument("file", help="Generic ResourceGraph file; '-' reads stdin")
    planning.add_argument("--profile", required=True, help="Mapping profile JSON file")
    planning.add_argument("--resource-id", required=True, help="Explicit graph resource to map")
    planning.add_argument("--duration", type=float, required=True, help="Requested seconds")
    for name, help_text in (
        ("bridge-core", "Project Core 0.1 into a graph retaining the original source"),
        ("extract-core", "Recover the original Core source embedded in an imported graph"),
    ):
        bridge = commands.add_parser(name, help=help_text)
        bridge.add_argument("file", help="Input file; '-' reads stdin")
        bridge.add_argument("--output", help="Create a new output file; existing paths are refused")
    importer = commands.add_parser("import-odornet", help="Import one explicit OdorNet-shaped CSV record")
    importer.add_argument("file", help="UTF-8 CSV input; '-' reads stdin")
    importer.add_argument("--row", type=int, required=True, help="One-based data record, excluding header")
    importer.add_argument("--source", required=True, help="Source/license manifest JSON")
    importer.add_argument("--output", help="Create a new Core file; existing paths are refused")
    perceptual = commands.add_parser("import-keller", help="Import one prepared Keller/Vosshall-shaped CSV observation as a graph")
    perceptual.add_argument("file", help="UTF-8 CSV; '-' reads stdin; 8 MiB maximum")
    perceptual.add_argument("--row", type=int, required=True, help="One-based logical data record, excluding header")
    perceptual.add_argument("--source", required=True, help="Source/license/preparation/rating-scale declaration JSON")
    perceptual.add_argument("--output", help="New graph file; existing paths are refused")
    selection = commands.add_parser("select-keller-csv", help="Stream explicit prepared CSV records into a bounded passive selection")
    selection.add_argument("file", help="Regular local UTF-8 prepared CSV; max1GiB, no stdin")
    selection.add_argument("--source", required=True, help="Explicit source declaration JSON")
    selection.add_argument("--rows", nargs="+", required=True, type=int, help="Unique one-based logical data records in requested order")
    selection.add_argument("--output-directory", required=True, help="New selection directory; never overwrite")
    reference_preparation = commands.add_parser("prepare-keller-reference", help="Passively prepare the exact pinned publisher workbook; no download or general Excel import")
    reference_preparation.add_argument("file", help="Local pinned XLSX, at most20MiB")
    reference_preparation.add_argument("--observations", nargs="+", type=int, help="Explicit unique zero-based source indices in caller order,1..100; default2500,2501,0")
    reference_preparation.add_argument("--output-directory", required=True, help="New preparation directory; never overwrite")
    cohort = commands.add_parser("import-keller-cohort", help="Import explicitly selected quantitative CSV observations and retain refusals")
    cohort.add_argument("file", help="Prepared UTF-8 CSV or '-'; 512 KiB maximum, whole source retained")
    cohort.add_argument("--rows", nargs="+", type=int, required=True, help="1..100 unique logical data records, caller order")
    cohort.add_argument("--source", required=True, help="Source/license/preparation/rating-scale declaration")
    cohort.add_argument("--output", help="New graph file; never overwrite")
    recover = commands.add_parser("extract-keller-source", help="Check cohort consistency and recover exact original CSV")
    recover.add_argument("file", help="Cohort graph or '-'; 2 MiB maximum")
    recover.add_argument("--output", help="New CSV file; never overwrite")
    batch = commands.add_parser("import-odornet-batch", help="Import explicit CSV records with per-record outcomes")
    batch.add_argument("file", help="UTF-8 CSV; '-' reads stdin")
    batch.add_argument("--rows", required=True, nargs="+", type=int, help="Unique one-based data records")
    batch.add_argument("--source", required=True, help="Source manifest JSON")
    batch.add_argument("--output", help="Create a new batch JSON file; never overwrite")
    extract = commands.add_parser("extract-csv-record", help="Extract one accepted Core record from a CSV batch")
    extract.add_argument("file", help="Batch JSON; '-' reads stdin")
    extract.add_argument("--row", required=True, type=int)
    extract.add_argument("--output", help="Create a new Core file; never overwrite")
    encoder = commands.add_parser("encode-frame", help="Export a checked offline plan as protocol frame data; never send")
    encoder.add_argument("file", help="Offline-plan artifact JSON; '-' reads stdin")
    encoder.add_argument("--capabilities", required=True, help="Explicit target capability response JSON")
    encoder.add_argument("--max-message-bytes", type=int, default=1024, help="Message bound excluding LF; ESP32 reference default 1024")
    encoder.add_argument("--output", help="New export artifact JSON; never overwrite")
    replay = commands.add_parser("replay-frame", help="Replay an export against an explicit trusted native software harness; no hardware")
    replay.add_argument("file", help="Frame export artifact; '-' reads stdin")
    replay.add_argument("--native-host", required=True, help="Explicit trusted native harness executable, not a serial port")
    replay.add_argument("--output", required=True, help="New checkpointed native transcript; never overwrite")
    trial = commands.add_parser("lifecycle-trial", help="Try an explicit trusted software adapter with an offline plan; no hardware")
    trial.add_argument("file", help="Explicit 5-second offline-plan artifact; '-' reads stdin; 8MiB maximum")
    trial.add_argument("--software-command-json", required=True, help="Trusted software executable/argument JSON array; no shell; report retains arguments")
    trial.add_argument("--expected-device-id", required=True, help="Explicit endpoint identity; never inferred from source")
    trial.add_argument("--output", required=True, help="New checkpointed trial report; never overwrite")
    combine = commands.add_parser("combine-core-selections", help="Compose explicit quantitative Core selections with exact source snapshots; never send")
    combine.add_argument('--selection', nargs=2, action='append', required=True, metavar=('CORE_FILE','INDEX'), help='Repeat1..16 times; caller-selected file and zero-based representation index')
    combine.add_argument('--output', help='New graph file; stdout when omitted; combined Core sources4MiB/graph8MiB')
    experiment = commands.add_parser("prepare-experiment", help="Compile an explicit ordered CSV trial table into passive offline plans")
    experiment.add_argument("table", help="UTF-8 CSV with trial_id,resource_id,duration; max 64 KiB")
    experiment.add_argument("--graph", required=True, help="Explicit source ResourceGraph")
    policies = experiment.add_mutually_exclusive_group(required=True)
    policies.add_argument("--profile", help="One explicit mapping/capability profile for all trials (dossier0.1)")
    policies.add_argument("--trial-profiles", help="Explicit trial-profiles JSON keyed by every trial_id (dossier0.2)")
    experiment.add_argument("--output-directory", required=True, help="New portable experiment directory; never overwrite")
    observation_core = commands.add_parser("export-observation-core", help="Passively select an observation result into Core with exact original graph context")
    observation_core.add_argument("file", help="Generic ResourceGraph file or stdin (-); max2MiB")
    observation_core.add_argument("--observation-id", required=True)
    observation_core.add_argument("--result-index", required=True, type=int, help="Explicit zero-based result index; no fallback")
    observation_core.add_argument("--odor-id", required=True, help="Caller-owned Core odor ID; never inferred from source")
    observation_core.add_argument("--output", help="New Core file; stdout when omitted; max4MiB")
    observation_source = commands.add_parser("extract-observation-source", help="Recover exact original graph from a consistent selected observation Core export")
    observation_source.add_argument("file", help="Exported Core file or stdin (-); max4MiB")
    observation_source.add_argument("--output", help="New graph file; stdout when omitted")
    view = commands.add_parser("render-analysis",help="Render revalidated retained analysis as standalone passive HTML")
    view.add_argument("file",help="Complete restorable trial-analysis0.1 JSON; max8MiB")
    view.add_argument("--output",required=True,help="New HTML file; no overwrite")
    restore = commands.add_parser("restore-analysis",help="Recover exact retained experiment inputs/plans and passively recompute analysis; never replay")
    restore.add_argument("file",help="Existing trial-analysis0.1 JSON; max256MiB")
    restore.add_argument("--output-directory",required=True,help="New restored dossier/sources/analysis folder; never overwrite")
    analysis = commands.add_parser("analyze-experiment", help="Passively join explicit observation IDs to a prepared dossier's execution receipts")
    analysis.add_argument("directory", help="Selected prepared-experiment directory")
    analysis.add_argument("--report", required=True, help="Retained run-experiment receipt report; max64MiB")
    analysis.add_argument("--observations", required=True, help="Separately supplied observation ResourceGraph; max8MiB")
    analysis.add_argument("--bindings", required=True, help="Explicit trial_id,observation_id CSV; max64KiB")
    analysis.add_argument("--output-directory", required=True, help="New analysis.json/trials.csv/measurements.csv directory; never overwrite")
    run_experiment = commands.add_parser("run-experiment", help="Verify and run one prepared experiment on explicitly selected trusted software")
    run_experiment.add_argument("directory", help="Explicit prepared-experiment directory; never selects transport")
    run_experiment.add_argument("--software-command-json", required=True, help="Trusted executable/argument JSON array; no shell; not sandboxed")
    run_experiment.add_argument("--expected-device-id", required=True)
    run_experiment.add_argument("--action", choices=("complete", "stop-first"), required=True)
    run_experiment.add_argument("--output", required=True, help="New checkpoint report; never overwrite; flush is not crash durability")
    sequence = commands.add_parser("run-sequence", help="Run explicit offline plans in order on trusted software; no hardware")
    sequence.add_argument("files", nargs="+", help="1–16 explicit offline-plan JSON files in execution order; no stdin")
    sequence.add_argument("--software-command-json", required=True, help="Trusted executable/argument JSON array; no shell; arguments retained")
    sequence.add_argument("--expected-device-id", required=True, help="Explicit software endpoint identity")
    sequence.add_argument("--output", required=True, help="New checkpointed sequence report; never overwrite")
    table = commands.add_parser("observation-table", help="Project graph measurements for analysis, preserving source/context; never execute")
    table.add_argument("file", help="Generic ResourceGraph; '-' reads stdin; 8 MiB maximum")
    table.add_argument("--output", help="New JSON analysis artifact; never overwrite")
    reference = commands.add_parser("reference-graph", help="Export known structural references as GraphML with exact source; no device action")
    reference.add_argument("file", help="Generic ResourceGraph file or stdin (-); 8 MiB maximum")
    reference.add_argument("--output-directory", required=True, help="New bundle directory; never overwrite")
    mix = commands.add_parser("compose-mixture", help="Author experimental relative mass parts; no rendering")
    mix.add_argument("--component", nargs=2, action="append", required=True, metavar=("CORE", "PARTS"))
    mix.add_argument("--odor-id", required=True, help="New distinct UUID URN")
    mix.add_argument("--output", required=True, help="New Core file; never overwrite")
    mix = commands.add_parser("inspect-mixture", help="Revalidate all retained mass-parts sources")
    mix.add_argument("file")
    mix = commands.add_parser("extract-mixture-component", help="Recover exact component after full revalidation")
    mix.add_argument("file")
    mix.add_argument("--index", type=int, required=True)
    mix.add_argument("--output", required=True)
    assoc = commands.add_parser("associate-mixture", help="Declare an association without rewriting Observation context")
    assoc.add_argument("--mixture", required=True)
    assoc.add_argument("--graph", required=True)
    assoc.add_argument("--observation-id", required=True)
    assoc.add_argument("--output", required=True)
    assoc = commands.add_parser("inspect-mixture-association", help="Revalidate a retained mixture/Observation association")
    assoc.add_argument("file")
    assoc = commands.add_parser("extract-association-source", help="Recover exact mixture or original graph")
    assoc.add_argument("file")
    assoc.add_argument("--source", choices=("mixture", "graph"), required=True)
    assoc.add_argument("--output", required=True)
    mix_workspace = commands.add_parser("init-mixture-workspace", help="Copy wholly authored mixture/Observation inputs; no preparation or execution")
    mix_workspace.add_argument("directory")
    mix_workspace = commands.add_parser("prepare-mixture-workspace", help="Prepare edited explicit mixture/Observation inputs into a NEW retained workspace")
    mix_workspace.add_argument("directory")
    mix_workspace.add_argument("--output-directory", required=True)
    mpeg = commands.add_parser("import-mpegv-scent", help="Import selected flat untimed MPEG-V2010 Scent intent; no command or XSD conformance claim")
    mpeg.add_argument("file")
    mpeg.add_argument("--source", required=True, help="Caller source_name/license/reference JSON declaration")
    mpeg.add_argument("--effect", action="append", required=True, help="Explicit source Effect ID, in requested order")
    mpeg.add_argument("--output", required=True)
    mpeg = commands.add_parser("inspect-mpegv-scent", help="Reconstruct the complete supported projection")
    mpeg.add_argument("file")
    mpeg = commands.add_parser("extract-mpegv-source", help="Recover exact XML or declaration after whole revalidation")
    mpeg.add_argument("file")
    mpeg.add_argument("--source", choices=("xml", "declaration"), default="xml")
    mpeg.add_argument("--output", required=True)
    p=commands.add_parser("prepare-scent-plan",help="Prepare literal caller-policy Scent plan offline; no source intensity/time inference")
    p.add_argument("file"); p.add_argument("--policy",required=True); p.add_argument("--output",required=True)
    p=commands.add_parser("export-scent-plan",help="Export revalidated Scent policy to normal offline-plan0.1 for frames/sequences/dossiers")
    p.add_argument("file"); p.add_argument("--output",required=True)
    p=commands.add_parser("inspect-scent-plan",help="Revalidate retained Scent source/policy and plan")
    p.add_argument("file")
    p=commands.add_parser("extract-scent-plan-source",help="Recover exact graph or policy after complete revalidation")
    p.add_argument("file"); p.add_argument("--source",choices=("graph","policy"),default="graph"); p.add_argument("--output",required=True)
    args = parser.parse_args(argv)
    if args.command in {"prepare-scent-plan","inspect-scent-plan","extract-scent-plan-source","export-scent-plan"}:
        return _scent_plan_command(args)
    if args.command in {"import-mpegv-scent", "inspect-mpegv-scent", "extract-mpegv-source"}:
        return _mpegv_command(args)
    if args.command in {"init-mixture-workspace", "prepare-mixture-workspace"}:
        return _mixture_workspace_command(args)
    if args.command in {"associate-mixture", "inspect-mixture-association", "extract-association-source"}:
        return _mixture_observation_command(args)
    if args.command in {"compose-mixture", "inspect-mixture", "extract-mixture-component"}:
        return _mixture_command(args)
    if args.command in {"import-gas-sensor", "extract-gas-sensor-record", "sensor-feature-table"}:
        return _gas_sensor_command(args)
    if args.command in {"init-workspace", "init-quantitative-workspace"}:
        return _init_workspace_command(args)
    if args.command == "simulate-device":
        from .experimental.stdio_simulator import main as serve_simulator
        return serve_simulator()
    if args.command == "plan-core":
        return _plan_core_command(args)
    if args.command == "combine-core-selections":
        return _combine_core_command(args)
    if args.command == "prepare-experiment":
        return _prepare_experiment_command(args)
    if args.command in {"export-observation-core", "extract-observation-source"}:
        return _observation_core_command(args)
    if args.command == "render-analysis":
        return _render_analysis_command(args)
    if args.command == "restore-analysis":
        return _restore_analysis_command(args)
    if args.command == "analyze-experiment":
        return _analyze_experiment_command(args)
    if args.command == "run-experiment":
        return _run_experiment_command(args)
    if args.command == "run-sequence":
        return _sequence_command(args)
    if args.command == "reference-graph":
        return _reference_graph_command(args)
    if args.command == "lifecycle-trial":
        return _lifecycle_trial_command(args)
    if args.command == "observation-table":
        return _observation_table_command(args)
    if args.command == "select-keller-csv":
        return _select_keller_command(args)
    if args.command == "prepare-keller-reference":
        return _prepare_keller_reference_command(args)
    if args.command in {"import-keller-cohort", "extract-keller-source"}:
        return _perceptual_cohort_command(args)
    if args.command == "import-keller":
        return _import_perceptual_command(args)
    if args.command == "replay-frame":
        return _replay_frame_command(args)
    if args.command == "encode-frame":
        return _encode_frame_command(args)
    if args.command in {"import-odornet-batch", "extract-csv-record"}:
        return _batch_csv_command(args)
    if args.command == "import-odornet":
        return _import_csv_command(args)
    if args.command in {"bridge-core", "extract-core"}:
        return _bridge_command(args)
    if args.command == "plan":
        return _plan_command(args)
    if args.files.count("-") > 1:
        parser.error("standard input '-' can appear only once")

    results = []
    exit_code = 0
    for filename in args.files:
        result: dict[str, Any] = {"input": filename}
        try:
            raw = sys.stdin.buffer.read() if filename == "-" else Path(filename).read_bytes()
        except OSError as error:
            result.update(status="error", error={"code": "input_error", "message": str(error)})
            exit_code = 2
        else:
            try:
                summary = inspect_bytes(raw)
            except (OpenSmellError, ValueError, TypeError, RecursionError) as error:
                result.update(status="invalid", error={"code": "invalid_document", "message": str(error)})
                exit_code = max(exit_code, 1)
            else:
                result.update(status="valid", **summary)
        results.append(result)

    if args.json:
        print(json.dumps({
            "report_version": "0.1",
            "command": args.command,
            "results": results,
        }, ensure_ascii=True, indent=2, allow_nan=False))
    else:
        print("\n".join(_text_result(result, detailed=args.command == "inspect") for result in results))
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
