import * as THREE from 'three';
import { OrbitControls } from 'three/addons/OrbitControls.js';
import { SVGRenderer } from './vendor/renderers/SVGRenderer.js';
import { validateRecording, frameAt } from './data.js?v=20261209-k';
import { cellGlyphGeometry, edgeCurve, curveSegments, schematicDepthPosition } from './network-style.js?v=20261205-i';
import { paperGlyph, makeAnatomyGroup, drawPaperBody } from './paper-anatomy.js?v=20261204-h';

const $ = id => document.getElementById(id);
let data, primaryData = null, selected = 0, view = 'network', playing = false, time = 0, dirty = true, bodyView = 'result';
let scene, camera, renderer, controls, cellMesh, edgeMesh, gapMesh, edgeDimMesh, gapDimMesh, highlightMesh, marker, targetMarkers, molecules, stimulus, muscleGroup, bodyLine, networkGroup;
let moleculeStateParticles = [], releaseParticles = [];
let bodyPan = { x: 0, y: 0 }, bodyPanPointer = null;
let idIndex, neighbors, moduleTargets = [], limit = [0, 12], pointerDown, hover = -1;
let reversalConfigs = {}, moduleRecords = new Map(), conditionRecords = new Map(), stimulationRecords = new Map(), chooserLocked = false, manualChooser = { modules: [], conditions: [], stimulation: '' };
let createPoints = [];
let experienceSegments = [];
let createTouched = {};
let createFormInitialized = false;
let trajectorySignature = '';
let traceLegendSignature = '';
let svgMode = false;
let edgePaths = new Map(), edgeFocusRanges = [], edgeFocusKey = '', tickMesh, connectionSelection = -1;
let cellPositions = [], musclePositions = new Map();
let anatomyGroup, nmjMesh, muscleLookup = new Map(), nmjPaths = new Map();
const indexFor = r => frameAt(r, time);
const currentRun = () => data.runs.find(r => r.id === $('run-select').value) || data.runs[0];
const compareRunsFor = run => run.comparisonSet ? data.runs.filter(item => item.comparisonSet === run.comparisonSet) : [run];
const compareColors = ['#82949c', '#ee963f', '#b9cf58', '#a997c9', '#59b8b3', '#d97878', '#9bb2d5', '#d0a267'];
const currentModule = () => data.modules[0];
const stimulationIdsForRun = run => run.stimulationIds || run.chooser?.stimulationIds || [run.chooser?.stimulationId].filter(Boolean);
function resultOptionLabel(run) {
  let directory = run.resultDirectory || run.chooser?.resultDirectory;
  let condition = run.resultConditionDirectory || run.chooser?.resultConditionDirectory;
  if (!directory && run.comparisonSet && reversalConfigs[run.comparisonSet]) {
    const profile = reversalConfigs[run.comparisonSet];
    const matched = profile.conditions.find(item => run.id.endsWith(`_${item.condition_name}`));
    directory = profile.resultDirectory;
    condition ||= matched?.condition_name;
  }
  if (directory) return `${directory.split('/').at(-1)} / ${condition || run.id}`;
  return run.label || run.id;
}
function populateRunOptions(preferredValue = $('run-select').value) {
  const select = $('run-select'), savedGroup = select.querySelector('optgroup[data-saved="true"]');
  const runOptions = (primaryData?.runs || data.runs).map(run => new Option(resultOptionLabel(run), run.id));
  select.replaceChildren(...runOptions, ...(savedGroup ? [savedGroup] : []));
  if (preferredValue && [...select.options].some(option => option.value === preferredValue)) select.value = preferredValue;
}
const checkedValues = id => [...$(id).querySelectorAll('input[type="checkbox"]:checked')].map(input => input.value);
function setCheckedValues(id, values, disabled = false) {
  const selected = new Set(values), container = $(id);
  for (const input of container.querySelectorAll('input[type="checkbox"]')) {
    input.checked = selected.has(input.value);
    input.disabled = disabled;
  }
}
function ensureConditionChoice(id, label) {
  const container = $('condition-options');
  if ([...container.querySelectorAll('input[type="checkbox"]')].some(input => input.value === id)) return;
  const option = document.createElement('label'); option.className = 'choice-option'; option.title = 'result manifest';
  const input = document.createElement('input'); input.type = 'checkbox'; input.value = id;
  const name = document.createElement('span'); name.textContent = label || id.split('/').at(-1);
  option.append(input, name); container.append(option);
  conditionRecords.set(id, { id, condition_id: name.textContent, source: 'result manifest' });
}
function renderChoiceList(id, items) {
  const container = $(id);
  container.replaceChildren(...items.map(item => {
    const label = document.createElement('label');
    label.className = 'choice-option';
    const input = document.createElement('input');
    input.type = 'checkbox'; input.value = item.id;
    const name = document.createElement('span'); name.textContent = item.label;
    if (item.group) label.title = item.group;
    label.append(input, name);
    return label;
  }));
}
function showConditionDetails(record, label, group = '') {
  const labels = {
    description: '概要', input_origin: '入力', comparison_control: '対照', module_names: 'モジュール',
    enabled_reversal_modules: '追加機構', stimulus: '刺激', model_configuration: 'モデル',
    seed: 'seed', duration_s: '時間', dt_s: '刻み', solver: '計算', gpu_vth_policy: 'Vth',
    result_reference: '結果', result_status: '結果', result_note: '状態', source: '出典', input: '入力', modules: 'モジュール', targets: '対象',
    experience: '経験', history_dependent_state_enabled: '履歴', test: '試験条件', module_parameter_assumptions: '係数仮定',
  };
  const visibleKeys = Object.keys(labels).filter(key => record?.[key] != null);
  const format = value => {
    if (Array.isArray(value)) return value.map(format).join('、');
    if (value && typeof value === 'object') return Object.entries(value).map(([key, nested]) => `${key.replaceAll('_', ' ')}: ${format(nested)}`).join(' / ');
    if (typeof value === 'boolean') return value ? 'ON' : 'OFF';
    if (value === 'completed') return '完了';
    if (value === 'not_completed_gpu_unavailable') return '未完了（GPU利用不可）';
    return String(value);
  };
  text('condition-title', record?.condition_id || record?.id || label || '条件');
  const rows = [];
  if (group) rows.push(['種別', group]);
  for (const key of visibleKeys) rows.push([labels[key], format(record[key])]);
  $('condition-details').replaceChildren(...rows.map(([key, value]) => {
    const row = document.createElement('div'); row.className = 'condition-detail-row';
    const term = document.createElement('span'); term.textContent = key;
    const detail = document.createElement('span'); detail.textContent = value;
    row.append(term, detail); return row;
  }));
  $('condition-config').hidden = false;
}
function showModuleSources(module, label) {
  text('condition-title', label || module.id);
  const details = [
    ['作用', module.scope], ['対象', module.targets], ['入力', module.inputs],
    ['状態', module.states], ['出力', module.outputs], ['実装状態', module.status],
  ].filter(([, value]) => value != null && (Array.isArray(value) ? value.length : String(value).length));
  const rows = details.map(([label, value]) => ({ label: `${label}：${Array.isArray(value) ? value.join('、') : value}` }));
  const sources = module.sources || [];
  rows.push(...(sources.length ? sources.map(source => ({ label: source.label, url: source.url })) : [{ label: '論文リンクなし' }]));
  $('condition-details').replaceChildren(...rows.map(source => {
    const row = document.createElement('div'); row.className = 'condition-detail-row module-source-row';
    if (source.url) {
      const link = document.createElement('a'); link.href = source.url; link.target = '_blank'; link.rel = 'noopener noreferrer'; link.textContent = source.label;
      row.append(link);
    } else {
      const item = document.createElement('span'); item.textContent = source.label; row.append(item);
    }
    return row;
  }));
  $('condition-config').hidden = false;
}
function rememberChooser() {
  if (chooserLocked) return;
  manualChooser = { modules: checkedValues('module-options'), conditions: checkedValues('condition-options'), stimulation: $('stimulus-select').value };
}
function setChooser(modules, condition, stimulation, disabled, conditionLabel = '') {
  setCheckedValues('module-options', modules || [], disabled);
  const conditionIds = Array.isArray(condition) ? condition : condition ? [condition] : [];
  for (const id of conditionIds) ensureConditionChoice(id, conditionLabel);
  setCheckedValues('condition-options', conditionIds, disabled);
  $('stimulus-select').value = stimulation || '';
  $('stimulus-select').disabled = disabled;
}
function applyRunChooser(run) {
  if (run.chooser) {
    if (!chooserLocked) rememberChooser();
    chooserLocked = true;
    setChooser(run.chooser.moduleIds, run.chooser.conditionId, run.chooser.stimulationId, true, run.chooser.conditionLabel);
    return;
  }
  const config = reversalConfigs[run.comparisonSet];
  if (!config) {
    if (chooserLocked) {
      chooserLocked = false;
      setChooser(manualChooser.modules, manualChooser.conditions, manualChooser.stimulation, false);
    } else rememberChooser();
    return;
  }
  if (!chooserLocked) rememberChooser();
  const condition = config.conditions.find(item => run.id.endsWith(`_${item.condition_name}`));
  if (!condition) return;
  const moduleIds = condition.module_names.map(name => config.module_catalog[name]?.directory?.split('/').at(-1)).filter(Boolean);
  const matchingRecord = condition.conditionId
    ? [...conditionRecords].find(([id]) => id === condition.conditionId)
    : [...conditionRecords].find(([, record]) =>
    record.condition_id === condition.condition_name &&
    record.stimulus?.multiplier === condition.stimulus?.multiplier &&
    JSON.stringify(record.module_names || []) === JSON.stringify(condition.module_names || []));
  chooserLocked = true;
  setChooser(condition.moduleIds || moduleIds, condition.conditionId || matchingRecord?.[0], condition.stimulationId, true);
}
const isCookNetwork = () => Boolean(data && (data.paperReference || data.networkReference === 'COOK 2019'));
const valueAt = (run, key, index, cell = selected) => {
  if (index < 0) return null;
  const cellId = data?.cells?.[cell]?.id;
  const sparse = cellId && run.cellSignals?.[cellId]?.[key];
  if (sparse) return sparse[index] ?? null;
  if (key === 'response' && cellId && run.cellSignals?.[cellId]?.voltage) return run.cellSignals[cellId].voltage[index] ?? null;
  return run[key]?.[index]?.[cell] ?? null;
};
const text = (id, value) => { $(id).textContent = value; };
const color = new THREE.Color();
const ramp = [0x78858b, 0x8e9a9f, 0xb0b6b8, 0xc68d66, 0xee963f].map(c => new THREE.Color(c));
function rampColor(value, min, max, target) {
  if (value == null) return target.setHex(0x9ba7ac);
  const f = THREE.MathUtils.clamp((value - min) / (max - min), 0, 1) * (ramp.length - 1), i = Math.min(Math.floor(f), ramp.length - 2);
  return target.copy(ramp[i]).lerp(ramp[i + 1], f - i);
}
function setStatus(message) { text('status', message); }
function replaceWeightedGeometry(mesh, positions, colors, dashed = false) {
  mesh.geometry.dispose();
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geometry.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
  mesh.geometry = geometry;
  if (dashed) mesh.computeLineDistances();
}
function setRunRange() {
  const run = currentRun();
  limit = [run.times[0], run.times.at(-1)];
  time = THREE.MathUtils.clamp(time, ...limit);
  $('timeline').min = limit[0]; $('timeline').max = limit[1];
  const staticOnly = run.times.length === 1;
  $('play').disabled = $('step-back').disabled = $('step-forward').disabled = $('timeline').disabled = staticOnly;
  dirty = true;
}
async function loadCatalog() {
  try {
    const response = await fetch('./data/catalog.json?v=20261209-h');
    if (!response.ok) throw new Error('カタログを読み込めません');
    const catalog = await response.json();
    renderChoiceList('module-options', catalog.modules);
    renderChoiceList('condition-options', catalog.conditions);
    moduleRecords = new Map(catalog.modules.map(item => [item.id, item]));
    conditionRecords = new Map(catalog.conditions.map(item => [item.id, item.data]));
  } catch (error) { console.error(error); }
}
async function loadStimulations() {
  try {
    const response = await fetch('./data/stimulation-worm.json?v=20261209-e');
    if (!response.ok) throw new Error('刺激一覧を読み込めません');
    const source = await response.json();
    stimulationRecords = new Map(source.stimulations.map(item => [item.id, item]));
    $('stimulus-select').replaceChildren(new Option('選択', ''), ...source.stimulations.map(item => new Option(item.id, item.id)));
    $('stimulus-select').disabled = false;
    $('stimulus-select').onchange = () => {
      rememberChooser();
      const stimulation = source.stimulations.find(item => item.id === $('stimulus-select').value);
      if (!stimulation) { $('stimulus-config').hidden = true; return; }
      const config = stimulation.data || {};
      const targets = config.targets || stimulation.targets || [];
      const amplitude = targets.map(target => target.current_pA ?? target.peak_pA).filter(value => Number.isFinite(value));
      const strength = config.gain_pA != null
        ? `${config.gain_pA} pA${config.multiplier != null ? ` × ${config.multiplier}` : ''}`
        : config.experience_conditions?.length
          ? `${config.experience_conditions.map(item => item.NaCl_mM).join(' / ')} mM`
          : amplitude.length ? `最大 ${Math.max(...amplitude)} pA` : '—';
      const targetLabel = targets.map(target => target.cell).filter(Boolean).join('・')
        || (config.field || config.kind?.startsWith('environmental_') ? '環境場' : '—');
      const first = targets.map(target => target.nonzero_first_sample_s).filter(Number.isFinite);
      const last = targets.map(target => target.nonzero_last_sample_s).filter(Number.isFinite);
      let timing = config.duration_s != null ? `${config.duration_s} s` : '';
      if (first.length && last.length) timing = `${Math.min(...first)}–${Math.max(...last)} s`;
      const waveform = config.kind === 'environment_to_sensory_current' || config.kind?.startsWith('environmental_')
        ? '環境依存' : typeof config.waveform === 'string' && config.waveform.includes('公式')
          ? '公式波形' : config.waveform === 'rectangular_step' ? '矩形step' : config.waveform || '';
      text('stimulus-title', stimulation.name || stimulation.id);
      $('stimulus-strength').value = strength;
      $('stimulus-targets').value = targetLabel;
      $('stimulus-timing').value = [timing, waveform].filter(Boolean).join(' · ') || '—';
      $('stimulus-config').hidden = false;
    };
  } catch (error) { console.error(error); }
}
async function loadAdditionalDemos() {
  try {
    const responses = await Promise.all([
      fetch('./data/demo-reversal-candidates.json?v=20261209-a'),
      fetch('./data/demo-reversal-candidates-scale100.json?v=20261209-a'),
      fetch('./data/demo-reversal-candidates-scale500.json?v=20261209-a'),
      fetch('./data/reversal-condition-modules.json?v=20261209-e'),
      fetch('./data/demo-salt-context-all-modules.json?v=20261209-d'),
    ]);
    if (responses.some(response => !response.ok)) throw new Error('追加結果を読み込めません');
    const [scale200, scale100, scale500, reversalConfig, saltDemo] = await Promise.all(responses.map(response => response.json()));
    const demoSets = [scale200, scale100, scale500];
    reversalConfigs = { ...reversalConfig };
    for (const demos of demoSets) {
      const profile = reversalConfigs[demos.runs[0]?.comparisonSet];
      for (const run of demos.runs) {
        const condition = profile?.conditions.find(item => run.id.endsWith(`_${item.condition_name}`));
        run.resultDirectory = profile?.resultDirectory;
        run.resultConditionDirectory = condition?.condition_name;
        run.stimulationIds = condition?.stimulationId ? [condition.stimulationId] : [];
      }
    }
    data.runs.push(...demoSets.flatMap(demos => demos.runs), ...saltDemo.runs);
    populateRunOptions();
    $('run-select').selectedIndex = 0;
    applyRunChooser(currentRun());
    dirty = true;
  } catch (error) { console.error(error); }
}
function initThree() {
  scene = new THREE.Scene(); scene.background = new THREE.Color(0x006895);
  camera = new THREE.PerspectiveCamera(43, 1, .1, 1000);
  try { renderer = new THREE.WebGLRenderer({ antialias: true, alpha: false }); renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); }
  catch { svgMode = true; renderer = new SVGRenderer(); renderer.setQuality('low'); renderer.setPrecision(2); }
  renderer.domElement.setAttribute('aria-label', svgMode ? 'Three.js 3D / SVG代替描画' : 'Three.js 3D / WebGL');
  renderer.outputColorSpace = THREE.SRGBColorSpace; renderer.setClearColor(0x006895); $('viewport').append(renderer.domElement);
  controls = new OrbitControls(camera, renderer.domElement); controls.enableDamping = true; controls.dampingFactor = .08; controls.minDistance = 3; controls.maxDistance = 240; controls.autoRotateSpeed = .45;
  scene.add(new THREE.HemisphereLight(0xbec8db, 0x526170, 2.1));
  if (svgMode) scene.add(new THREE.AmbientLight(0x879bb6, .65));
  const key = new THREE.DirectionalLight(0xc3cbd7, svgMode ? .6 : 2.2); key.position.set(-25, 35, 40); scene.add(key);
  const fill = new THREE.DirectionalLight(0x8294c5, svgMode ? .25 : 1); fill.position.set(30, 0, -10); scene.add(fill);
  const grid = new THREE.GridHelper(110, 22, 0x52657e, 0x52657e); grid.position.y = -32; grid.material.vertexColors = false; grid.material.color.setHex(0x52657e); grid.material.transparent = true; grid.material.opacity = .12; scene.add(grid);
  controls.addEventListener('change', () => positionLabel());
  const resize = () => { const r = $('stage').getBoundingClientRect(); renderer.setSize(r.width, r.height, false); camera.aspect = r.width / r.height; camera.updateProjectionMatrix(); dirty = true; };
  new ResizeObserver(resize).observe($('stage')); resize();
  const raycaster = new THREE.Raycaster(), pointer = new THREE.Vector2();
  function pick(e) {
    if (!cellMesh?.visible || view !== 'network') return -1;
    const r = renderer.domElement.getBoundingClientRect(); pointer.set((e.clientX - r.left) / r.width * 2 - 1, -(e.clientY - r.top) / r.height * 2 + 1);
    raycaster.setFromCamera(pointer, camera); const found = raycaster.intersectObject(cellMesh, true)[0];
    if (found) return found.instanceId ?? found.object.userData.cellIndex ?? -1;
    // Thin glyphs remain selectable within a small screen-space radius.
    let best = -1, distance = 10;
    data.cells.forEach((cell, i) => { const p = new THREE.Vector3(...cellPositions[i]).project(camera); if (p.z < -1 || p.z > 1) return; const d = Math.hypot((p.x - pointer.x) * r.width / 2, (p.y - pointer.y) * r.height / 2); if (d < distance) { best = i; distance = d; } });
    return best;
  }
  renderer.domElement.addEventListener('pointerdown', e => { pointerDown = [e.clientX, e.clientY]; });
  renderer.domElement.addEventListener('pointerup', e => { if (pointerDown && Math.hypot(e.clientX - pointerDown[0], e.clientY - pointerDown[1]) < 5) { const n = pick(e); if (n >= 0) selectCell(n); } pointerDown = null; });
  renderer.domElement.addEventListener('pointermove', e => { hover = pick(e); renderer.domElement.style.cursor = hover >= 0 ? 'pointer' : 'grab'; });
  renderer.domElement.addEventListener('webglcontextlost', e => { e.preventDefault(); playing = false; $('webgl-error').hidden = false; text('webgl-error', 'WebGLの描画が停止しました。ページを再読み込みしてください。'); });
}

