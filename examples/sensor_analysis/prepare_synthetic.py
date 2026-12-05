"""Create NEW authored synthetic train/test inputs. No historical measurements."""
import argparse
import json
from pathlib import Path
from opensmell.experimental.gas_sensor import import_gas_sensor_batch, gas_sensor_feature_csv


def prepare(directory):
    directory = Path(directory)
    if directory.exists():
        raise FileExistsError('Choose a NEW directory')
    payloads = {}
    for part, batch, values in [('train', 1, [(1, 1), (1, 3), (2, 9), (2, 11)]),
                                 ('test', 2, [(1, 2), (2, 10)])]:
        # Two informative features,126 constant features; concentration NOT a feature.
        lines = [f'{label};{10 + batch} ' + ' '.join(f'{i}:{value if i < 3 else 0}' for i in range(1, 129)) + '\r\n'
                 for label, value in values]
        raw = ''.join(lines).encode('ascii')
        source = (json.dumps({'name': 'OpenSmell authored synthetic analysis fixture',
            'url': 'https://github.com/YAAASSS/OpenSmell/tree/main/examples/sensor_analysis',
            'kind': 'synthetic', 'license': 'Apache-2.0; authored values, not UCI data',
            'preparation': f'Authored illustrative {part} partition; not acquired sensor measurements.',
            'org.caller.future': {'opaque_integer': 900719925474099312345}}) + '\n').encode()
        graph = import_gas_sensor_batch(raw, rows=list(range(1, len(lines) + 1)), batch=batch, source_raw=source)
        payloads.update({part + '.dat': raw, part + '-source.json': source,
                         part + '.osmell': graph, part + '.csv': gas_sensor_feature_csv(graph)})
    directory.mkdir(parents=True, exist_ok=False)
    for name, raw in payloads.items():
        with (directory / name).open('xb') as stream:
            stream.write(raw)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-directory', type=Path, required=True)
    prepare(parser.parse_args().output_directory)
