import { test } from 'node:test';
import assert from 'node:assert/strict';
import { validateRecording, frameAt, comparable } from '../dist/data.js';

function validRecording() {
  const run = (id, input) => ({ id, label: id, times: [0, .1, .2, .3], voltage: [[-60, -60], [-59, -60], [-58, -59], [-57, -58]], inputs: [[input, 0], [input, 0], [0, 0], [0, 0]], body: Array.from({ length: 4 }, (_, i) => [[i, 0], [i + 1, 0]]), controller: { state: 'unused' }, initialHash: 'same', seed: 1, comparisonKey: 'pair', config: { model: 'test' } });
  return { format: 'yaminabe-replay/1', layoutKind: 'schematic', cells: [{ id: 'AA', kind: '感覚', position: [0, 0, 0], positionKind: 'schematic' }, { id: 'BB', kind: '運動', position: [1, 0, 0], positionKind: 'schematic' }], edges: [], modules: [{ id: 'input', targets: ['AA'] }], units: { voltage: 'mV', inputs: 'pA' }, runs: [run('on', 12), run('off', 0)] };
}

test('recording validates and paired runs use their timestamps', () => {
  const d = validateRecording(validRecording());
  assert.equal(d.cells.length, 2); assert.equal(d.runs.length, 2);
  assert.equal(d.runs[0].times.length, d.runs[0].body.length);
  assert.equal(d.runs[0].controller.state, 'unused');
  assert.match(comparable(...d.runs), /一致/);
  const i = frameAt(d.runs[0], .1);
  assert.equal(d.runs[0].inputs[i][0], 12); assert.equal(d.runs[1].inputs[i][0], 0);
});
test('samples use their timestamps, do not interpolate transitions, and reject extrapolation', () => {
  const r = { times: [1, 1.2, 2.3, 4] };
  assert.equal(frameAt(r, 1.19), 0); assert.equal(frameAt(r, 1.2), 1);
  assert.equal(frameAt(r, 0), -1); assert.equal(frameAt(r, 4.1), -1);
});
test('missing series and null samples remain missing', () => {
  const d = validRecording(); delete d.runs[0].inputs; d.runs[0].voltage[3] = null;
  validateRecording(d); assert.equal(d.runs[0].inputs, undefined); assert.equal(d.runs[0].voltage[3], null);
});
test('import rejects duplicate IDs, unresolved targets, wrong dimensions and invalid timing', () => {
  const mutations = [d => { d.cells[1].id = d.cells[0].id; }, d => { d.modules[0].targets = ['missing']; }, d => { d.runs[0].voltage[0] = [1]; }, d => { d.runs[0].times[2] = d.runs[0].times[1]; }];
  for (const mutate of mutations) { const d = validRecording(); mutate(d); assert.throws(() => validateRecording(d)); }
});
test('anatomical positions require declared origin and consistent position kind', () => {
  const d = validRecording(); d.layoutKind = 'anatomical'; assert.throws(() => validateRecording(d));
  d.cells.forEach(c => { c.positionKind = 'anatomical'; }); assert.throws(() => validateRecording(d));
  d.coordinateSource = 'test coordinates'; validateRecording(d);
});
test('same seed alone does not imply matched controls', () => {
  const [a, b] = validRecording().runs;
  delete b.comparisonKey; assert.match(comparable(a, b), /未確認/);
});