function disposeObject(root) {
  if (!root) return;
  const geometries = new Set(), materials = new Set();
  root.traverse(o => { if (o.geometry) geometries.add(o.geometry); if (Array.isArray(o.material)) o.material.forEach(m => materials.add(m)); else if (o.material) materials.add(o.material); });
  geometries.forEach(g => g.dispose()); materials.forEach(m => m.dispose()); scene.remove(root);
}

function buildScene() {
  for (const object of [networkGroup, muscleGroup, bodyLine, anatomyGroup]) disposeObject(object);
  networkGroup = new THREE.Group(); scene.add(networkGroup);
  const shape = cellGlyphGeometry();
  if (svgMode || isCookNetwork()) {
    cellMesh = new THREE.Group();
    const geometries = new Map();
    data.cells.forEach((cell, i) => { if (isCookNetwork() && !geometries.has(cell.kind)) geometries.set(cell.kind,paperGlyph(cell.kind)); const mesh = new THREE.Mesh(isCookNetwork() ? geometries.get(cell.kind) : shape, new THREE.MeshBasicMaterial({ color: 0x9ba7ac })); mesh.userData.cellIndex = i; mesh.matrixAutoUpdate = false; cellMesh.add(mesh); });
    cellMesh.setMatrixAt = (i, matrix) => { cellMesh.children[i].matrix.copy(matrix); cellMesh.children[i].matrixWorldNeedsUpdate = true; };
    cellMesh.setColorAt = (i, value) => cellMesh.children[i].material.color.copy(value);
    cellMesh.instanceMatrix = {}; cellMesh.instanceColor = {};
  } else cellMesh = new THREE.InstancedMesh(shape, new THREE.MeshBasicMaterial(), data.cells.length);
  const transform = new THREE.Object3D();
  data.cells.forEach((cell, i) => { transform.position.set(...cellPositions[i]); transform.scale.setScalar(1); transform.updateMatrix(); cellMesh.setMatrixAt(i, transform.matrix); cellMesh.setColorAt(i, new THREE.Color(0x748fae)); });
  cellMesh.instanceMatrix.needsUpdate = true; networkGroup.add(cellMesh);
  const edgePositions = [], edgeColors = [], gapPositions = [], gapColors = []; edgePaths = new Map(); edgeFocusRanges = []; edgeFocusKey = ''; connectionSelection = -1;
  const maxEdgeWeight = Math.max(1, ...(data.edges || []).map(edge => edge.weight || 1));
  const edgeColor = weight => { const t = Math.log1p(Math.max(0, (weight || 1) - 1)) / Math.log1p(maxEdgeWeight - 1 || 1), shade = .43 + .57 * t; return [shade, shade, shade]; };
  (data.edges || []).forEach((edge, i) => {
    const points = edgeCurve(cellPositions[idIndex.get(edge.source)], cellPositions[idIndex.get(edge.target)], i, isCookNetwork() ? 3 : svgMode ? 7 : 16);
    const positions = curveSegments(points); edgePaths.set(edge.id, positions);
    const gap = edge.kind === 'gap', targetPositions = gap ? gapPositions : edgePositions, targetColors = gap ? gapColors : edgeColors, shade = edgeColor(edge.weight);
    const startVertex = targetColors.length / 3;
    targetPositions.push(...positions);
    for (let vertex = 0; vertex < positions.length / 3; vertex++) targetColors.push(...shade);
    edgeFocusRanges.push({ id: edge.id, gap, startVertex, vertexCount: positions.length / 3, source: idIndex.get(edge.source), target: idIndex.get(edge.target), shade });
  });
  function lines(positions, shade, opacity) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3)); const m = new THREE.LineBasicMaterial({ color: shade, transparent: true, opacity, depthWrite: false }); return new THREE.LineSegments(g, m); }
  function weightedLines(positions, colors, opacity, dashed = false) { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3)); g.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3)); const material = dashed ? new THREE.LineDashedMaterial({ color: 0xffffff, vertexColors: true, transparent: true, opacity, dashSize: .25, gapSize: .2, depthWrite: false }) : new THREE.LineBasicMaterial({ color: 0xffffff, vertexColors: true, transparent: true, opacity, depthWrite: false }); const mesh = new THREE.LineSegments(g, material); if (dashed) mesh.computeLineDistances(); return mesh; }
  edgeMesh = weightedLines(edgePositions, edgeColors, .34); gapMesh = weightedLines(gapPositions, gapColors, .42, true);
  edgeDimMesh = weightedLines([], [], .055); gapDimMesh = weightedLines([], [], .07, true); networkGroup.add(edgeMesh, gapMesh, edgeDimMesh, gapDimMesh);
  highlightMesh = lines([], 0xef963f, .85); highlightMesh.material.linewidth = 1.8; networkGroup.add(highlightMesh);
  const ticks = [];
  cellPositions.forEach(position => { const [x, y, z] = position; for (const dy of [-.65, -.25, .15]) ticks.push(x - .26, y + dy, z, x + .26, y + dy, z); });
  tickMesh = lines(isCookNetwork() ? [] : ticks, 0xaeb9be, .65); networkGroup.add(tickMesh);
  marker = new THREE.Mesh(new THREE.TorusGeometry(.7, .055, 8, 36), new THREE.MeshBasicMaterial({ color: 0xef963f })); networkGroup.add(marker);
  targetMarkers = new THREE.Group(); networkGroup.add(targetMarkers);
  molecules = new THREE.Group(); networkGroup.add(molecules);
  if (data.molecularDisplay) {
    const smallShape = svgMode ? new THREE.OctahedronGeometry(.13) : new THREE.SphereGeometry(.1, 7, 5), mat = new THREE.MeshBasicMaterial({ color: 0xadb8bd });
    for (const target of data.molecularDisplay.targets) {
      const origin = new THREE.Vector3(...cellPositions[idIndex.get(target)]);
      for (let k = 0; k < 55; k++) { const particle = new THREE.Mesh(smallShape, mat), a = k * 2.399, r = 1.5 + (k % 9) * .32; particle.position.copy(origin).add(new THREE.Vector3(Math.cos(a) * r, Math.sin(a) * r * .7, Math.sin(k * 1.7) * r)); molecules.add(particle); }
      // Receptor symbols are schematic attachments, not reconstructed membrane coordinates.
      for (let k = 0; k < 3; k++) { const receptor = new THREE.Mesh(new THREE.TorusGeometry(.16, .045, 5, 10, Math.PI * 1.5), mat); receptor.position.copy(origin).add(new THREE.Vector3((k - 1) * .4, .7, .2)); molecules.add(receptor); }
    }
  }
  moleculeStateParticles = []; releaseParticles = [];
  if (isCookNetwork() && idIndex.has('ASER')) {
    const geometry = svgMode ? new THREE.OctahedronGeometry(.13) : new THREE.SphereGeometry(.13, 8, 6);
    const material = new THREE.MeshBasicMaterial({ color: 0xc9e747, transparent: true, opacity: .94, depthWrite: false });
    const source = new THREE.Vector3(...cellPositions[idIndex.get('ASER')]);
    const stateKeys = ['context', 'dag', 'pkc', 'unc64'];
    const centers = [[-1.05,.65,.45],[-1.05,-.65,.45],[1.05,.65,.45],[1.05,-.65,.45]];
    stateKeys.forEach((key, group) => {
      for (let k = 0; k < 12; k++) {
        const angle = k * 2.399, radius = .16 + (k % 4) * .11;
        const particle = new THREE.Mesh(geometry, material);
        particle.position.copy(source).add(new THREE.Vector3(centers[group][0] + Math.cos(angle)*radius, centers[group][1] + Math.sin(angle)*radius, centers[group][2] + Math.sin(angle*1.7)*.12));
        particle.visible = false; particle.userData.stateKey = key; particle.userData.stateIndex = k; molecules.add(particle); moleculeStateParticles.push(particle);
      }
    });
    for (let k = 0; k < 54; k++) {
      const angle = k * 2.399, radius = .35 + (k % 6) * .16;
      const particle = new THREE.Mesh(geometry, material); particle.visible = false;
      particle.userData.phase = k / 54; particle.userData.angle = angle; particle.userData.radius = radius;
      particle.position.copy(source).add(new THREE.Vector3(Math.cos(angle) * radius, Math.sin(angle) * radius * .7, Math.sin(angle * 1.7) * .22));
      molecules.add(particle); releaseParticles.push(particle);
    }
  }
  stimulus = new THREE.Group(); networkGroup.add(stimulus);
  muscleGroup = new THREE.Group(); scene.add(muscleGroup);
  muscleLookup = new Map();
  (data.muscles || []).forEach((muscle, i) => { const m = new THREE.Mesh(isCookNetwork() ? new THREE.BoxGeometry(.65,.33,.15) : new THREE.OctahedronGeometry(.22),new THREE.MeshBasicMaterial({ color:0x9ba7ac })); if(muscle.position) m.position.set(...musclePositions.get(muscle.id)); else m.position.set(-25+i/Math.max(1,data.muscles.length-1)*50,-30,Math.sin(i*.28)*2);m.userData.muscleId=muscle.id;muscleLookup.set(muscle.id,m);muscleGroup.add(m); });
  nmjPaths = new Map(); const nmjVertices=[];
  (data.neuromuscularEdges || []).forEach((edge,i)=>{const source=cellPositions[idIndex.get(edge.source)],target=muscleLookup.get(edge.target)?.position;if(!target)return;const vertices=curveSegments(edgeCurve(source,target.toArray(),i,3));nmjPaths.set(edge.id,vertices);nmjVertices.push(...vertices);});
  nmjMesh=lines(nmjVertices,0xaab6bc,.1);networkGroup.add(nmjMesh);
  anatomyGroup=data.anatomy ? makeAnatomyGroup(data) : new THREE.Group();scene.add(anatomyGroup);
  bodyLine = new THREE.Line(new THREE.BufferGeometry(), new THREE.LineBasicMaterial({ color: 0xa9b3b7 })); scene.add(bodyLine);
  resetView(); updateModule();
}

