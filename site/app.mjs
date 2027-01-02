const $ = id => document.getElementById(id);
const names = ['Paper-style one point', 'Previous-cost baseline', 'Two point / shared noise', 'Two point / independent noise', 'Centralized-cost reference'];
const colors = ['var(--room1)', 'var(--room2)', 'var(--room3)', 'var(--room4)'];
let index, pair, pending = 0, timer = null, bindings, observer, undoValue = null, networkStage = 0;
const number = (v, digits = 3) => v === null ? 'Unavailable' : Number(v).toLocaleString('en-US', { maximumFractionDigits: digits, minimumFractionDigits: digits });
const integer = v => Number(v).toLocaleString('en-US');
const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const digest = async bytes => Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes)), v => v.toString(16).padStart(2, '0')).join('');
async function checked(file, expected) {
  const response = await fetch(file, { cache: 'no-store' });
  if (!response.ok) throw Error(`${file}: HTTP ${response.status}`);
  const bytes = await response.arrayBuffer();
  if (await digest(bytes) !== expected) throw Error(`Checksum mismatch: ${file}`);
  return JSON.parse(new TextDecoder().decode(bytes));
}
function options(id, entries, value) {
  $(id).replaceChildren(...entries.map(([v, label]) => new Option(label, String(v))));
  $(id).value = String(value);
}
function selection() { return { seed: +$('seed').value, horizon: +$('horizon').value, method: +$('method').value, compare: +$('compare').value }; }
function meta(seed, horizon, method) { return index.cases.find(c => c.seed === seed && c.horizon === horizon && c.method === method); }
function stop() { clearInterval(timer); timer = null; if ($('play')) $('play').textContent = 'Play saved trajectory'; }
function on(id, event, action) { $(id).addEventListener(event, action, { signal: bindings.signal }); }
function modeNote(method) {
  return [
    'Paper-style single-query update. This is our independent implementation of the published equations, not the authors’ code.',
    'Single-query update with the previous clipped local cost as a baseline. An established variance-reduction control, not original Algorithm 1.',
    'Two perturbed policy queries share generated process noises. Both rollouts count. This coupling is available in a simulator, not generally in a physical building.',
    'Two perturbed policy queries use independent process noises. Both rollouts count.',
    'This reference receives a centralized finite-rollout global cost. Its global aggregation overhead is not counted; it is not an equally decentralized method.'
  ][method];
}
async function loadPair() {
  const ticket = ++pending;
  stop(); pair = null; $('review').hidden = true; $('retry').hidden = true;
  $('status').textContent = 'Checking both saved controllers and demonstration traces…';
  const s = selection(), a = meta(s.seed, s.horizon, s.method), b = meta(s.seed, s.horizon, s.compare);
  try {
    const [left, right] = await Promise.all([checked(a.file, a.sha256), checked(b.file, b.sha256)]);
    if (ticket !== pending) return;
    pair = { left, right, a, b, selection: s };
    $('minute').value = '0';
    $('minute').max = String(Math.max(left.trace_transitions, right.trace_transitions));
    $('status').textContent = `Both checksums verified / seed ${s.seed} / horizon ${s.horizon}`;
    $('review').hidden = false;
    renderPair(); readNote();
    const url = new URL(location.href);
    for (const [key, value] of Object.entries(s)) url.searchParams.set(key, value);
    history.replaceState(null, '', url);
  } catch (error) {
    if (ticket !== pending) return;
    $('status').textContent = `Comparison unavailable. Previous plots are hidden. ${error.message}`;
    $('retry').hidden = false;
  }
}
function chart(series, { title, yLabel, xLabel, reference = null, xMax = 600, log = false, height = 250 } = {}) {
  const width = 1000, left = 64, right = 20, top = 24, bottom = 42;
  const transform = value => log ? Math.log10(value) : value;
  const values = series.flatMap(s => s.points.filter(p => p[1] !== null).map(p => transform(p[1])));
  if (reference !== null) values.push(transform(reference));
  let lo = Math.min(...values), hi = Math.max(...values);
  if (hi - lo < .01) { lo -= .1; hi += .1; }
  const margin = (hi - lo) * .08; lo -= margin; hi += margin;
  const x = value => left + value / xMax * (width - left - right);
  const y = value => height - bottom - (transform(value) - lo) / (hi - lo) * (height - bottom - top);
  let svg = `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="${esc(title)}"><title>${esc(title)}</title><text x="${left}" y="14">${esc(yLabel)}</text>`;
  for (let i = 0; i < 4; i++) {
    const v = lo + (hi - lo) * i / 3, actual = log ? 10 ** v : v;
    svg += `<line x1="${left}" x2="${width - right}" y1="${y(actual)}" y2="${y(actual)}" stroke="var(--rule)" opacity=".6"/><text x="${left - 9}" y="${y(actual) + 4}" text-anchor="end">${number(actual, log ? 2 : 1)}</text>`;
  }
  for (let i = 0; i <= 4; i++) svg += `<text x="${x(xMax * i / 4)}" y="${height - 20}" text-anchor="middle">${integer(xMax * i / 4)}</text>`;
  svg += `<text x="${width - right}" y="${height - 2}" text-anchor="end">${esc(xLabel)}</text>`;
  if (reference !== null) svg += `<line x1="${left}" x2="${width - right}" y1="${y(reference)}" y2="${y(reference)}" stroke="var(--muted)" stroke-dasharray="2 5"/>`;
  for (const s of series) {
    let path = '', continuous = false;
    for (const point of s.points) {
      if (point[1] === null) { continuous = false; continue; }
      path += `${continuous ? 'L' : 'M'}${x(point[0]).toFixed(2)},${y(point[1]).toFixed(2)} `;
      continuous = true;
    }
    svg += `<path d="${path}" fill="none" stroke="${s.color}" stroke-width="2" ${s.dashed ? 'stroke-dasharray="6 5"' : ''}/>`;
  }
  return svg + '</svg>';
}
function learning() {
  const series = [pair.left, pair.right].map((d, i) => ({ color: i ? 'var(--peer)' : 'var(--accent)', dashed: Boolean(i), points: d.checkpoints.map(c => [c.transitions, c.assessment.cost]) }));
  $('learning-chart').innerHTML = chart(series, { title: 'Saved stationary cost by actual plant transitions; selected solid, comparison dashed', yLabel: 'Stationary cost / log10 scale', xLabel: 'Plant transitions', xMax: 150000, log: true });
}
function renderPair() {
  const { left: a, right: b, selection: s } = pair;
  $('pair-title').textContent = `${names[s.method]} vs ${names[s.compare]}`;
  $('method-note').textContent = modeNote(s.method) + (s.method === s.compare ? ' Both selections are the same method.' : '');
  const row = (label, left, right) => `<div class="comparison-row"><span>${label}</span><strong class="selected">${left}</strong><strong class="peer">${right}</strong></div>`;
  $('endpoint').innerHTML = row('Stationary cost', number(a.endpoint.cost, 5), number(b.endpoint.cost, 5)) + row('Stability margin', number(a.endpoint.stability_margin, 4), number(b.endpoint.stability_margin, 4)) + row('Plant transitions', integer(a.realized_transitions), integer(b.realized_transitions)) + row('Endpoint', a.endpoint.stable ? 'Stable' : 'Unstable', b.endpoint.stable ? 'Stable' : 'Unstable');
  const communication = d => d.central_overhead_unaccounted ? `${integer(d.sphere_messages)} sphere messages; global-cost overhead uncounted` : `${integer(d.sphere_messages + d.cost_messages)} scalar messages`;
  $('budget').innerHTML = `<p class="budget-note"><b>Selected:</b> ${communication(a)}.<br><b>Comparison:</b> ${communication(b)}.</p><p class="budget-note">Each directed neighbor transmission carries one scalar. This is accounting, not measured bandwidth or latency. ${a.endpoint.numerical_failure || b.endpoint.numerical_failure ? 'A learning run terminated numerically; its endpoint score uses the registered failure penalty.' : 'Neither learning run terminated numerically.'}</p>`;
  let table = '<table><caption>Exact stationary room values for the selected controller, evaluated after training.</caption><thead><tr><th>Room</th><th>Mean temperature °C</th><th>Temperature SD °C</th><th>Mean control</th><th>Local cost</th></tr></thead><tbody>';
  for (let i = 0; i < 4; i++) table += `<tr><td>${i + 1}</td><td>${number(a.endpoint.mean_temperatures?.[i] ?? null)}</td><td>${number(a.endpoint.temperature_variances ? Math.sqrt(a.endpoint.temperature_variances[i]) : null)}</td><td>${number(a.endpoint.mean_controls?.[i] ?? null)}</td><td>${number(a.endpoint.local_costs?.[i] ?? null, 5)}</td></tr>`;
  $('room-table').innerHTML = table + '</tbody></table>';
  learning(); traces(); drawMinute(); distribution();
}
function traces() {
  if (!pair) return;
  const selected = $('room').value, rooms = selected === 'all' ? [0, 1, 2, 3] : [+selected];
  const series = field => [pair.left, pair.right].flatMap((d, j) => rooms.map(i => ({ color: colors[i], dashed: Boolean(j), points: d[field].map((row, t) => [t, row[i]]) })));
  $('temperature-chart').innerHTML = chart(series('temperatures'), { title: 'Four room temperatures over saved demonstration minutes; selected solid, comparison dashed', yLabel: 'Temperature / °C', xLabel: 'Simulated minutes', reference: 22 });
  $('control-chart').innerHTML = chart(series('controls'), { title: 'Simulated control inputs; no actuator saturation', yLabel: 'Control input / model units', xLabel: 'Simulated minutes' });
}
function drawMinute() {
  if (!pair) return;
  const minute = +$('minute').value, a = pair.left, b = pair.right;
  $('minute-value').textContent = `${minute} / 600`;
  let plan = '<svg viewBox="0 0 420 370" role="img" aria-label="Selected controller four-room floor plan at the chosen simulated minute"><title>Four simulated room temperatures and control inputs</title>';
  for (let i = 0; i < 4; i++) {
    const available = minute < a.temperatures.length, temp = available ? a.temperatures[minute][i] : null;
    const x = 18 + (i % 2) * 190, y = 18 + Math.floor(i / 2) * 165;
    const light = temp === null ? 90 : 94 - Math.min(1, Math.max(0, (temp - 18) / 14)) * 22;
    plan += `<rect x="${x}" y="${y}" width="182" height="157" fill="hsl(25 35% ${light}%)" stroke="var(--ink)" stroke-width="2"/><text x="${x + 16}" y="${y + 29}" style="fill:#292a27">ROOM ${i + 1}</text><text x="${x + 16}" y="${y + 86}" style="font:30px Georgia,serif;fill:#292a27">${temp === null ? 'No data' : number(temp, 1) + '°'}</text><text x="${x + 16}" y="${y + 117}" style="fill:#444a42">${temp !== null ? 'u ' + number(a.controls[minute][i], 2) : 'Trace terminated'}</text>${temp !== null && (temp < 18 || temp > 32) ? `<text x="${x + 145}" y="${y + 29}" style="fill:#292a27">${temp > 32 ? '↑' : '↓'}</text>` : ''}`;
  }
  plan += '<text x="20" y="363">22°C reference / fixed outside temperature 30°C</text></svg>';
  $('floorplan').innerHTML = plan;
  const mean = d => minute < d.temperatures.length ? number(d.temperatures[minute].reduce((x, y) => x + y, 0) / 4, 2) + '°C' : 'No saved tail';
  $('minute-readout').textContent = `Minute ${minute}: selected room mean ${mean(a)}; comparison ${mean(b)}. Room colors in the curves: 1 rust, 2 blue, 3 olive, 4 plum. These are saved stochastic demonstrations, not the stationary evaluation metric.`;
}
function distribution() {
  if (!index) return;
  const s = selection(), deltas = index.seeds.map(seed => Math.log10(meta(seed, s.horizon, s.method).score_cost) - Math.log10(meta(seed, s.horizon, s.compare).score_cost));
  const limit = Math.max(.001, ...deltas.map(Math.abs)) * 1.1, y = v => 125 - v / limit * 92;
  let svg = '<svg viewBox="0 0 1000 250" role="img" aria-label="Paired log10 stationary-cost differences for all 64 seeds"><title>Selected minus comparison. Below zero favors selected. All seeds retain their original order.</title>';
  svg += '<text x="55" y="18">log10 cost / selected minus comparison</text><line x1="55" x2="980" y1="125" y2="125" stroke="var(--ink)"/>';
  deltas.forEach((d, i) => { const x = 60 + i * 14.4; svg += `<line x1="${x}" x2="${x}" y1="125" y2="${y(d)}" stroke="${d <= 0 ? 'var(--accent)' : 'var(--peer)'}"/><circle cx="${x}" cy="${y(d)}" r="3" fill="${d <= 0 ? 'var(--accent)' : 'var(--peer)'}"/>`; });
  svg += `<text x="5" y="${y(limit) + 4}">${number(limit, 3)}</text><text x="5" y="129">0</text><text x="5" y="${y(-limit) + 4}">${number(-limit, 3)}</text><text x="55" y="239">Seed ${index.seeds[0]}</text><text x="980" y="239" text-anchor="end">${index.seeds.at(-1)}</text></svg>`;
  $('distribution').innerHTML = svg;
  const sorted = [...deltas].sort((a, b) => a - b), median = (sorted[31] + sorted[32]) / 2;
  $('distribution-copy').textContent = `${names[s.method]} minus ${names[s.compare]}, horizon ${s.horizon}: median paired log10 difference ${number(median, 6)}. ${deltas.filter(d => d < -1e-12).length} selected wins, ${deltas.filter(d => Math.abs(d) <= 1e-12).length} ties, ${deltas.filter(d => d > 1e-12).length} losses. Lower is better. Unstable or numerically failed endpoints would receive the registered 100,000,000 score-cost penalty; no such endpoints occurred in this collection. This chart computes a descriptive comparison from saved endpoints, not a new experiment.`;
}
function overview() {
  let table = '<table><caption>All 20 registered conditions. Each has 64 seeds and the same maximum 150,000 plant transitions per run.</caption><thead><tr><th>Horizon</th><th>Method</th><th>Median cost</th><th>Stable</th><th>Unstable</th><th>Numerical failures</th><th>Capped scores</th></tr></thead><tbody>';
  for (const cell of index.summary.cells) table += `<tr><td>${cell.horizon}</td><td>${esc(names[index.methods.indexOf(cell.method)])}</td><td>${number(cell.median_capped_cost, 6)}</td><td>${cell.stable}</td><td>${cell.unstable}</td><td>${cell.numerical_failures}</td><td>${cell.capped}</td></tr>`;
  $('results-table').innerHTML = table + '</tbody></table>';
}
const noteKey = () => `shared-budget:${pair.a.sha256}:${pair.b.sha256}`;
function readNote() {
  undoValue = null; $('undo').disabled = true;
  try { $('note').value = localStorage.getItem(noteKey()) || ''; $('note-status').textContent = 'Note belongs to this saved controller pair.'; }
  catch { $('note').value = ''; $('note-status').textContent = 'Local storage unavailable. Export a memo to keep your note.'; }
}
function saveNote() {
  if (!pair) return;
  try { localStorage.setItem(noteKey(), $('note').value); $('note-status').textContent = 'Saved in this browser.'; }
  catch { $('note-status').textContent = 'Could not save locally. Export the memo to keep it.'; }
}
function exportMemo() {
  if (!pair) return;
  const memo = { application: 'Shared Budget', selection: pair.selection, selected_case: pair.a, comparison_case: pair.b, selected_endpoint: pair.left.endpoint, comparison_endpoint: pair.right.endpoint, selected_policy: pair.left.checkpoints.at(-1).policy, comparison_policy: pair.right.checkpoints.at(-1).policy, cohort_sha256: index.cohort_sha256, assessment_sha256: index.assessment_sha256, source_result_sha256: pair.left.result_sha256, comparison_result_sha256: pair.right.result_sha256, demonstration_trace_sha256: pair.left.trace_sha256, minute: +$('minute').value, note: $('note').value, limitations: 'One interpreted simulated plant; known-model offline evaluation; unbounded actuators; no field-safety or algorithm-novelty claim.' };
  const url = URL.createObjectURL(new Blob([JSON.stringify(memo, null, 2) + '\n'], { type: 'application/json' }));
  const anchor = document.createElement('a'); anchor.href = url; anchor.download = `shared-budget-${pair.selection.seed}-${pair.selection.horizon}-${pair.selection.method}-${pair.selection.compare}.json`; anchor.click();
  setTimeout(() => URL.revokeObjectURL(url), 3000); $('note-status').textContent = 'Review memo download requested.';
}
const explanations = [
  'Each agent keeps its own two-parameter policy and local room cost. The shared task is learning a controller under a fixed plant-transition budget.',
  'A perturbation requires scalar consensus on its squared norm. Each update accounts for eight directed neighbor messages per consensus step.',
  'Each policy query also runs cost consensus along its trajectory. A two-point update pays for both trajectories, but samples one direction. The centralized-cost reference has additional aggregation overhead outside this count.'
];
const compactNetwork = matchMedia('(max-width: 600px)');
const networkLabels = ['Local policy', 'Direction norm', 'Local cost signal'];

