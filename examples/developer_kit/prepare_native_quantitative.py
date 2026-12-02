"""Passive Core selection -> three-trial dossier for the explicit native kit recipe.

No endpoint is selected or started. The caller supplies every mapping/duration.
Run from the extracted kit with its Python SDK installed.
"""
import argparse
import csv
import io
import json
from pathlib import Path

from opensmell.experimental.core_planning import project_core_selection
from opensmell.experimental.experiment import prepare_experiment


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--core', type=Path, required=True)
    parser.add_argument('--representation-index', type=int, required=True)
    parser.add_argument('--profile', type=Path, required=True)
    parser.add_argument('--duration', required=True, help='Explicit seconds for each of three trials')
    parser.add_argument('--output', type=Path, required=True, help='New dossier directory')
    args = parser.parse_args()
    graph, resource_id = project_core_selection(args.core.read_bytes(), args.representation_index)
    table = io.StringIO(newline='')
    writer = csv.writer(table)
    writer.writerow(['trial_id', 'resource_id', 'duration', 'caller_note'])
    for trial_id in ('first', 'second', 'third'):
        writer.writerow([trial_id, resource_id, args.duration, 'Synthetic native software recipe; no measured output'])
    prepare_experiment(table.getvalue().encode(), (json.dumps(graph) + '\n').encode(),
                       args.profile.read_bytes(), args.output)
    print(json.dumps({'status': 'prepared', 'directory': str(args.output),
                      'trial_ids': ['first', 'second', 'third'], 'physical_validation': False}))


if __name__ == '__main__':
    main()