function resetView() {
  if (!camera) return;
  if(isCookNetwork()){const points=[...(view==='network'?cellPositions.map(p=>new THREE.Vector3(...p)):[]),...data.anatomy.centerline.map(([x,y])=>new THREE.Vector3((x-820)/16,(680-y)/16,0))];const bounds=new THREE.Box3().setFromPoints(points),center=bounds.getCenter(new THREE.Vector3()),size=bounds.getSize(new THREE.Vector3());const stage=$('stage').getBoundingClientRect(),left=document.body.classList.contains('fullscreen-mode')?0:document.querySelector('.left').getBoundingClientRect().width,right=document.body.classList.contains('fullscreen-mode')||innerWidth<=760?0:document.querySelector('.right').getBoundingClientRect().width;const visibleWidth=innerWidth<=760?stage.width:Math.max(200,stage.width-left-right);const distance=Math.max(size.x/Math.max(visibleWidth/stage.height,.35),size.y,15)*1.6;controls.target.copy(center);camera.position.copy(center).add(new THREE.Vector3(view==='network'?distance*.22:0,view==='network'?distance*.08:0,distance));}
  else if (view === 'body') { camera.position.set(20, 23, 55); controls.target.set(0, 0, 0); }
  else {
    const bounds = new THREE.Box3().setFromPoints(cellPositions.map(p => new THREE.Vector3(...p))), center = bounds.getCenter(new THREE.Vector3()), size = bounds.getSize(new THREE.Vector3());
    const distance = Math.max(size.x / Math.max(camera.aspect, .35), size.y * 1.15, size.z, 12) * 1.45;
    controls.target.copy(center); camera.position.copy(center).add(new THREE.Vector3(distance * .34, distance * .12, distance));
  }
  controls.update(); dirty = true;
}

function selectCell(i) { selected = i; $('cell-search').value = data.cells[i].id; $('neuron-select').value = data.cells[i].id; dirty = true; }
function updateModule() {
  const mod = currentModule(); moduleTargets = mod ? mod.targets.map(id => idIndex.get(id)) : [];
  text('provenance', mod?.provenance || (data.provenance ? `${data.provenance.citation}。SI4・SI5（2020年7月修正版）／Fig.1。配置は図上座標、運動は未記録。` : '根拠・実装箇所：未記録'));
  stimulus.clear();
  targetMarkers.clear();
  for (const n of moduleTargets) {
    const point = new THREE.Vector3(...cellPositions[n]);
    const ring = new THREE.Mesh(new THREE.TorusGeometry(.8, .04, 6, 32), new THREE.MeshBasicMaterial({ color: 0xef963f })); ring.position.copy(point); ring.userData.target = n; targetMarkers.add(ring);
  }
  dirty = true;
}

function install(next) {
  data = next; bodyPan = { x: 0, y: 0 }; bodyView='result'; for (const id of ['structure','goal']) { $(id).classList.remove('active'); $(id).setAttribute('aria-pressed','false'); } $('result').classList.add('active'); $('result').setAttribute('aria-pressed','true'); selected = 0; time = next.runs[0].times[0]; playing = false; text('play', '▶ 再生');
  cellPositions = data.cells.map(cell => schematicDepthPosition(cell, isCookNetwork()));
  musclePositions = new Map((data.muscles || []).filter(m => m.position).map(m => [m.id, schematicDepthPosition(m, isCookNetwork())]));
  idIndex = new Map(data.cells.map((c, i) => [c.id, i])); neighbors = new Map(data.cells.map((c, i) => [i, new Set([i])]));
  for (const edge of data.edges || []) { const a = idIndex.get(edge.source), b = idIndex.get(edge.target); if (a != null && b != null) { neighbors.get(a).add(b); neighbors.get(b).add(a); } }
  selected=idIndex.get('ASHL')??0;
  populateRunOptions();
  $('neuron-select').replaceChildren(...data.cells.map(c => new Option(c.id, c.id))); $('neuron-select').value = data.cells[selected].id;
  $('cell-list').replaceChildren(...data.cells.map(c => new Option(c.id, c.id)));
  text('model-label', `${data.networkReference || (data.paperReference ? 'COOK 2019' : 'C. ELEGANS')} / ${data.cells.length}`); text('data-badge', data.paperReference?'STRUCTURE':'RECORDING');
  text('data-note', data.paperReference?'Fig.1 基準 / 奥行きは表示用 / 活動・運動は未記録':data.recordedCellCount ? `応答 ${data.recordedCellCount}細胞 / 身体記録` : '保存結果の再生');
  text('layout-tag', `${data.layoutKind === 'anatomical' ? '解剖学的配置' : data.layoutKind === 'mixed' ? '混合配置' : '模式配置'}${isCookNetwork() ? '・模式奥行き' : ''} / ${svgMode ? '3D・SVG' : '3D・WebGL'}`);
  text('molecule-note', data.molecularDisplay ? '分子位置は模式' : '分子：未記録');
  text('run-kind', data.title || '保存系列の再生');
  $('goal').disabled=!data.runs.some(r=>r.body);text('result',data.paperReference?'構造':'結果');
  $('structure').disabled = !data.anatomy; view = 'network'; updateViewButtons();
  buildScene(); setRunRange(); setStatus(data.paperReference?'COOK 2019 / SI4・SI5':'RECORDING LOADED');
}

function updateViewButtons() { for (const [id, value] of [['view-network', 'network'], ['view-body', 'body']]) { $(id).classList.toggle('active', view === value); $(id).setAttribute('aria-pressed', String(view === value)); } }
function setBodyView(next) { bodyView = next; for (const id of ['structure', 'goal', 'result']) { const active = id === next; $(id).classList.toggle('active', active); $(id).setAttribute('aria-pressed', String(active)); } dirty = true; }
function unit(key) { return data.units[key] || '単位未記録'; }
function formatValue(value, key) { return value == null ? '未記録' : `${value.toFixed(2)} ${unit(key)}`; }
function controllerLabel(run) { const state = run.controller?.state; return state === 'used' ? `制御器：使用 / ${run.controller.name || '名称未記録'}` : state === 'unused' ? '制御器：未使用' : '制御器：未記録'; }

function environmentalStimuli(run) {
  return stimulationIdsForRun(run).map(id => stimulationRecords.get(id)?.data).filter(record =>
    record && (record.kind === 'environment_to_sensory_current' || record.kind?.startsWith('environmental_')));
}
function drawEnvironmentalField(ctx, run, centerX, centerY, scale, canvasWidth, canvasHeight, panX = 0, panY = 0) {
  if (bodyView !== 'result') return;
  const records = environmentalStimuli(run);
  if (!records.length) return;
  const field = records[0].field || {}, normal = field.normal || [-1, 0];
  const boundaries = run.field?.boundaries || field.boundaries || [{ normal, boundary: Number(field.boundary_native) || 0, width: Number(field.width_native) || 2 }];
  const columns = 52, rows = 26;
  // Map the whole visible panel back into native coordinates, then evaluate the field everywhere.
  const cellWidth = canvasWidth / columns, cellHeight = canvasHeight / rows;
  for (let column = 0; column < columns; column++) for (let row = 0; row < rows; row++) {
    const pixelX = (column + .5) * cellWidth, pixelY = (row + .5) * cellHeight;
    const x = centerX + (pixelX - canvasWidth / 2 - panX) / scale;
    const y = centerY + (canvasHeight / 2 + panY - pixelY) / scale;
    const q = Math.max(...boundaries.map(item => {
      const n = item.normal || normal, width = Number(item.width) || Number(field.width_native) || 2;
      const boundary = Number(item.boundary) || 0;
      const signedDistance = (n[0] * x + n[1] * y - boundary) / width;
      const spatialQ = 1 / (1 + Math.exp(THREE.MathUtils.clamp(-signedDistance, -30, 30)));
      const schedule = item.schedule || run.field?.schedule || [];
      return THREE.MathUtils.clamp(.5 + scheduleScaleAt(schedule, time) * (spatialQ - .5), 0, 1);
    }));
    ctx.fillStyle = `rgba(231, 218, 72, ${.04 + .76 * q})`;
    ctx.fillRect(column * cellWidth, row * cellHeight, cellWidth + .5, cellHeight + .5);
  }
}
function drawBodyStimulus(ctx, run, frame, project) {
  if (bodyView !== 'result' || frame < 0) return;
  const records = stimulationIdsForRun(run).map(id => stimulationRecords.get(id)?.data).filter(Boolean);
  const directTargets = records.filter(record => !(record.kind === 'environment_to_sensory_current' || record.kind?.startsWith('environmental_'))).flatMap(record => record.targets || []);
  const nuclei = new Map((data.anatomy?.nuclei || []).map(item => [item.id, item]));
  const body = run.body?.[frame];
  if (!body) return;
  for (const target of directTargets) {
    if (Number.isFinite(target.nonzero_first_sample_s) && time < target.nonzero_first_sample_s) continue;
    if (Number.isFinite(target.nonzero_last_sample_s) && time > target.nonzero_last_sample_s) continue;
    const fraction = nuclei.get(target.cell)?.bodyFraction;
    if (!Number.isFinite(fraction)) continue;
    const position = (1 - fraction) * (body.length - 1), lo = Math.floor(position), hi = Math.min(body.length - 1, lo + 1), t = position - lo;
    const point = [body[lo][0] * (1 - t) + body[hi][0] * t, body[lo][1] * (1 - t) + body[hi][1] * t];
    const [x, y] = project(point);
    ctx.fillStyle = 'rgba(231, 218, 72, .48)';
    ctx.beginPath(); ctx.arc(x, y, 9, 0, Math.PI * 2); ctx.fill();
  }
}

