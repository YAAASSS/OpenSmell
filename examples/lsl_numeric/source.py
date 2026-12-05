"""Independent authored pylsl numeric source, no OpenSmell/capture imports."""
import argparse
import json
from pathlib import Path
import time


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-id', required=True)
    parser.add_argument('--mode', choices=['complete', 'short', 'wrong-unit', 'duplicate'], default='complete')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--ready-file', type=Path, help='NEW local readiness signal for the owned-process proof')
    args = parser.parse_args()
    if args.ready_file and args.ready_file.exists(): raise FileExistsError('Readiness path already exists')
    with args.output.open('x', encoding='utf-8') as stream:
        report = {'status': 'incomplete', 'physical_validation': False, 'samples': [], 'mode': args.mode}
        def save():
            stream.seek(0); json.dump(report, stream, indent=2, allow_nan=False); stream.truncate(); stream.flush()
        save()
        import pylsl
        pylsl.set_config_content('[multicast]\nResolveScope = machine\n[lab]\nKnownPeers = {127.0.0.1}\n')
        def outlet():
            info = pylsl.StreamInfo('OpenSmell numeric software fixture', 'OpenSmellNumericExample', 2, 0, pylsl.cf_double64, args.source_id)
            channels = info.desc().append_child('channels')
            first = channels.append_child('channel'); first.append_child_value('label', 'synthetic.a')
            first.append_child_value('unit', 'wrong' if args.mode == 'wrong-unit' else 'arbitrary')
            channels.append_child('channel').append_child_value('label', 'synthetic.b')
            info.desc().append_child('org_caller_future').append_child_value('opaque', 'unknown α & retained')
            return pylsl.StreamOutlet(info, chunk_size=1)
        sender = outlet(); duplicate = outlet() if args.mode == 'duplicate' else None
        if args.ready_file:
            with args.ready_file.open('x') as ready: ready.write('outlets_created\n')
        print(json.dumps({'status': 'ready', 'source_id': args.source_id}), flush=True)
        if not sender.wait_for_consumers(timeout=8):
            report.update(status='no_consumer'); save(); return 3
        base = pylsl.local_clock()
        # Duplicate/regressing source stamps deliberately remain uncorrected.
        for values, offset in list(zip([[-0.0, 0.0], [1.25, -2.5], [0.0, 3.0], [-4.0, .125]], [0, .01, .01, .005]))[:2 if args.mode == 'short' else 4]:
            stamp = base + offset
            sender.push_sample(values, timestamp=stamp)
            report['samples'].append({'values': values, 'source_timestamp': stamp}); save()
        report.update(status='sent', pylsl_version=pylsl.__version__, liblsl=pylsl.library_info()); save()
        time.sleep(2)  # Keep the owned fixture alive through a short receiver timeout.
        return 0


if __name__ == '__main__': raise SystemExit(main())
