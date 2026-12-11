import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
const source = fs.readFileSync(new URL('../dist/app.js', import.meta.url), 'utf8');
const body = source.slice(source.indexOf('function buildNewRunPayload()'), source.indexOf('async function previewNewSimulation()'));
function context() {
  const elements = new Proxy({}, {get: (items, key) => items[key] ||= {value: '', checked: false}});
  const c = {elements, experienceSegments: [], createPoints: [], createTouched: {}, moduleRecords: new Map(),
    $: id => elements[id], checkedValues: id => id === 'create-condition-options' ? ['selected-condition'] : []};
  vm.createContext(c); vm.runInContext(body, c); return c;
}
test('displayed duration survives repeated creation and selected conditions are sent', () => {
  const c = context(); c.elements['create-duration'].value = '100';
  for (let i=0;i<2;i++) {
    const p = c.buildNewRunPayload(); assert.equal(p.overrides.duration_s,100);
    assert.equal(p.conditionIds[0], 'selected-condition'); assert.equal(p.moduleIds, undefined);
  }
});
test('explicit ASH false and independent start preset survive without salt modules', () => {
  const c = context(); c.createTouched.ash=true; c.elements['create-start-input'].value='gentle_posterior_touch';
  const p=c.buildNewRunPayload(); assert.equal(p.overrides.environment_ash_enabled,false);
  assert.equal(p.overrides.input,'gentle_posterior_touch');
});
test('reopening initialized create form preserves visible overrides', () => {
  const c=context(); c.elements['create-duration'].value='100';
  Object.assign(c, {createFormInitialized: true, syncCreatePanelSurface(){}, updateCreateStimulusFields(){}, updateCreateSaltFields(){}, renderExperienceSegments(){}, renderFieldSchedules(){}, drawPlacement(){}});
  const setup=source.slice(source.indexOf('function setupCreateForm()'),source.indexOf('function scheduleScaleAt('));
  vm.runInContext(setup,c); c.setupCreateForm(); assert.equal(c.buildNewRunPayload().overrides.duration_s,100);
});
