"""Exercise the normal extracted mixture entry using an already installed SDK."""
import json
from pathlib import Path
import shutil


def verify(kit, python, output, run):
    output = Path(output)
    output.mkdir()
    base = [python, 'try_kit.py', '--mixture', '--output-directory']
    passive = output/'passive workspace'
    run([*base, passive])
    assert json.loads((passive/'workspace.json').read_bytes())['status'] == 'prepared'
    assert not (passive/'node-transfer.json').exists()
    original = (passive/'association.osmell').read_bytes()
    moved = output/'moved workspace'
    passive.rename(moved)
    run([python, '-I', '-m', 'opensmell', 'extract-association-source', moved/'association.osmell',
         '--source', 'graph', '--output', output/'recovered.osmell'])
    assert (output/'recovered.osmell').read_bytes() == (moved/'observations.osmell').read_bytes()
    same = output/'repeated'
    run([*base, same, '--input-directory', moved, '--verify-node'])
    assert (same/'association.osmell').read_bytes() == original
    assert (same/'node-returned.osmell').read_bytes() == original
    assert json.loads((same/'node-transfer.json').read_bytes())['status'] == 'passed'
    c = json.loads((moved/'choices.json').read_bytes())
    c['parts'] = ['2', '1']; (moved/'choices.json').write_text(json.dumps(c))
    edited = output/'edited'
    run([*base, edited, '--input-directory', moved])
    assert (edited/'association.osmell').read_bytes() != original
    assert (moved/'association.osmell').read_bytes() == original
    shutil.rmtree(moved)
    # Copies retained in the prepared result allow independent future preparation.
    run([*base, output/'from retained', '--input-directory', edited, '--verify-node'])
    assert (output/'from retained/association.osmell').read_bytes() == (edited/'association.osmell').read_bytes()
    run([*base, edited], expected=1)
    assert (edited/'association.osmell').read_bytes() != original
    c['parts'] = ['1', '0']; (edited/'choices.json').write_text(json.dumps(c))
    bad = output/'invalid'
    run([*base, bad, '--input-directory', edited, '--verify-node'], expected=1)
    assert not bad.exists()
    for options in (['--simulate'], ['--comparison'], ['--duration', '1'], ['--graph', edited/'observations.osmell']):
        run([*base, output/'mixed', *options], expected=2)
        assert not (output/'mixed').exists()
    run([python, 'try_kit.py', '--verify-node'], expected=2)
    run([python, 'try_kit.py', '--input-directory', edited], expected=2)
    return {'passed': True, 'moved_reprepared_equal': True, 'explicit_node_transfer': True,
            'edited_parts_new_output': True, 'old_association_unchanged': True,
            'invalid_collision_mixed_modes_refused': True, 'physical_validation': False}