function renderData() {
  const run = currentRun(), frame = indexFor(run), mod = currentModule();
  text('run-kind', run.label || data.title || '保存系列の再生');
  text('data-note', '');
  $('time').title = frame >= 0 ? `表示に使った記録時刻: ${run.times[frame].toFixed(4)} s` : '記録範囲外';
  text('input-label', '入力'); text('effect-label', '作用量');
  const selectedNeighbors = neighbors.get(selected), focused = $('focus-only').checked;
  const transform = new THREE.Object3D();
  for (let i = 0; i < data.cells.length; i++) {
    const val = valueAt(run, 'response', frame, i);
    const replay = Boolean(data.recordedCellCount);
    const active = val != null && val > 1e-4;
    color.setHex(replay && active ? 0xef963f : 0x9ba7ac);
    if (focused && !active && !selectedNeighbors.has(i) && !moduleTargets.includes(i)) color.lerp(new THREE.Color(0x006895), .88);
    cellMesh.setColorAt(i, color); transform.position.set(...cellPositions[i]); transform.scale.setScalar(replay ? active || (!playing && i === selected) ? 1.34 : 1 : i === selected ? 1.34 : 1); transform.updateMatrix(); cellMesh.setMatrixAt(i, transform.matrix);
  }
  cellMesh.instanceColor.needsUpdate = true; cellMesh.instanceMatrix.needsUpdate = true;
  cellMesh.visible = tickMesh.visible = $('cells').checked; networkGroup.visible = view === 'network';
  edgeMesh.visible = gapMesh.visible = $('edges').checked;
  const focusKey = `${focused}:${selected}`;
  if (edgeFocusKey !== focusKey) {
    const positions = { chemical: [], gap: [] }, colors = { chemical: [], gap: [] };
    const dimPositions = { chemical: [], gap: [] }, dimColors = { chemical: [], gap: [] };
    for (const edge of edgeFocusRanges) {
      const involved = !focused || selectedNeighbors.has(edge.source) || selectedNeighbors.has(edge.target);
      const kind = edge.gap ? 'gap' : 'chemical', targetPositions = involved ? positions[kind] : dimPositions[kind], targetColors = involved ? colors[kind] : dimColors[kind];
      targetPositions.push(...edgePaths.get(edge.id));
      for (let i = 0; i < edge.vertexCount; i++) targetColors.push(...edge.shade);
    }
    replaceWeightedGeometry(edgeMesh, positions.chemical, colors.chemical);
    replaceWeightedGeometry(gapMesh, positions.gap, colors.gap, true);
    replaceWeightedGeometry(edgeDimMesh, dimPositions.chemical, dimColors.chemical);
    replaceWeightedGeometry(gapDimMesh, dimPositions.gap, dimColors.gap, true);
    edgeFocusKey = focusKey;
  }
  edgeMesh.material.opacity = focused ? .34 : .055;
  gapMesh.material.opacity = focused ? .42 : .07;
  edgeDimMesh.visible = gapDimMesh.visible = $('edges').checked && focused;
  const replay = Boolean(data.recordedCellCount);
  const activeCells = new Set();
  if (replay) for (let i = 0; i < data.cells.length; i++) {
    const response = valueAt(run, 'response', frame, i);
    if (response != null && response > 1e-4) activeCells.add(data.cells[i].id);
  }
  const highlightedCells = new Set(activeCells);
  if (replay && !playing) highlightedCells.add(data.cells[selected].id);
  const activeKey = replay ? `active:${[...activeCells].sort().join(',')}|selected:${playing ? '-' : selected}` : `selected:${selected}`;
  if (connectionSelection !== activeKey) {
    const highlights = [];
    for (const edge of data.edges || []) {
      const selectedEdge = edge.source === data.cells[selected].id || edge.target === data.cells[selected].id;
      const activeEdge = activeCells.has(edge.source) && activeCells.has(edge.target);
      const show = replay ? activeEdge || (!playing && selectedEdge) : selectedEdge;
      if (show) highlights.push(...edgePaths.get(edge.id));
    }
    highlightMesh.geometry.dispose(); highlightMesh.geometry = new THREE.BufferGeometry(); highlightMesh.geometry.setAttribute('position', new THREE.Float32BufferAttribute(highlights, 3)); connectionSelection = activeKey;
  }
  highlightMesh.visible = $('edges').checked && (!replay || activeCells.size > 0 || !playing);
  marker.position.set(...cellPositions[selected]); marker.scale.setScalar(1.2); marker.visible = $('cells').checked && (!replay || !playing);
  targetMarkers.visible = $('cells').checked;
  targetMarkers.children.forEach(ring => { const v = valueAt(run, 'inputs', frame, ring.userData.target); ring.visible = v != null && Math.abs(v) > 1e-6; });
  molecules.visible = $('molecules').checked && (Boolean(data.molecularDisplay) || Boolean(run.saltContext));
  stimulus.visible = $('stimuli').checked;
  // Muscle activity is shown in its dedicated panel; keep the circuit view
  // focused on neurons and neuron-to-neuron connections.
  muscleGroup.visible = false;
  nmjMesh.visible = false;
  const connectedMuscles=new Set((data.neuromuscularEdges||[]).filter(e=>e.source===data.cells[selected].id).map(e=>e.target));
  muscleGroup.children.forEach((m, i) => { const v = valueAt(run, 'muscles', frame, i); rampColor(v, 0, 1, color); m.material.color.copy(color);if(connectedMuscles.has(m.userData.muscleId))m.material.color.setHex(0xef963f); });
  anatomyGroup.visible=!!data.anatomy&&isCookNetwork();
  const nuclei=anatomyGroup.getObjectByName('nuclei');if(nuclei)nuclei.visible=$('cells').checked;
  nuclei?.children.forEach(n=>{const lit=replay?highlightedCells.has(n.userData.cellId):n.userData.cellId===data.cells[selected].id;n.material.color.setHex(lit?0xef963f:0xadb3b5);n.scale.setScalar(lit?2.2:1);});
  text('selected-nmj',isCookNetwork()?`${connectedMuscles.size} 筋（構造）`:'未記録');
  const body = frame >= 0 ? run.body?.[frame] : null; bodyLine.visible = view === 'body' && !!body;
  if (body) { const cx = body.reduce((s, p) => s + p[0], 0) / body.length, cy = body.reduce((s, p) => s + p[1], 0) / body.length; const g = new THREE.BufferGeometry().setFromPoints(body.map(p => new THREE.Vector3((p[0] - cx) * 25, (p[1] - cy) * 25, (p[2] || 0) * 25))); bodyLine.geometry.dispose(); bodyLine.geometry = g; }
  text('selected-name', data.cells[selected].id); text('selected-kind', data.cells[selected].kind || '未記録');
  text('selected-v', formatValue(valueAt(run, 'voltage', frame), 'voltage'));
  text('selected-input', formatValue(valueAt(run, 'inputs', frame), 'inputs'));
  const targetIndex = mod?.targets.indexOf(data.cells[selected].id), effect = targetIndex >= 0 && frame >= 0 ? run.effects?.[mod.id]?.[frame]?.[targetIndex] ?? null : null;
  text('selected-effect', effect == null ? '未記録' : `${effect.toFixed(2)} ${mod.unit || '単位未記録'}`);
  text('selected-module', !mod?'作用機構：未記録':mod.targets.includes(data.cells[selected].id) ? `${mod.id} / 作用先` : '選択機構の対象外');
  text('controller', controllerLabel(run));
  text('time', time.toFixed(2).padStart(5, '0')); text('duration', `/ ${limit[1].toFixed(2)}`); $('timeline').value = time;
  text('frame-info', `${frame + 1} / ${run.times.length}`);
  const maxEdgeWeight = Math.max(1, ...(data.edges || []).map(edge => edge.weight || 1));
  text('legend-title', '重み');
  $('scale').hidden = false; $('scale-min').hidden = $('scale-max').hidden = false;
  text('scale-min', '1'); text('scale-max', String(maxEdgeWeight));
  text('body-status', frame < 0 ? '記録範囲外' : run.evaluation || '未判定');
  drawBody(replay ? highlightedCells : null); drawTrajectoryCompare(); drawExperienceTrace(); drawTraces(); drawMolecularStates(run, frame); drawMuscles(); positionLabel();
}

function positionLabel() {
  if (!camera || !data || !marker) return;
  marker.quaternion.copy(camera.quaternion);
  targetMarkers.children.forEach(ring => ring.quaternion.copy(camera.quaternion));
  const p = new THREE.Vector3(...cellPositions[selected]).project(camera), r = $('stage').getBoundingClientRect();
  const label = $('node-label'); label.style.display = view === 'network' && $('cells').checked && p.z > -1 && p.z < 1 && Math.abs(p.x) < .92 && Math.abs(p.y) < .92 ? 'block' : 'none';
  label.style.left = `${(p.x + 1) * .5 * r.width + 15}px`; label.style.top = `${(-p.y + 1) * .5 * r.height - 11}px`; label.textContent = data.cells[selected].id;
}

function canvasContext(id) {
  const canvas = $(id), r = canvas.getBoundingClientRect(), scale = Math.min(devicePixelRatio, 2);
  const w = Math.max(1, Math.round(r.width * scale)), h = Math.max(1, Math.round(r.height * scale)); if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
  const ctx = canvas.getContext('2d'); ctx.setTransform(scale, 0, 0, scale, 0, 0); ctx.clearRect(0, 0, r.width, r.height); ctx.font = '11px ui-monospace, monospace'; return [ctx, r.width, r.height];
}
function missing(ctx, w, h, message = '未記録') { ctx.fillStyle = '#afbdc2'; ctx.textAlign = 'center'; ctx.fillText(message, w / 2, h / 2); ctx.textAlign = 'left'; }
function drawTrajectoryCompare() {
  const run = currentRun(), runs = compareRunsFor(run).filter(item => item.body?.length && item.saltContext?.nacl_mM);
  const section = $('trajectory-compare-section'), host = $('trajectory-compare-grid');
  section.hidden = runs.length < 2 || bodyView !== 'result';
  if (runs.length < 2) { trajectorySignature = ''; host.replaceChildren(); return; }
  const signature = runs.map(item => item.id).join('|');
  if (signature !== trajectorySignature) {
    trajectorySignature = signature;
    host.replaceChildren(...runs.map((item, i) => {
      const card = document.createElement('div'); card.className = 'trajectory-compare-card';
      const label = document.createElement('span'); label.textContent = item.label || item.id; label.title = item.label || item.id;
      const canvas = document.createElement('canvas'); canvas.id = `trajectory-compare-${i}`; canvas.setAttribute('aria-label', `${item.label || item.id}の軌跡`);
      card.append(label, canvas); return card;
    }));
  }
  let min = Infinity, max = -Infinity;
  for (const item of runs) {
    for (const value of item.saltContext.nacl_mM || []) {
      if (!Number.isFinite(value)) continue;
      if (value < min) min = value;
      if (value > max) max = value;
    }
  }
  if (!Number.isFinite(min)) {
    text('trajectory-conc-min', '未記録'); text('trajectory-conc-max', '未記録');
    runs.forEach((_, i) => { const [ctx, w, h] = canvasContext(`trajectory-compare-${i}`); missing(ctx, w, h, '濃度：未記録'); });
    return;
  }
  const span = max - min || 1;
  // Use one shared, data-driven viewport so every condition stays in-frame
  // and remains directly comparable. The old fixed [-30, 30] range clipped
  // runs whose coordinates extended beyond that assumed field.
  const headPoints = runs.flatMap(item => (item.body || []).map(frame => frame?.at(-1) || null))
    .filter(point => point && Number.isFinite(point[0]) && Number.isFinite(point[1]));
  if (!headPoints.length) {
    runs.forEach((_, i) => { const [ctx, w, h] = canvasContext(`trajectory-compare-${i}`); missing(ctx, w, h, '軌跡：未記録'); });
    return;
  }
  const bounds = headPoints.reduce((b, p) => ({ minX: Math.min(b.minX, p[0]), maxX: Math.max(b.maxX, p[0]), minY: Math.min(b.minY, p[1]), maxY: Math.max(b.maxY, p[1]) }),
    { minX: Infinity, maxX: -Infinity, minY: Infinity, maxY: -Infinity });
  const rangeX = Math.max(bounds.maxX - bounds.minX, .2), rangeY = Math.max(bounds.maxY - bounds.minY, .2);
  const centerX = (bounds.minX + bounds.maxX) / 2, centerY = (bounds.minY + bounds.maxY) / 2;
  text('trajectory-conc-min', `${min.toPrecision(3)} mM`); text('trajectory-conc-max', `${max.toPrecision(3)} mM`);
  runs.forEach((item, i) => {
    const [ctx, w, h] = canvasContext(`trajectory-compare-${i}`);
    const pad = 8, scale = Math.min((w - 2 * pad) / rangeX, (h - 2 * pad) / rangeY) * .92;
    const px = x => w / 2 + (x - centerX) * scale, py = y => h / 2 - (y - centerY) * scale;
    ctx.strokeStyle = '#7d858c66'; ctx.lineWidth = .5; ctx.strokeRect(4, 4, w - 8, h - 8);
    for (let j = 1; j < 4; j++) { const x = 4 + (w - 8) * j / 4; ctx.beginPath(); ctx.moveTo(x, 4); ctx.lineTo(x, h - 4); ctx.stroke(); }
    const points = item.body.map(frame => frame?.at(-1) || null), salt = item.saltContext.nacl_mM;
    for (let j = 1; j < points.length; j += 4) {
      const next = Math.min(j + 4, points.length - 1);
      const a = points[j - 1], b = points[next]; if (!a || !b || !Number.isFinite(salt[j])) continue;
      const level = Math.max(0, Math.min(1, (salt[j] - min) / span));
      ctx.strokeStyle = `rgba(231,218,72,${0.18 + 0.78 * level})`; ctx.lineWidth = 1.35;
      ctx.beginPath(); ctx.moveTo(px(a[0]), py(a[1])); ctx.lineTo(px(b[0]), py(b[1])); ctx.stroke();
    }
    const frame = indexFor(item), head = frame >= 0 ? points[frame] : null;
    if (head) { ctx.fillStyle = '#ee963f'; ctx.beginPath(); ctx.arc(px(head[0]), py(head[1]), 2.5, 0, Math.PI * 2); ctx.fill(); }
  });
}

