export const FORMAT = 'yaminabe-replay/1';

// The importer validates completely before replacing the current recording.
export function validateRecording(data) {
  const fail = message => { throw new Error(message); };
  const finite = value => typeof value === 'number' && Number.isFinite(value);
  if (!data || data.format !== FORMAT) fail(`形式は ${FORMAT} を指定してください`);
  if (!Array.isArray(data.cells) || data.cells.length < 1 || data.cells.length > 2000) fail('cellsは1～2000個必要です');
  const ids = new Set();
  for (const cell of data.cells) {
    if (typeof cell.id !== 'string' || !cell.id || ids.has(cell.id)) fail('細胞IDが空または重複しています');
    ids.add(cell.id);
    if (!Array.isArray(cell.position) || cell.position.length !== 3 || !cell.position.every(finite)) fail('細胞の3D配置が必要です');
    if (!['schematic', 'anatomical'].includes(cell.positionKind)) fail('positionKindが必要です');
  }
  if (!['schematic', 'anatomical', 'mixed'].includes(data.layoutKind)) fail('layoutKindが必要です');
  if (data.layoutKind !== 'mixed' && data.cells.some(c => c.positionKind !== data.layoutKind)) fail('細胞の配置区分とlayoutKindが一致しません');
  if (data.layoutKind === 'anatomical' && !data.coordinateSource) fail('解剖学的座標にはcoordinateSourceが必要です');
  if (data.edges != null && !Array.isArray(data.edges)) fail('edgesは配列です');
  const edgeIds = new Set();
  for (const edge of data.edges || []) {
    if (!edge.id || edgeIds.has(edge.id)) fail('接続IDが空または重複しています');
    edgeIds.add(edge.id);
    if (!ids.has(edge.source) || !ids.has(edge.target)) fail('存在しない細胞への接続があります');
    if (!['chemical', 'gap'].includes(edge.kind)) fail('接続のkindが不正です');
  }
  if (!Array.isArray(data.modules)) fail('modulesは配列です');
  const moduleIds = new Set();
  for (const mod of data.modules) {
    if (!mod.id || moduleIds.has(mod.id)) fail('モジュールIDが空または重複しています');
    moduleIds.add(mod.id);
    if (!Array.isArray(mod.targets) || mod.targets.some(id => !ids.has(id))) fail('対象細胞が不正です');
  }
  if (data.molecularDisplay && (data.molecularDisplay.kind !== 'schematic' || !Array.isArray(data.molecularDisplay.targets) || data.molecularDisplay.targets.some(id => !ids.has(id)))) fail('分子の模式表示対象が不正です');
  if (data.muscles != null && (!Array.isArray(data.muscles) || new Set(data.muscles.map(m => m.id)).size !== data.muscles.length || data.muscles.some(m => !m.id))) fail('筋IDが不正です');
  const point3 = p => Array.isArray(p) && p.length === 3 && p.every(finite);
  if (data.muscles?.some(m => m.position != null && !point3(m.position))) fail('筋の配置が不正です');
  const muscleIds = new Set((data.muscles || []).map(m => m.id));
  for (const key of ['neuromuscularEdges', 'muscleGapEdges']) {
    if (data[key] != null && !Array.isArray(data[key])) fail('筋接続は配列です');
    const seen = new Set();
    for (const e of data[key] || []) {
      if (!e.id || seen.has(e.id) || !(key === 'neuromuscularEdges' ? ids : muscleIds).has(e.source) || !muscleIds.has(e.target) || !finite(e.weight) || e.weight <= 0) fail('筋接続の対象または重みが不正です');
      seen.add(e.id);
    }
  }
  if (data.anatomy) {
    if (!Array.isArray(data.anatomy.centerline) || data.anatomy.centerline.length < 2 || data.anatomy.centerline.some(p => !point3(p) || p[2] < 0)) fail('模式身体の外形が不正です');
    if (!Array.isArray(data.anatomy.nuclei) || data.anatomy.nuclei.some(n => !ids.has(n.id) || !point3(n.position))) fail('模式身体の細胞位置が不正です');
  }
  if (data.paperReference && (!data.anatomy || !data.provenance?.citation)) fail('論文の構造参照には出典と模式身体が必要です');
  if (!Array.isArray(data.runs) || !data.runs.length || data.runs.length > 20) fail('runsは1～20条件必要です');
  const runIds = new Set();
  const matrix = (run, key, width) => {
    const series = run[key]; if (series == null) return;
    if (!Array.isArray(series) || series.length !== run.times.length) fail(`${key}のフレーム数が一致しません`);
    if (series.some(row => row !== null && (!Array.isArray(row) || row.length !== width || row.some(v => v !== null && !finite(v))))) fail(`${key}の値または対象数が不正です`);
  };
  for (const run of data.runs) {
    if (!run.id || runIds.has(run.id)) fail('実行IDが空または重複しています'); runIds.add(run.id);
    if (!Array.isArray(run.times) || !run.times.length || run.times.length > 100000 || run.times.some((t, i) => !finite(t) || (i > 0 && t <= run.times[i - 1]))) fail('timesは有限値の昇順にしてください');
    matrix(run, 'voltage', data.cells.length); matrix(run, 'inputs', data.cells.length);
    if (run.cellSignals != null) {
      if (typeof run.cellSignals !== 'object' || Array.isArray(run.cellSignals)) fail('cellSignalsは細胞IDごとの記録です');
      for (const [id, signals] of Object.entries(run.cellSignals)) {
        if (!ids.has(id) || !signals || typeof signals !== 'object') fail('cellSignalsの細胞IDが不正です');
        for (const [key, series] of Object.entries(signals)) {
          if (!['voltage', 'inputs', 'response', 'vth', 'gate'].includes(key) || !Array.isArray(series) || series.length !== run.times.length || series.some(v => v !== null && !finite(v))) fail('cellSignalsの時刻または値が不正です');
        }
      }
    }
    if (run.muscles && !data.muscles) fail('筋系列にはmusclesの対象一覧が必要です');
    matrix(run, 'muscles', data.muscles?.length || 0);
    if (run.body != null && (!Array.isArray(run.body) || run.body.length !== run.times.length || run.body.some(frame => frame !== null && (!Array.isArray(frame) || frame.length < 2 || frame.some(point => !Array.isArray(point) || ![2, 3].includes(point.length) || !point.every(finite)))))) fail('bodyの姿勢座標が不正です');
    if (run.concentration != null && (!Array.isArray(run.concentration) || run.concentration.length !== run.times.length || run.concentration.some(v => v !== null && !finite(v)))) fail('concentrationが不正です');
    for (const key of ['axisSpeed', 'muscleActivityMean', 'muscleForceMean']) {
      if (run[key] != null && (!Array.isArray(run[key]) || run[key].length !== run.times.length || run[key].some(v => v !== null && !finite(v)))) fail(`${key}が不正です`);
    }
    if (run.saltContext) {
      for (const [key, series] of Object.entries(run.saltContext)) {
        if (['experienceTrace', 'checkpoint', 'schedule', 'phaseIntervals', 'moduleEffects', 'experienceSource'].includes(key) || key === 'transferWaitS') continue;
        if (Array.isArray(series) && (series.length !== run.times.length || series.some(v => v !== null && !finite(v)))) fail(`saltContext.${key}が不正です`);
      }
      const exp = run.saltContext.experienceTrace;
      if (exp && (!Array.isArray(exp.time_s) || exp.time_s.length < 1 || exp.time_s.some((v, i) => !finite(v) || (i > 0 && v <= exp.time_s[i - 1])))) fail('経験状態の時間軸が不正です');
      if (exp && Object.entries(exp).some(([key, values]) => key !== 'time_s' && (!Array.isArray(values) || values.length !== exp.time_s.length || values.some(v => key === 'food_present' ? typeof v !== 'boolean' : !finite(v))))) fail('経験状態の系列が不正です');
    }
    for (const key of Object.keys(run.effects || {})) {
      const mod = data.modules.find(m => m.id === key); if (!mod) fail('作用ログのモジュールが未定義です');
      const wrapper = { times: run.times, effect: run.effects[key] }; matrix(wrapper, 'effect', mod.targets.length);
    }
    if (run.controller && !['used', 'unused', 'unrecorded'].includes(run.controller.state)) fail('controller.stateが不正です');
  }
  if (!data.units || typeof data.units !== 'object') fail('unitsが必要です');
  if (data.voltageRange && (!Array.isArray(data.voltageRange) || data.voltageRange.length !== 2 || !data.voltageRange.every(finite) || data.voltageRange[0] >= data.voltageRange[1])) fail('voltageRangeが不正です');
  return data;
}

