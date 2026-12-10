#!/usr/bin/env python3
"""Rebuild the salt replay from the current result directories without NumPy."""
import array
import json
import math
import re
import struct
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
VIEWER = ROOT / "GUI/yaminabe-neural-viewer"
REGISTRY = json.loads((ROOT / "fundamental/worm/vendor/modWorm/neurons.json").read_text())['neurons']
CELL_IDS = [cell['name'] for cell in REGISTRY]
CONDITIONS = [
    ('A_low_salt_history', 25, True, 'A 25 mM / 記憶'),
    ('B_high_salt_history', 100, True, 'B 100 mM / 記憶'),
    ('C_low_salt_control', 25, False, 'C 25 mM / 対照'),
    ('D_high_salt_control', 100, False, 'D 100 mM / 対照'),
]
RESULTS = {1: ROOT / 'results/塩経験多階層統合比較_通常',
           500: ROOT / 'results/塩経験多階層統合比較_濃度500倍'}
SAMPLE_STEP = 5


def json_safe(value):
    if isinstance(value, dict):
        return {key: json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [json_safe(item) for item in value]
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    return value


def read_npy(archive, name):
    payload = archive.read(name + '.npy')
    major = payload[6]
    length_size = 2 if major == 1 else 4
    header_size = struct.unpack('<H' if major == 1 else '<I', payload[8:8 + length_size])[0]
    offset = 8 + length_size + header_size
    header = payload[8 + length_size:offset].decode('latin1')
    shape_text = re.search(r"'shape':\s*\(([^)]*)\)", header).group(1)
    shape = tuple(int(value.strip()) for value in shape_text.split(',') if value.strip())
    fortran = "'fortran_order': True" in header
    values = array.array('d')
    values.frombytes(payload[offset:])
    if struct.pack('=I', 1) != struct.pack('<I', 1):
        values.byteswap()
    return shape, fortran, values


def at(table, row, col=None):
    shape, fortran, values = table
    if col is None:
        return values[row]
    return values[col * shape[0] + row] if fortran else values[row * shape[1] + col]


def main():
    runs, comparisons = [], []
    for scale, result_dir in RESULTS.items():
        summaries = {row['condition']: row for row in json.loads((result_dir / 'summary.json').read_text())}
        for name, experience, history, label in CONDITIONS:
            behavioral = summaries[name]
            refs = behavioral['experiment_refs']
            module_ids = [Path(module['path']).name for module in refs['module_refs']]
            condition_id = refs['conditions'][0]['path'].removeprefix('condition/worm/').removesuffix('.json')
            stimulation_id = refs['stimulation_refs'][0]['id']
            run_id = f"salt_all_modules_{scale}x_{name[0]}"
            path = result_dir / 'raw' / name / 'timeseries.npz'
            wanted = ['time_s', 'voltage_mV', 'threshold_mV', 'x_body_native', 'y_body_native',
                      'salt_nacl_mM', 'salt_context_state', 'salt_dag_state', 'salt_pkc_state',
                      'salt_unc64_state', 'salt_aser_release', 'salt_aib_current_pA',
                      'salt_aiy_current_pA', 'salt_smbd_current_pA']
            with zipfile.ZipFile(path) as archive:
                tables = {key: read_npy(archive, key) for key in wanted}
            n = tables['time_s'][0][0]
            indices = list(range(0, n, SAMPLE_STEP))
            if indices[-1] != n - 1:
                indices.append(n - 1)
            times = [at(tables['time_s'], i) for i in indices]
            voltage, threshold = tables['voltage_mV'], tables['threshold_mV']
            cell_signals = {}
            for cell_index, cell in enumerate(CELL_IDS):
                volts = [at(voltage, i, cell_index) for i in indices]
                vths = [at(threshold, i, cell_index) for i in indices]
                response = [v - vth for v, vth in zip(volts, vths)]
                cell_signals[cell] = {'voltage': [round(x, 3) for x in volts],
                                      'response': [round(x, 3) for x in response]}
            body = [[[at(tables['x_body_native'], i, node), at(tables['y_body_native'], i, node)]
                     for node in range(24)] for i in indices]
            salt = {}
            for output, key, digits in [('nacl_mM', 'salt_nacl_mM', 3), ('context', 'salt_context_state', 5),
                                        ('dag', 'salt_dag_state', 5), ('pkc', 'salt_pkc_state', 5),
                                        ('unc64', 'salt_unc64_state', 5), ('release', 'salt_aser_release', 5),
                                        ('aibCurrent_pA', 'salt_aib_current_pA', 5), ('aiyCurrent_pA', 'salt_aiy_current_pA', 5),
                                        ('smbdCurrent_pA', 'salt_smbd_current_pA', 5)]:
                salt[output] = [round(at(tables[key], i), digits) for i in indices]
            after = [i for i in range(n) if at(tables['time_s'], i) >= 5]
            mean = lambda key: sum(at(tables[key], i) for i in after) / len(after)
            maxabs = lambda key: max(abs(at(tables[key], i)) for i in after)
            run_label = f'{label} · {scale}×'
            runs.append({'id': run_id, 'label': run_label, 'times': [round(t, 3) for t in times],
                         'body': [[[round(v, 4) for v in point] for point in frame] for frame in body],
                         'cellSignals': cell_signals, 'saltContext': salt, 'comparisonSet': 'salt_all_modules',
                         'chooser': {'moduleIds': module_ids, 'conditionId': condition_id, 'stimulationId': stimulation_id,
                                     'resultDirectory': result_dir.relative_to(ROOT).as_posix(),
                                     'resultConditionDirectory': Path(condition_id).name},
                         'seed': behavioral.get('experiment_refs', {}).get('common_seed', 8202027),
                         'config': {'scale': scale, 'experience_mM': experience, 'history': history,
                                    'modules': module_ids, 'solver': 'gpu'},
                         'comparisonKey': 'salt_all_modules', 'controller': {'state': 'unused'}})
            comparisons.append({'id': run_id, 'label': run_label, 'scale': scale, 'experience': experience,
                                'history': history, 'contextMean': mean('salt_context_state'),
                                'releaseMean': mean('salt_aser_release'), 'aibAbsMax': maxabs('salt_aib_current_pA'),
                                'aiyAbsMax': maxabs('salt_aiy_current_pA'), 'smbdAbsMax': maxabs('salt_smbd_current_pA'),
                                'axisSpeed10to20': behavioral['mean_axis_speed_10_20'],
                                'netDisplacement': behavioral['net_displacement']})
    payload = {'comparisonSet': 'salt_all_modules', 'runs': runs, 'comparisons': comparisons,
               'provenance': {'result': 'results/塩経験多階層統合比較_通常/ and results/塩経験多階層統合比較_濃度500倍/',
                              'sampling': '50 ms display samples derived from 10 ms saved series',
                              'scope': 'Current Cook 2019 result directories with all five configured modules enabled.'}}
    output = VIEWER / 'dist/data/demo-salt-context-all-modules.json'
    output.write_text(json.dumps(json_safe(payload), ensure_ascii=False, separators=(',', ':'), allow_nan=False) + '\n', encoding='utf-8')
    print(f'Wrote {len(runs)} current salt result runs to {output} ({output.stat().st_size / 1e6:.1f} MB)')


if __name__ == '__main__':
    main()