function drawBody(highlightedCells = null) {
  const [ctx, w, h] = canvasContext('body-canvas');
  $('body-q-label').hidden = !currentRun().bodyQ || bodyView !== 'result';
  if(data.paperReference){drawPaperBody(ctx,w,h,data,data.cells[selected].id,highlightedCells);return;}
  if(bodyView==='structure'&&data.anatomy){drawPaperBody(ctx,w,h,data,data.cells[selected].id,highlightedCells);return;}
  const run = currentRun(), fi = indexFor(run);
  const shown = [[run, '#ee963f', []]];
  const current = fi >= 0 ? run.body?.[fi] : null;
  if (!current) { missing(ctx, w, h, fi < 0 ? '記録範囲外' : '身体：未記録'); return; }
  const all = [];
  shown.forEach(([r]) => { for (let i = 0; i < r.times.length; i += 8) for (const p of r.body?.[i] || []) all.push(p); });
  const source = data.field?.source; if (source && $('field').checked) all.push(source);
  if (!all.length) { missing(ctx, w, h); return; }
  const xs = all.map(p => p[0]), ys = all.map(p => p[1]); const minX = Math.min(...xs), maxX = Math.max(...xs), minY = Math.min(...ys), maxY = Math.max(...ys);
  const worldField = Boolean(run.field?.boundaries?.length);
  const scale = worldField ? Math.min((w - 24) / 60, (h - 24) / 60) : Math.min((w - 32) / Math.max(maxX - minX, .2), (h - 30) / Math.max(maxY - minY, .2));
  const centerX = worldField ? 0 : (minX + maxX) / 2, centerY = worldField ? 0 : (minY + maxY) / 2; const proj = p => [w / 2 + (p[0] - centerX) * scale + bodyPan.x, h / 2 - (p[1] - centerY) * scale + bodyPan.y];
  drawEnvironmentalField(ctx, run, centerX, centerY, scale, w, h, bodyPan.x, bodyPan.y);
  ctx.strokeStyle = '#748395'; ctx.lineWidth = .5; for (let x = 12; x < w; x += 25) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, h); ctx.stroke(); } for (let y = 10; y < h; y += 25) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(w, y); ctx.stroke(); }
  if (source && $('field').checked) { const [x, y] = proj(source); ctx.strokeStyle = '#586f7d'; for (const radius of [18, 35, 52]) { ctx.beginPath(); ctx.arc(x, y, radius, 0, Math.PI * 2); ctx.stroke(); } ctx.fillStyle = '#ef963f'; ctx.beginPath(); ctx.arc(x, y, 3, 0, Math.PI * 2); ctx.fill(); }
  shown.forEach(([r, shade, dash]) => {
    const i = indexFor(r), frame = i >= 0 ? r.body?.[i] : null; if (!frame) return;
    drawBodyStimulus(ctx, r, i, proj);
    ctx.strokeStyle = shade; ctx.setLineDash(dash); ctx.lineWidth = 1; ctx.beginPath(); let started = false;
    for (let k = 0; k <= i; k++) { const p = r.body?.[k]?.at(-1); if (!p) { started = false; continue; } const [x, y] = proj(p); if (started) ctx.lineTo(x, y); else ctx.moveTo(x, y); started = true; } ctx.stroke();
    if (bodyView !== 'goal') { ctx.lineWidth = 4; ctx.lineCap = 'round'; ctx.beginPath(); frame.forEach((p, j) => { const [x, y] = proj(p); if (j) ctx.lineTo(x, y); else ctx.moveTo(x, y); }); ctx.stroke(); const [x, y] = proj(frame.at(-1)); ctx.fillStyle = '#ef963f'; ctx.beginPath(); ctx.arc(x, y, 3, 0, Math.PI * 2); ctx.fill(); }
    const q = r.bodyQ?.[i];
    if (q && bodyView !== 'goal') q.forEach((value, j) => { const [x, y] = proj(frame[j]); ctx.fillStyle = `rgba(255,255,255,${.12 + .83 * Math.max(0, Math.min(1, value || 0))})`; ctx.beginPath(); ctx.arc(x, y, 2.1, 0, Math.PI * 2); ctx.fill(); });
    if (bodyView === 'goal' && data.anatomy?.nuclei?.length) {
      const range = data.responseRange || data.voltageRange || [-70, -20];
      for (const nucleus of data.anatomy.nuclei) {
        if (nucleus.bodyFraction == null) continue;
        const p = (1 - nucleus.bodyFraction) * (frame.length - 1), lo = Math.floor(p), hi = Math.min(frame.length - 1, lo + 1), t = p - lo;
        const point = [frame[lo][0] * (1 - t) + frame[hi][0] * t, frame[lo][1] * (1 - t) + frame[hi][1] * t];
        const ci = idIndex.get(nucleus.id), response = ci == null ? null : valueAt(r, 'response', i, ci);
        rampColor(response, range[0], range[1], color); ctx.fillStyle = `#${color.getHexString()}`;
        const active = highlightedCells ? highlightedCells.has(nucleus.id) : response != null && response > 1e-4;
        if (active) ctx.fillStyle = '#ef963f';
        const [x, y] = proj(point); ctx.beginPath(); ctx.arc(x, y, active ? 2.5 : 1.8, 0, Math.PI * 2); ctx.fill();
      }
    }
  }); ctx.setLineDash([]);
}