export function frameAt(run, time) {
  if (time < run.times[0] - 1e-8 || time > run.times.at(-1) + 1e-8) return -1;
  let lo = 0, hi = run.times.length - 1;
  while (lo < hi) { const mid = Math.ceil((lo + hi) / 2); if (run.times[mid] <= time + 1e-8) lo = mid; else hi = mid - 1; }
  return lo;
}

export function comparable(a, b) {
  if (a.id === b.id) return '同じ実行';
  if (!a.comparisonKey || !b.comparisonKey || !a.initialHash || !b.initialHash || a.seed == null || b.seed == null || !a.config || !b.config) return '比較条件：未確認';
  const stable = value => value && typeof value === 'object' ? Array.isArray(value) ? value.map(stable) : Object.fromEntries(Object.keys(value).sort().map(key => [key, stable(value[key])])) : value;
  const configEqual = JSON.stringify(stable(a.config)) === JSON.stringify(stable(b.config));
  const controllerEqual = a.controller?.state && b.controller?.state && JSON.stringify(a.controller) === JSON.stringify(b.controller);
  return a.comparisonKey === b.comparisonKey && a.initialHash === b.initialHash && a.seed === b.seed && configEqual && controllerEqual ? '初期条件など一致 / 申告値' : '比較条件：不一致';
}