function network() {
  const compact = compactNetwork.matches;
  const width = compact ? 320 : 520;
  const left = compact ? 72 : 100;
  const right = compact ? 248 : 420;
  const positions = [[left, 55], [right, 55], [left, 165], [right, 165]];
  const label = networkLabels[networkStage];
  const stroke = networkStage ? 'var(--peer)' : 'var(--rule)';
  const pattern = networkStage === 2 ? 'stroke-dasharray="8 6"' : '';
  let svg = `<svg viewBox="0 0 ${width} 220" role="img" aria-label="Four neighboring agents: ${label}">
    <title>Scalar communication accounting, not measured network traffic</title>`;
  for (const [a, b] of [[0, 1], [0, 2], [1, 3], [2, 3]]) {
    svg += `<path d="M${positions[a]}L${positions[b]}" stroke="${stroke}" stroke-width="${networkStage ? 3 : 1}" ${pattern}/>`;
  }
  positions.forEach(([x, y], i) => {
    svg += `<rect x="${x - 50}" y="${y - 25}" width="100" height="50" fill="var(--paper)" stroke="var(--ink)"/>
      <text x="${x}" y="${y + 5}" text-anchor="middle">Agent ${i + 1}</text>`;
  });
  $('network').innerHTML = `<p class="explain-phase"><strong>${label}</strong><span>Step ${networkStage + 1} / ${networkLabels.length}</span></p>${svg}</svg>`;
  $('network-copy').textContent = explanations[networkStage];
}