function drawSaltComparison(canvasId, rows, runs, xMin, xMax, bands = null, timesFor = item => item.times, currentTime = time) {
  const [ctx, w, h] = canvasContext(canvasId), left = 55, top = bands ? 34 : 19, bottom = 12, rowHeight = (h - top - bottom) / rows.length;
  ctx.textAlign = 'left';
  if (bands && xMax > 0) {
    const xFor = value => left + (w - left - 2) * value / xMax;
    const expEnd = bands.experience?.[1] || 0, transferEnd = bands.transfer?.[1] || expEnd;
    ctx.fillStyle = '#ee963f1c'; ctx.fillRect(left, top, Math.max(0, xFor(expEnd) - left), h - top - bottom);
    ctx.fillStyle = '#b9cf5818'; ctx.fillRect(xFor(expEnd), top, Math.max(0, xFor(transferEnd) - xFor(expEnd)), h - top - bottom);
    const phaseLabelY = top - 6;
    ctx.fillStyle = '#b2bec3'; ctx.fillText('経験', left + 3, phaseLabelY);
    ctx.fillText('移送', xFor(expEnd) + 3, phaseLabelY);
    ctx.fillText('試験 →', Math.min(w - 45, xFor(transferEnd) + 3), phaseLabelY);
    const scheduledRun = currentRun().saltContext?.schedule?.length ? currentRun() : runs.find(item => item.saltContext?.schedule?.length);
    for (const segment of scheduledRun?.saltContext.schedule || []) {
      ctx.fillStyle = segment.food_present ? '#e7da4870' : '#7d858c70';
      ctx.fillRect(xFor(segment.start_s), top - 3, Math.max(1, xFor(segment.stop_s) - xFor(segment.start_s)), 2);
    }
  }
  rows.forEach(([label, seriesFor], row) => {
    const y0 = top + row * rowHeight, rh = rowHeight;
    const arrays = runs.map(seriesFor);
    let min = Infinity, max = -Infinity;
    for (const values of arrays) {
      for (const value of values || []) {
        if (!Number.isFinite(value)) continue;
        if (value < min) min = value;
        if (value > max) max = value;
      }
    }
    if (!Number.isFinite(min)) {
      ctx.strokeStyle = '#7d858c'; ctx.lineWidth = .5; ctx.beginPath(); ctx.moveTo(left, y0 + rh - 2); ctx.lineTo(w, y0 + rh - 2); ctx.stroke();
      ctx.fillStyle = '#b2bec3'; ctx.fillText(label, left + 2, y0 + 11); ctx.fillStyle = '#8c9ba0'; ctx.fillText('未記録', left + 82, y0 + 11); return;
    }
    const range = max - min || Math.max(Math.abs(max) * .05, 1);
    ctx.strokeStyle = '#7d858c'; ctx.lineWidth = .5; ctx.beginPath(); ctx.moveTo(left, y0 + rh - 2); ctx.lineTo(w, y0 + rh - 2); ctx.stroke();
    ctx.fillStyle = '#8c9ba0'; ctx.font = '8px ui-monospace,monospace';
    ctx.fillText(max.toPrecision(3), 0, y0 + 19); ctx.fillText(min.toPrecision(3), 0, y0 + rh - 3);
    ctx.fillStyle = '#b2bec3'; ctx.font = '9px ui-monospace,monospace'; ctx.fillText(label, left + 2, y0 + 10, 66);
    const baseline = runs.find(item => item.id === currentRun().comparisonBaselineId) || runs[0];
    const indexAt = item => { const times = timesFor(item); let i = 0; while (i + 1 < times.length && times[i + 1] <= currentTime) i++; return currentTime < times[0] ? -1 : i; };
    const currentIndex = indexAt(currentRun()), baselineIndex = indexAt(baseline);
    const currentValues = seriesFor(currentRun()), baselineValues = seriesFor(baseline);
    const cv = currentIndex >= 0 ? currentValues?.[currentIndex] : null, bv = baselineIndex >= 0 ? baselineValues?.[baselineIndex] : null;
    if (Number.isFinite(cv) && Number.isFinite(bv) && currentRun().id !== baseline.id) {
      const delta = cv - bv; ctx.fillStyle = '#b2bec3'; ctx.font = '8px ui-monospace,monospace';
      ctx.fillText(`Δ${delta >= 0 ? '+' : ''}${delta.toPrecision(2)}`, left + 72, y0 + 10);
    }
    runs.forEach((run, runIndex) => {
      const values = arrays[runIndex]; if (!values?.length) return;
      ctx.strokeStyle = compareColors[runIndex % compareColors.length]; ctx.lineWidth = run.id === currentRun().id ? 1.4 : 1;
      ctx.beginPath(); let active = false;
      timesFor(run).forEach((t, i) => {
        const value = values[i];
        if (!Number.isFinite(value) || t < xMin || t > xMax) { active = false; return; }
        const x = left + (w - left - 2) * (t - xMin) / (xMax - xMin || 1);
        const y = y0 + rh - 3 - (value - min) / range * Math.max(1, rh - 21);
        if (active) ctx.lineTo(x, y); else ctx.moveTo(x, y); active = true;
      }); ctx.stroke();
    });
  });
  if (currentTime >= xMin && currentTime <= xMax) {
    const cx = left + (w - left - 2) * (currentTime - xMin) / (xMax - xMin || 1);
    ctx.strokeStyle = '#ab5029'; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(cx, top); ctx.lineTo(cx, h - bottom); ctx.stroke();
  }
  ctx.fillStyle = '#8c9ba0'; ctx.font = '8px ui-monospace,monospace'; ctx.fillText(`${xMin}s`, left, h - 2);
  ctx.textAlign = 'right'; ctx.fillText(`${xMax}s`, w, h - 2); ctx.textAlign = 'left';
}
function drawExperienceTrace() {
  const run = currentRun(), runs = compareRunsFor(run).filter(item => item.saltContext?.experienceTrace);
  const canvas = $('experience-canvas'); canvas.hidden = !runs.length;
  if (!runs.length) return;
  const trace = run.saltContext?.experienceTrace || runs[0].saltContext.experienceTrace;
  const total = Math.max(1, ...runs.map(item => item.saltContext.experienceTrace.time_s.at(-1) || 0));
  const phases = run.saltContext?.phaseIntervals || runs[0].saltContext.phaseIntervals;
  const rows = [
    ['経験NaCl mM', r => r.saltContext.experienceTrace.nacl_mM],
    ['経験状態', r => r.saltContext.experienceTrace.context], ['DAG', r => r.saltContext.experienceTrace.dag],
    ['PKC-1', r => r.saltContext.experienceTrace.pkc], ['UNC-64', r => r.saltContext.experienceTrace.unc64],
    ['放出 proxy', r => r.saltContext.experienceTrace.release],
  ];
  drawSaltComparison('experience-canvas', rows, runs, 0, total, phases,
    item => item.saltContext.experienceTrace.time_s, total);
}
function drawTraces() {
  const run = currentRun(), rich = Boolean(run.qHead || run.saltContext), canvas = $('trace-canvas'), section = canvas.closest('.trace-section');
  section.classList.toggle('rich-traces', rich);
  drawTraceLegend();
  const cellId = data.cells[selected].id, cell = run.cellSignals?.[cellId] || {};
  if (run.saltContext) {
    const runs = compareRunsFor(run);
    const rows = [
      ['静的入力 最大|pA|', r => r.staticInputMaxPA], ['環境入力 最大|pA|', r => r.sensoryInputMaxPA],
      ['NaCl mM', r => r.saltContext?.nacl_mM], ['経験状態', r => r.saltContext?.context],
      ['DAG', r => r.saltContext?.dag], ['PKC-1', r => r.saltContext?.pkc], ['UNC-64', r => r.saltContext?.unc64],
      ['ASER放出', r => r.saltContext?.release], ['AIB pA', r => r.saltContext?.aibCurrent_pA],
      ['AIY pA', r => r.saltContext?.aiyCurrent_pA], ['SMBD pA', r => r.saltContext?.smbdCurrent_pA],
      [`V ${cellId}`, r => r.cellSignals?.[cellId]?.voltage], [`Vth ${cellId}`, r => r.cellSignals?.[cellId]?.vth],
      [`V−Vth ${cellId}`, r => r.cellSignals?.[cellId]?.response], [`gate ${cellId}`, r => r.cellSignals?.[cellId]?.gate],
      ['筋活動', r => r.muscleActivityMean], ['筋力', r => r.muscleForceMean], ['速度 BL/s', r => r.axisSpeed],
    ];
    drawSaltComparison('trace-canvas', rows, runs, limit[0], limit[1]); return;
  }
  const richRows = [
    ['qHead', 'q 頭', run.qHead], ['adaptation', '適応', run.adaptation],
    ['ashlCurrent', 'ASHL pA', run.ashlCurrent], ['ashrCurrent', 'ASHR pA', run.ashrCurrent],
    ['axisSpeed', '体軸速度 BL/s', run.axisSpeed], ['muscleActivityMean', '筋活動 平均', run.muscleActivityMean],
    ['muscleForceMean', '筋力 平均', run.muscleForceMean], ['voltage', `V ${cellId}`, cell.voltage],
    ['vth', `Vth ${cellId}`, cell.vth], ['vMinusVth', `V−Vth ${cellId}`, cell.vMinusVth], ['gate', `gate ${cellId}`, cell.gate],
  ];
  const rows = rich ? richRows : [['inputs', '入力', null], ['voltage', '電位', null], ['muscles', '筋', null]];
  const [ctx, w, h] = canvasContext('trace-canvas'), rowHeight = h / rows.length;
  rows.forEach(([key, name, series], row) => {
    const top = row * rowHeight, height = rowHeight; ctx.fillStyle = '#b2bec3'; ctx.fillText(name, 0, top + 11);
    if (!rich) series = run.times.map((_, i) => key === 'muscles' ? run.muscles?.[i]?.[0] ?? null : valueAt(run, key, i));
    const numbers = (series || []).filter(v => v != null);
    ctx.strokeStyle = '#7d858c'; ctx.lineWidth = .5; ctx.beginPath(); ctx.moveTo(0, top + height - 3); ctx.lineTo(w, top + height - 3); ctx.stroke();
    if (!numbers.length) { ctx.fillStyle = '#afbdc2'; ctx.textAlign = 'center'; ctx.fillText('未記録', w / 2, top + height / 2); ctx.textAlign = 'left'; return; }
    const min = Math.min(...numbers), max = Math.max(...numbers), range = max - min || 1;
    ctx.strokeStyle = '#ee963f'; ctx.setLineDash([]); ctx.lineWidth = 1.2; ctx.beginPath(); let started = false;
    run.times.forEach((t, i) => { const v = series[i]; if (v == null || t < limit[0] || t > limit[1]) { started = false; return; } const x = (t - limit[0]) / (limit[1] - limit[0] || 1) * w, y = top + height - 5 - (v - min) / range * Math.max(1, height - 20); if (started) ctx.lineTo(x, y); else ctx.moveTo(x, y); started = true; }); ctx.stroke(); ctx.setLineDash([]);
    const x = (time - limit[0]) / (limit[1] - limit[0] || 1) * w; ctx.strokeStyle = '#ab5029'; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(x, top + 13); ctx.lineTo(x, top + height - 3); ctx.stroke();
  });
}
function drawTraceLegend() {
  const host = $('trace-legend'), runs = compareRunsFor(currentRun());
  host.hidden = runs.length < 2;
  const signature = runs.map(run => `${run.id}:${run.label || ''}`).join('|');
  if (signature === traceLegendSignature) return;
  traceLegendSignature = signature;
  host.replaceChildren(...runs.map((run, index) => {
    const item = document.createElement('span'); item.className = 'trace-legend-item';
    const swatch = document.createElement('i'); swatch.style.backgroundColor = compareColors[index % compareColors.length];
    const label = document.createElement('span'); label.textContent = run.label || run.id; label.title = label.textContent;
    item.append(swatch, label); return item;
  }));
}
function drawMolecularStates(run, frame) {
  const panel = $('molecular-state-panel'), available = Boolean(run.saltContext), visible = available && $('molecules').checked;
  panel.hidden = !visible;
  text('molecule-note', '黄緑：ASER分子状態・放出proxy');
  $('molecule-note').classList.toggle('molecular-active', visible);
  for (const row of panel.querySelectorAll('.molecular-state-row')) {
    const key = row.dataset.state, value = available && frame >= 0 ? run.saltContext[key]?.[frame] : null;
    const meter = row.querySelector('.state-meter'), fill = meter.querySelector('i'), output = row.querySelector('output');
    output.textContent = Number.isFinite(value) ? value.toFixed(3) : '—';
    if (!Number.isFinite(value)) { fill.style.width = '0'; continue; }
    if (meter.classList.contains('signed')) {
      const amount = THREE.MathUtils.clamp(Math.abs(value), 0, 1) * 50;
      fill.style.left = value < 0 ? `${50 - amount}%` : '50%'; fill.style.width = `${amount}%`;
    } else {
      fill.style.left = '0'; fill.style.width = `${THREE.MathUtils.clamp(value, 0, 1) * 100}%`;
    }
  }
  const effectHost = $('molecular-module-effects'); effectHost.replaceChildren();
  for (const [moduleId, effect] of Object.entries(run.saltContext?.moduleEffects || {})) {
    const row = document.createElement('div'), seriesKey = effect.series.includes('pA') ? effect.series : effect.series.includes('aiy') ? 'aiyCurrent_pA' : effect.series.includes('smbd') ? 'smbdCurrent_pA' : effect.series.includes('aib') ? 'aibCurrent_pA' : 'release';
    const value = frame >= 0 ? run.saltContext?.[seriesKey]?.[frame] : null;
    const current = Number.isFinite(value) ? `${value.toFixed(3)}${seriesKey.endsWith('_pA') ? ' pA' : ' proxy'}` : '未記録';
    row.textContent = `${moduleId.split('_').slice(0, 2).join('_')} · ${effect.targets.join('→')} · ${effect.mode} · ${current}`;
    effectHost.append(row);
  }
  const values = available && frame >= 0 ? run.saltContext : null;
  const normalized = key => {
    const value = values?.[key]?.[frame];
    return Number.isFinite(value) ? THREE.MathUtils.clamp(Math.abs(value), 0, 1) : 0;
  };
  for (const particle of moleculeStateParticles) {
    const limit = Math.ceil(normalized(particle.userData.stateKey) * 12);
    particle.visible = visible && particle.userData.stateIndex < limit;
  }
  const release = normalized('release'), count = Math.ceil(release * releaseParticles.length);
  const source = idIndex.has('ASER') ? new THREE.Vector3(...cellPositions[idIndex.get('ASER')]) : null;
  releaseParticles.forEach((particle, index) => {
    const active = visible && index < count; particle.visible = active;
    if (!active || !source) return;
    const angle = particle.userData.angle + time * .35;
    const radius = particle.userData.radius * (.92 + .08 * Math.sin(time * 2 + particle.userData.phase * Math.PI * 2));
    particle.position.copy(source).add(new THREE.Vector3(Math.cos(angle) * radius,
      Math.sin(angle) * radius * .7, Math.sin(angle * 1.7 + time) * .22));
  });
}

function drawMuscles() {
  const [ctx, w, h] = canvasContext('muscle-canvas'), run = currentRun(), i = indexFor(run), vals = i >= 0 ? run.muscles?.[i] : null;
  if (!vals || !$('muscles').checked) { missing(ctx, w, h, $('muscles').checked ? '未記録' : '非表示'); return; }
  const columns = Math.ceil(vals.length / 2), width = w / columns, height = (h - 19) / 2;
  vals.forEach((v, j) => { rampColor(v, 0, 1, color); ctx.fillStyle = `#${color.getHexString()}`; ctx.fillRect((j % columns) * width, Math.floor(j / columns) * height, width - 2, height - 2); }); ctx.fillStyle = '#b2bec3'; ctx.fillText(`${vals.length} / ${unit('muscles')}`, 0, h - 3);
}

function bindPanelResizers() {
  const root = document.documentElement, workspace = document.querySelector('.workspace');
  const minimum = { left: 160, right: 180 }, maximum = 430;
  const fallback = () => ({ left: innerWidth >= 1700 ? 240 : innerWidth <= 1100 ? 195 : 228, right: innerWidth >= 1700 ? 295 : innerWidth <= 1100 ? 225 : 270 });
  let widths = fallback();
  try {
    const saved = JSON.parse(localStorage.getItem('yaminabe-panel-widths') || 'null');
    if (saved && Number.isFinite(saved.left) && Number.isFinite(saved.right)) widths = saved;
  } catch {}
  const write = () => {
    if (innerWidth <= 760) {
      root.style.setProperty('--left', '160px'); root.style.setProperty('--right', '0px');
      return;
    }
    const available = workspace.clientWidth;
    widths.left = Math.max(minimum.left, Math.min(maximum, widths.left, available - 350 - minimum.right));
    widths.right = Math.max(minimum.right, Math.min(maximum, widths.right, available - 350 - widths.left));
    root.style.setProperty('--left', `${widths.left}px`); root.style.setProperty('--right', `${widths.right}px`);
    for (const side of ['left', 'right']) {
      const handle = $(`resize-${side}`);
      handle.setAttribute('aria-valuemin', minimum[side]);
      handle.setAttribute('aria-valuemax', Math.min(maximum, available - 350 - widths[side === 'left' ? 'right' : 'left']));
      handle.setAttribute('aria-valuenow', widths[side]);
    }
  };
  const save = () => { try { localStorage.setItem('yaminabe-panel-widths', JSON.stringify(widths)); } catch {} };
  const resize = (side, delta) => {
    const other = widths[side === 'left' ? 'right' : 'left'];
    const max = Math.max(minimum[side], Math.min(maximum, workspace.clientWidth - other - 350));
    widths[side] = Math.max(minimum[side], Math.min(max, widths[side] + delta));
    write(); save(); dirty = true;
  };
  for (const side of ['left', 'right']) {
    const handle = $(`resize-${side}`);
    handle.addEventListener('pointerdown', event => {
      if (event.button !== 0) return;
      event.preventDefault(); handle.classList.add('dragging'); document.body.classList.add('panel-resizing');
      const startX = event.clientX, startWidth = widths[side];
      const move = moveEvent => resize(side, (moveEvent.clientX - startX) * (side === 'left' ? 1 : -1) - (widths[side] - startWidth));
      const finish = () => { handle.classList.remove('dragging'); document.body.classList.remove('panel-resizing'); window.removeEventListener('pointermove', move); window.removeEventListener('pointerup', finish); window.removeEventListener('pointercancel', finish); save(); };
      window.addEventListener('pointermove', move); window.addEventListener('pointerup', finish); window.addEventListener('pointercancel', finish);
    });
    handle.addEventListener('keydown', event => {
      if (!['ArrowLeft', 'ArrowRight'].includes(event.key)) return;
      event.preventDefault(); event.stopPropagation();
      const increase = side === 'left' ? event.key === 'ArrowRight' : event.key === 'ArrowLeft';
      resize(side, (increase ? 1 : -1) * (event.shiftKey ? 40 : 16));
    });
  }
  write(); window.addEventListener('resize', write);
}

function togglePlay() { if(currentRun().times.length===1)return;playing = !playing; if (playing && time >= limit[1]) time = limit[0]; text('play', playing ? 'Ⅱ 停止' : '▶ 再生'); $('play').setAttribute('aria-label', playing ? '一時停止' : '再生'); dirty = true; }
async function loadPaper(){const response=await fetch('./data/cook2019-herm.json');if(!response.ok)throw new Error('Cookデータを読み込めません');install(validateRecording(await response.json()));}
async function loadResult(path){const response=await fetch(path);if(!response.ok)throw new Error('記録を読み込めません');install(validateRecording(await response.json()));}
async function appendSavedResults(selectedResultId = '') {
  try {
    const response = await fetch('/api/results'); if (!response.ok) return;
    const saved = await response.json(); if (!saved.length) return;
    let group = $('run-select').querySelector('optgroup[data-saved="true"]');
    if (!group) { group = document.createElement('optgroup'); group.label = '新規作成'; group.dataset.saved = 'true'; $('run-select').append(group); }
    for (const item of saved) if (!group.querySelector(`option[value="saved:${CSS.escape(item.id)}"]`)) group.append(new Option(item.label, `saved:${item.id}`));
    if (selectedResultId) $('run-select').value = `saved:${selectedResultId}`;
  } catch {}
}
function syncCreatePanelSurface() {
  const sidePanelColor = getComputedStyle(document.querySelector('.right')).backgroundColor;
  document.querySelector('#create-config .create-card').style.backgroundColor = sidePanelColor;
}
function setupCreateForm() {
  syncCreatePanelSurface();
  if (createFormInitialized) {
    updateCreateStimulusFields();
    updateCreateSaltFields();
    renderExperienceSegments();
    renderFieldSchedules();
    drawPlacement();
    return;
  }
  createFormInitialized = true;
  createTouched = {};
  $('create-condition-options').closest('.multi-select-row').style.display = '';
  $('create-condition-options').innerHTML = $('condition-options').innerHTML;
  setCheckedValues('create-condition-options', checkedValues('condition-options'));
  const items = source => [...source].map(([id, value]) => [id, value]);
  const fillChecks = (containerId, source, currentId) => {
    const container = $(containerId);
    container.replaceChildren(...items(source).map(([id, record]) => {
      const label = document.createElement('label'); label.className = 'choice-option';
      const input = document.createElement('input'); input.type = 'checkbox'; input.value = id;
      input.checked = Boolean($(currentId).querySelector(`input[value="${CSS.escape(id)}"]`)?.checked);
      const name = document.createElement('span'); name.textContent = id.split('/').at(-1);
      label.append(input, name); return label;
    }));
  };
  $('create-stimulus').replaceChildren(new Option('選択', ''), ...items(stimulationRecords).map(([id]) => new Option(id, id)));
  fillChecks('create-module-options', moduleRecords, 'module-options');
  $('create-stimulus').value = '';
  updateCreateStimulusFields();
  updateCreateSaltFields();
  renderExperienceSegments();
  renderFieldSchedules();
  drawPlacement();
}
function scheduleScaleAt(schedule, at) {
  if (!schedule?.length) return 1;
  if (at <= schedule[0].time) return schedule[0].scale;
  for (let i = 1; i < schedule.length; i++) {
    if (at <= schedule[i].time) {
      const left = schedule[i - 1], right = schedule[i], t = (at - left.time) / Math.max(right.time - left.time, 1e-9);
      return left.scale + t * (right.scale - left.scale);
    }
  }
  return schedule.at(-1).scale;
}
function renderFieldSchedules() {
  $('field-schedule-rows').replaceChildren(...createPoints.map((boundary, boundaryIndex) => {
    const card = document.createElement('div'); card.className = 'boundary-schedule'; card.dataset.boundary = boundaryIndex;
    const heading = document.createElement('div'); heading.className = 'placement-row';
    const title = document.createElement('span'); title.textContent = `境界 ${boundaryIndex + 1}`;
    const add = document.createElement('button'); add.type = 'button'; add.dataset.action = 'add'; add.textContent = '＋'; heading.append(title, add); card.append(heading);
    boundary.schedule.forEach((point, index) => {
      const row = document.createElement('div'); row.className = 'schedule-row'; row.dataset.keyframe = index;
      const timeLabel = document.createElement('span'); timeLabel.textContent = 't';
      const at = document.createElement('input'); at.type = 'number'; at.min = '0'; at.max = '120'; at.step = '0.01'; at.value = point.time; at.dataset.part = 'time';
      const scaleLabel = document.createElement('span'); scaleLabel.textContent = '×';
      const scale = document.createElement('input'); scale.type = 'number'; scale.min = '0'; scale.max = '500'; scale.step = '0.1'; scale.value = point.scale; scale.dataset.part = 'scale';
      const remove = document.createElement('button'); remove.type = 'button'; remove.dataset.action = 'remove'; remove.textContent = '×'; remove.disabled = index === 0; remove.setAttribute('aria-label', '濃度時点を削除');
      row.append(timeLabel, at, scaleLabel, scale, remove); card.append(row);
    });
    return card;
  }));
}
function updateCreateStimulusFields() {
  const stimulus = stimulationRecords.get($('create-stimulus').value)?.data || {};
  const kind = stimulus.kind || '';
  const environmental = kind === 'environment_to_sensory_current' || kind.startsWith('environmental_');
  $('create-normal-label').hidden = $('placement-row').hidden = $('placement-canvas').hidden = $('placement-coordinates').hidden = $('field-schedule-panel').hidden = !environmental;
  $('environment-ash-option').hidden = !environmental;
  if (environmental) {
    const field = stimulus.field || {};
    let note = '×1＝q差の基準（qは無次元、0〜1）';
    if (field.mapping_mM) note += ` · NaCl換算 ${field.mapping_mM} mM`;
    else if (stimulus.gain_pA != null) note += ` · ASH電流 ${stimulus.gain_pA} pA × max(q−0.5b, 0) × ${stimulus.multiplier ?? 1}`;
    $('field-schedule-unit').textContent = note;
  } else $('field-schedule-unit').textContent = '';
}
function updateCreateSaltFields() {
  const selected = checkedValues('create-module-options').map(id => moduleRecords.get(id)?.path?.split('/').at(-1));
  const enabled = selected.includes('Hiroki_2022_Salt_Context_Decoding');
  $('salt-run-options').hidden = !enabled;
  document.querySelector('.experience-editor').hidden = !enabled;
  document.querySelector('.experience-editor .placement-row small').textContent = enabled ? '塩モジュールに必須' : '塩モジュール選択時に設定';
}
function renderExperienceSegments() {
  const host = $('experience-segments');
  if (!host) return;
  $('salt-transfer-wait').disabled = $('salt-experience-source').disabled = $('salt-reverse-experience').disabled = experienceSegments.length === 0;
  let start = 0;
  host.replaceChildren(...experienceSegments.map((segment, index) => {
    const row = document.createElement('div'); row.className = 'experience-segment'; row.dataset.index = index;
    const interval = document.createElement('span'); interval.textContent = `${start}–`;
    const stop = document.createElement('input'); stop.type = 'number'; stop.min = String(start + 0.01); stop.max = '21600'; stop.step = '1'; stop.value = segment.stopS; stop.dataset.part = 'stop';
    const conc = document.createElement('input'); conc.type = 'number'; conc.min = '0'; conc.step = '0.1'; conc.value = segment.naclM; conc.dataset.part = 'nacl';
    const food = document.createElement('input'); food.type = 'checkbox'; food.checked = segment.foodPresent; food.dataset.part = 'food';
    const foodLabel = document.createElement('label'); foodLabel.append(food, document.createTextNode('餌あり'));
    const remove = document.createElement('button'); remove.type = 'button'; remove.textContent = '×'; remove.dataset.action = 'remove-experience'; remove.setAttribute('aria-label', '経験区間を削除');
    row.append(interval, stop, document.createTextNode(' s　'), conc, document.createTextNode(' mM　'), foodLabel, remove);
    start = Number(segment.stopS);
    return row;
  }));
}
function drawPlacement() {
  const canvas = $('placement-canvas'), rect = canvas.getBoundingClientRect();
  const dpr = devicePixelRatio || 1, width = Math.max(1, Math.round(rect.width * dpr)), height = Math.max(1, Math.round(rect.height * dpr));
  if (canvas.width !== width || canvas.height !== height) { canvas.width = width; canvas.height = height; }
  const ctx = canvas.getContext('2d'); ctx.clearRect(0, 0, width, height); ctx.strokeStyle = '#c2d0d566'; ctx.lineWidth = dpr;
  for (let i = 1; i < 8; i++) { const x = width * i / 8; ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, height); ctx.stroke(); }
  for (let i = 1; i < 4; i++) { const y = height * i / 4; ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(width, y); ctx.stroke(); }
  const pointX = value => (value + 30) / 60 * width, pointY = value => (30 - value) / 60 * height;
  ctx.strokeStyle = '#d8e1e366'; ctx.lineWidth = 1.5 * dpr; ctx.beginPath();
  for (let i = 0; i < 24; i++) { const fraction = i / 23, x = pointX(fraction * 20.4), y = pointY(Math.sin(fraction * Math.PI * 2)); if (i) ctx.lineTo(x, y); else ctx.moveTo(x, y); } ctx.stroke();
  ctx.fillStyle = '#d88c4b'; ctx.beginPath(); ctx.arc(pointX(0), pointY(0), 3 * dpr, 0, Math.PI * 2); ctx.fill();
  createPoints.forEach((point, index) => {
    const [nx, ny] = point.normal, boundary = nx * point.x + ny * point.y;
    ctx.strokeStyle = 'rgba(231,218,72,.48)'; ctx.lineWidth = 2 * dpr; ctx.beginPath();
    if (Math.abs(nx) > 0) { const x = pointX(boundary / nx); ctx.moveTo(x, 0); ctx.lineTo(x, height); }
    else { const y = pointY(boundary / ny); ctx.moveTo(0, y); ctx.lineTo(width, y); } ctx.stroke();
    const x = pointX(point.x), y = pointY(point.y); ctx.fillStyle = 'rgba(231,218,72,.9)'; ctx.beginPath(); ctx.arc(x, y, 5 * dpr, 0, Math.PI * 2); ctx.fill();
    ctx.fillStyle = '#eef0dc'; ctx.font = `${10 * dpr}px monospace`; ctx.fillText(String(index + 1), x + 8 * dpr, y - 7 * dpr);
  });
  $('placement-coordinates').textContent = createPoints.map((point, i) => `${i + 1}: x${point.x.toFixed(1)} y${point.y.toFixed(1)}`).join('　');
}
function buildNewRunPayload() {
  let experienceAt = 0;
  const experienceSchedule = experienceSegments.map(segment => {
    const row = { startS: experienceAt, stopS: Number(segment.stopS), naclM: Number(segment.naclM), foodPresent: Boolean(segment.foodPresent) };
    experienceAt = row.stopS; return row;
  });
  const payload = { conditionIds: checkedValues('create-condition-options'),
    slurmJobId: $('create-slurm-job').value.trim(),
    stimulusPoints: createPoints.map(point => ({ ...point, schedule: [...point.schedule].sort((a, b) => a.time - b.time) })),
    overrides: {} };
  const selectedStimulus = $('create-stimulus').value;
  if (selectedStimulus && (createTouched.stimulus || payload.conditionIds.length === 0)) payload.stimulusId = selectedStimulus;
  if ($('create-start-input').value) payload.overrides.input = $('create-start-input').value;
  if (!payload.conditionIds.length || createTouched.ash) payload.overrides.environment_ash_enabled = $('environment-ash-input').checked;
  if (createTouched.modules || !payload.conditionIds.length) payload.moduleIds = checkedValues('create-module-options');
  const saltModuleSelected = (payload.moduleIds || []).some(id => moduleRecords.get(id)?.path?.split('/').at(-1) === 'Hiroki_2022_Salt_Context_Decoding');
  if ($('create-duration').value.trim()) payload.overrides.duration_s = Number($('create-duration').value);
  if ($('create-backend').value) payload.overrides.solver_backend = $('create-backend').value;
  const seeds = $('create-seeds').value.trim();
  if (seeds) payload.seedList = seeds.split(/[,、\s]+/).filter(Boolean).map(Number);
  const variantId = $('create-variant').value.trim();
  if (variantId) payload.overrides.variant_id = variantId;
  if (createTouched.salt || saltModuleSelected) payload.saltOptions = { initialHeadM: $('salt-initial-head-mM').value || null,
      includeAshInput: $('environment-ash-input').checked, experienceIndependent: $('salt-experience-independent').checked,
      contextOnlyOff: $('salt-context-off').checked,
      experienceSchedule,
      transferWaitsS: $('salt-transfer-wait').value.split(/[,、]/).map(value => value.trim()).filter(Boolean).map(Number),
      reverseExperience: $('salt-reverse-experience').checked, experienceSource: $('salt-experience-source').value };
  return payload;
}
async function previewNewSimulation() {
  const payload = buildNewRunPayload();
  if ((payload.moduleIds || []).some(id => moduleRecords.get(id)?.path?.split('/').at(-1) === 'Hiroki_2022_Salt_Context_Decoding')
      && !payload.saltOptions?.experienceSchedule?.length) {
    throw new Error('塩モジュールには経験scheduleを1区間以上追加してください');
  }
  const response = await fetch('/api/resolve', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
  const result = await response.json();
  $('resolved-config-preview').textContent = JSON.stringify(result, null, 2);
  $('resolved-config-preview').parentElement.open = true;
  if (!response.ok) throw new Error(result.error || `HTTP ${response.status}`);
  return true;
}
async function runNewSimulation() {
  const payload = buildNewRunPayload();
  if ((payload.moduleIds || []).some(id => moduleRecords.get(id)?.path?.split('/').at(-1) === 'Hiroki_2022_Salt_Context_Decoding')
      && !payload.saltOptions?.experienceSchedule?.length) {
    text('run-progress', '塩モジュールには経験scheduleを1区間以上追加してください'); return;
  }
  if (!/^\d{1,12}$/.test(payload.slurmJobId)) { text('run-progress', 'SlurmジョブIDを入力してください'); return; }
  const stimulus = payload.stimulusId ? stimulationRecords.get(payload.stimulusId)?.data || {} : {};
  const isField = stimulus.kind === 'environment_to_sensory_current' || stimulus.kind?.startsWith('environmental_');
  if (isField && !payload.stimulusPoints.length) { text('run-progress', '刺激位置を1つ以上指定してください'); return; }
  $('run-gpu').disabled = true; text('run-progress', '実効設定を解決中…');
  try {
    const resolvedResponse = await fetch('/api/resolve', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
    const resolved = await resolvedResponse.json();
    $('resolved-config-preview').textContent = JSON.stringify(resolved, null, 2);
    $('resolved-config-preview').parentElement.open = true;
    if (!resolvedResponse.ok) throw new Error(resolved.error || `HTTP ${resolvedResponse.status}`);
    text('run-progress', 'GPUシミュレーションを実行中…');
    const response = await fetch('/api/run', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
    const contentType = response.headers.get('content-type') || '';
    if (!contentType.includes('application/json')) throw new Error('GPU実行APIではなくHTMLサーバーが応答しました。server.pyを起動し、起動ログに表示されたURL（5173が使用中なら5174）を開いてください。');
    const result = await response.json(); if (!response.ok) throw new Error(result.error || `HTTP ${response.status}`);
    install(validateRecording(result.recording)); text('run-progress', result.resultId || '完了'); $('create-config').hidden = true; await appendSavedResults(result.resultId || '');
  } catch (error) { text('run-progress', error.message); }
  finally { $('run-gpu').disabled = false; }
}
function step(dir) { playing = false; text('play', '▶ 再生'); const run = currentRun(), i = Math.max(0, indexFor(run)); time = THREE.MathUtils.clamp(run.times[THREE.MathUtils.clamp(i + dir, 0, run.times.length - 1)], ...limit); dirty = true; }
function bind() {
  bindPanelResizers();
  window.addEventListener('resize', () => { if (!$('create-config').hidden) syncCreatePanelSurface(); });
  const bodyCanvas = $('body-canvas');
  bodyCanvas.style.cursor = 'grab'; bodyCanvas.style.touchAction = 'none';
  bodyCanvas.addEventListener('pointerdown', event => {
    if (bodyView !== 'result' || !currentRun().body?.length || event.button !== 0) return;
    bodyPanPointer = { id: event.pointerId, x: event.clientX, y: event.clientY, panX: bodyPan.x, panY: bodyPan.y };
    bodyCanvas.setPointerCapture(event.pointerId); bodyCanvas.style.cursor = 'grabbing'; event.preventDefault();
  });
  bodyCanvas.addEventListener('pointermove', event => {
    if (!bodyPanPointer || event.pointerId !== bodyPanPointer.id) return;
    bodyPan.x = bodyPanPointer.panX + event.clientX - bodyPanPointer.x;
    bodyPan.y = bodyPanPointer.panY + event.clientY - bodyPanPointer.y; dirty = true;
  });
  const finishBodyPan = event => {
    if (!bodyPanPointer || event.pointerId !== bodyPanPointer.id) return;
    bodyPanPointer = null; bodyCanvas.style.cursor = 'grab';
  };
  bodyCanvas.addEventListener('pointerup', finishBodyPan);
  bodyCanvas.addEventListener('pointercancel', finishBodyPan);
  bodyCanvas.addEventListener('dblclick', () => { bodyPan = { x: 0, y: 0 }; dirty = true; });
  $('play').onclick = togglePlay; $('rewind').onclick = () => { time = limit[0]; dirty = true; }; $('step-back').onclick = () => step(-1); $('step-forward').onclick = () => step(1);
  $('timeline').oninput = e => { time = Number(e.target.value); dirty = true; };
  $('run-select').onchange = () => { const value = $('run-select').value; playing = false; text('play', '▶ 再生'); if (value.startsWith('saved:')) { const resultId = value.slice(6); loadResult(`/api/result/${encodeURIComponent(resultId)}`).then(() => appendSavedResults(resultId)).catch(error => setStatus(error.message)); return; } if (primaryData && data !== primaryData) install(primaryData); time = currentRun().times[0]; setRunRange(); applyRunChooser(currentRun()); };
  $('module-options').addEventListener('change', rememberChooser);
  $('module-options').addEventListener('click', event => {
    const option = event.target.closest('.choice-option');
    if (!option) return;
    const input = option.querySelector('input[type="checkbox"]');
    const module = moduleRecords.get(input.value);
    if (module) showModuleSources(module, option.querySelector('span').textContent);
  });
  $('condition-options').addEventListener('change', rememberChooser);
  $('condition-options').addEventListener('click', event => {
    const option = event.target.closest('.choice-option');
    if (!option) return;
    const input = option.querySelector('input[type="checkbox"]');
    const record = conditionRecords.get(input.value);
    if (record) showConditionDetails(record, option.querySelector('span').textContent, option.title);
  });
  $('close-stimulus').onclick = () => { $('stimulus-config').hidden = true; };
  $('stimulus-config').onclick = event => { if (event.target === $('stimulus-config')) $('stimulus-config').hidden = true; };
  $('close-condition').onclick = () => { $('condition-config').hidden = true; };
  $('condition-config').onclick = event => { if (event.target === $('condition-config')) $('condition-config').hidden = true; };
  $('new-run').onclick = () => { setupCreateForm(); $('create-config').hidden = false; requestAnimationFrame(drawPlacement); };
  $('create-stimulus').onchange = updateCreateStimulusFields;
  $('create-stimulus').addEventListener('change', () => { createTouched.stimulus = true; });
  $('environment-ash-input').addEventListener('change', () => { createTouched.ash = true; });
  $('create-duration').addEventListener('input', () => { createTouched.duration = true; });
  $('create-seeds').addEventListener('input', () => { createTouched.seeds = true; });
  $('create-variant').addEventListener('input', () => { createTouched.variant = true; });
  $('create-module-options').addEventListener('change', () => { createTouched.modules = true; updateCreateSaltFields(); });
  $('salt-run-options').addEventListener('change', () => { createTouched.salt = true; });
  $('salt-run-options').addEventListener('input', () => { createTouched.salt = true; });
  $('preview-config').onclick = async () => { try { await previewNewSimulation(); text('run-progress', '実効設定を表示しました'); } catch (error) { text('run-progress', error.message); } };
  $('add-experience-segment').onclick = () => {
    const start = Number(experienceSegments.at(-1)?.stopS || 0);
    const prior = Number(experienceSegments.at(-1)?.naclM || 50);
    experienceSegments.push({ startS: start, stopS: start + 300, naclM: prior === 25 ? 100 : 25, foodPresent: true });
    renderExperienceSegments();
  };
  $('experience-segments').addEventListener('input', event => {
    const row = event.target.closest('.experience-segment'); if (!row) return;
    const segment = experienceSegments[Number(row.dataset.index)];
    if (event.target.dataset.part === 'stop') segment.stopS = Number(event.target.value);
    if (event.target.dataset.part === 'nacl') segment.naclM = Number(event.target.value);
  });
  $('experience-segments').addEventListener('change', event => {
    const row = event.target.closest('.experience-segment'); if (!row || event.target.dataset.part !== 'food') return;
    experienceSegments[Number(row.dataset.index)].foodPresent = event.target.checked;
  });
  $('experience-segments').addEventListener('click', event => {
    if (!event.target.closest('[data-action="remove-experience"]')) return;
    const row = event.target.closest('.experience-segment'); experienceSegments.splice(Number(row.dataset.index), 1); renderExperienceSegments();
  });
  $('close-create').onclick = () => { $('create-config').hidden = true; };
  $('create-config').onclick = event => { if (event.target === $('create-config')) $('create-config').hidden = true; };
  $('placement-canvas').addEventListener('click', event => { const rect = event.currentTarget.getBoundingClientRect(), normal = $('create-normal').value.split(',').map(Number); createPoints.push({ x: Number((((event.clientX - rect.left) / rect.width) * 60 - 30).toFixed(2)), y: Number((30 - (event.clientY - rect.top) / rect.height * 60).toFixed(2)), normal, schedule: [{ time: 0, scale: 1 }] }); drawPlacement(); renderFieldSchedules(); });
  $('field-schedule-rows').addEventListener('input', event => { const row = event.target.closest('.schedule-row'), card = event.target.closest('.boundary-schedule'); if (!row || !card) return; const boundary = createPoints[Number(card.dataset.boundary)], index = Number(row.dataset.keyframe); if (event.target.dataset.part === 'time' && index > 0) boundary.schedule[index].time = Number(event.target.value); if (event.target.dataset.part === 'scale') boundary.schedule[index].scale = Number(event.target.value); });
  $('field-schedule-rows').addEventListener('click', event => { const button = event.target.closest('button[data-action]'), card = button?.closest('.boundary-schedule'); if (!button || !card) return; const boundary = createPoints[Number(card.dataset.boundary)], row = button.closest('.schedule-row'); if (button.dataset.action === 'add') { const last = boundary.schedule.at(-1); boundary.schedule.push({ time: Number((last.time + 1).toFixed(2)), scale: 0 }); } else if (button.dataset.action === 'remove') { const index = Number(row.dataset.keyframe); if (index > 0) boundary.schedule.splice(index, 1); } renderFieldSchedules(); });
  $('clear-points').onclick = () => { createPoints = []; drawPlacement(); renderFieldSchedules(); };
  $('run-gpu').onclick = runNewSimulation;
  $('neuron-select').onchange = () => { const i = idIndex.get($('neuron-select').value); if (i != null) selectCell(i); };
  for (const id of ['cells', 'edges', 'molecules', 'stimuli', 'muscles', 'field', 'focus-only']) $(id).addEventListener('input', () => { dirty = true; });
  $('reset-view').onclick = resetView; $('rotate').onclick = () => { controls.autoRotate = !controls.autoRotate; $('rotate').classList.toggle('active', controls.autoRotate); $('rotate').setAttribute('aria-pressed', String(controls.autoRotate)); };
  $('focus-selected').onclick = () => { const target = view === 'network' ? new THREE.Vector3(...cellPositions[selected]) : new THREE.Vector3(); const delta = camera.position.clone().sub(controls.target).normalize().multiplyScalar(15); controls.target.copy(target); camera.position.copy(target).add(delta); controls.update(); };
  for (const [id, key] of [['view-network', 'network'], ['view-body', 'body']]) $(id).onclick = () => { view = key; updateViewButtons(); resetView(); };
  const search = () => { const wanted = $('cell-search').value.trim().toLowerCase(), i = data.cells.findIndex(c => c.id.toLowerCase() === wanted); if (i >= 0) selectCell(i); else setStatus('該当する細胞がありません'); };
  $('search-go').onclick = search; $('cell-search').onkeydown = e => { if (e.key === 'Enter') search(); };
  $('structure').onclick = () => setBodyView('structure');
  $('goal').onclick = () => setBodyView('goal');
  $('result').onclick = () => setBodyView('result');
  $('paper').onclick=()=>loadPaper().catch(e=>setStatus(e.message));
  $('help').onclick = () => $('help-dialog').showModal();
  $('fullscreen').onclick = () => { document.body.classList.toggle('fullscreen-mode'); $('fullscreen').textContent = document.body.classList.contains('fullscreen-mode') ? '元の表示' : '全画面'; dirty = true; };
  document.addEventListener('keydown', e => { if (e.key === 'Escape') { $('stimulus-config').hidden = true; $('condition-config').hidden = true; $('create-config').hidden = true; } if (['INPUT', 'SELECT', 'TEXTAREA', 'BUTTON', 'SUMMARY'].includes(document.activeElement?.tagName) || document.activeElement?.getAttribute('role') === 'separator' || $('help-dialog').open) return; if (e.code === 'Space') { e.preventDefault(); togglePlay(); } if (e.key === 'ArrowRight') { e.preventDefault(); step(1); } if (e.key === 'ArrowLeft') { e.preventDefault(); step(-1); } if (e.key.toLowerCase() === 'r') resetView(); });
  window.addEventListener('resize', () => { dirty = true; });
}

try {
  initThree(); bind(); await loadResult('./data/result-cook.json?v=20261209-e'); await Promise.all([loadCatalog(), loadStimulations()]); await loadAdditionalDemos(); primaryData = data; await appendSavedResults();
  let previous = performance.now(), lastFrame = -1, previousDraw = 0;
  function animate(now) {
    requestAnimationFrame(animate); const dt = Math.min((now - previous) / 1000, .1); previous = now;
    if (playing) { time = Math.min(limit[1], time + dt * Number($('speed').value)); if (time >= limit[1]) { playing = false; text('play', '▶ 再生'); } const frame = indexFor(currentRun()); if (frame !== lastFrame) dirty = true; lastFrame = frame; }
    if (svgMode && now - previousDraw < 65) return;
    previousDraw = now;
    const changed = dirty;
    if (dirty) { renderData(); dirty = false; }
    const cameraMoved = controls.update(); marker.quaternion.copy(camera.quaternion); positionLabel();
    if (!svgMode || changed || playing || cameraMoved || controls.autoRotate) renderer.render(scene, camera);
  }
  requestAnimationFrame(animate);
} catch (error) {
  console.error(error); $('webgl-error').hidden = false; text('webgl-error', `3Dを開始できませんでした。WebGLが使えるブラウザーで開いてください。詳細：${error.message}`); setStatus('3Dの初期化に失敗');
}