compactNetwork.addEventListener('change', network);

function setup() {
  bindings?.abort(); bindings = new AbortController(); observer?.disconnect();
  for (const id of ['seed', 'horizon', 'method', 'compare']) on(id, 'change', loadPair);
  on('retry', 'click', () => index ? loadPair() : boot());
  on('minute', 'input', () => { stop(); drawMinute(); });
  on('room', 'change', traces);
  on('save', 'click', saveNote);
  on('clear', 'click', () => { if (!pair) return; undoValue = $('note').value; $('note').value = ''; saveNote(); $('undo').disabled = false; });
  on('undo', 'click', () => { if (undoValue === null) return; $('note').value = undoValue; undoValue = null; saveNote(); $('undo').disabled = true; });
  on('export', 'click', exportMemo);
  on('theme', 'click', () => { document.body.classList.toggle('dark'); $('theme').textContent = document.body.classList.contains('dark') ? 'Day view' : 'Night view'; });
  on('step', 'click', () => { stop(); if (!pair) return; $('minute').value = String(Math.min(+$('minute').max, +$('minute').value + 10)); drawMinute(); });
  on('reset', 'click', () => { stop(); $('minute').value = '0'; drawMinute(); });
  on('play', 'click', () => {
    if (timer) { stop(); return; } if (!pair) return;
    const bounds = $('floorplan').getBoundingClientRect();
    if (document.hidden || bounds.bottom <= 0 || bounds.top >= innerHeight) { $('minute-readout').textContent = 'Bring the room drawing into view to play it, or use the minute slider.'; return; }
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) { $('minute-readout').textContent = 'Reduced motion: use Next 10 minutes or the minute slider.'; return; }
    if (+$('minute').value >= +$('minute').max) $('minute').value = '0';
    $('play').textContent = 'Pause trajectory';
    timer = setInterval(() => { $('minute').value = String(Math.min(+$('minute').max, +$('minute').value + 10)); drawMinute(); if (+$('minute').value >= +$('minute').max) stop(); }, 100);
  });
  on('network-step', 'click', () => { networkStage = (networkStage + 1) % 3; network(); });
  on('network-reset', 'click', () => { networkStage = 0; network(); });
  document.addEventListener('visibilitychange', () => { if (document.hidden) stop(); }, { signal: bindings.signal });
  matchMedia('(prefers-reduced-motion: reduce)').addEventListener('change', stop, { signal: bindings.signal });
  observer = new IntersectionObserver(entries => { if (!entries[0].isIntersecting) stop(); }); observer.observe($('floorplan'));
}
async function boot() {
  const ticket = ++pending; stop(); pair = null; $('review').hidden = true; $('retry').hidden = true;
  $('status').textContent = 'Checking frozen evidence…';
  try {
    const response = await fetch('data.sha256', { cache: 'no-store' });
    if (!response.ok) throw Error(`Evidence hash: HTTP ${response.status}`);
    const hash = (await response.text()).trim(); if (!/^[a-f0-9]{64}$/.test(hash)) throw Error('Invalid evidence hash.');
    const data = await checked('data.json', hash); if (ticket !== pending) return; index = data;
    const query = new URL(location.href).searchParams, defaults = index.primary_default;
    const valid = (key, values) => values.includes(Number(query.get(key))) ? Number(query.get(key)) : defaults[key];
    options('seed', index.seeds.map(s => [s, s]), valid('seed', index.seeds));
    options('horizon', index.horizons.map(h => [h, `${h} transitions / query`]), valid('horizon', index.horizons));
    options('method', names.map((n, i) => [i, n]), query.has('method') ? valid('method', [0, 1, 2, 3, 4]) : defaults.method);
    options('compare', names.map((n, i) => [i, n]), query.has('compare') ? valid('compare', [0, 1, 2, 3, 4]) : defaults.compare);
    overview(); network(); await loadPair();
  } catch (error) { if (ticket !== pending) return; $('status').textContent = `Study unavailable. ${error.message}`; $('retry').hidden = false; }
}
document.addEventListener('study:restore', () => { stop(); setup(); boot(); });
setup(); network(); boot();
