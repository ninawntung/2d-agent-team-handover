/* Demo bridge for the handover guide (logo-layout-guide.html). Not the service bridge.
   The Logo Layout Tool next to this file is an unmodified copy of Logo Agent/logo-layout-tool.html; it loads this file
   through its own <script src="logo-bridge.js"> hook. Here the tool runs as a demonstration only:
   - saving, exporting, downloads and folder access are switched off (the guide also loads it in a sandboxed iframe
     with no storage, download or pop-up rights);
   - the "folder" is a set of made-up sample logos drawn in memory (fictional names and marks, no real company);
   - the guide page drives the real controls step by step through postMessage and gets "done" back. */
(() => {
'use strict';
const parentWin = window.parent !== window ? window.parent : null;

/* ---------- 1. nothing is saved, exported or opened ---------- */
const note = text => setStatus(text);
saveSoon = function () {};                       // the tool's undo history wraps this and still records each step
saveSettings = async function () { note('Demo only: settings are not saved here'); };
saveOutput = async function () { note('Demo only: nothing is exported here'); return 'demo'; };
writeFile = async function () { throw new Error('Demo only'); };
idbSet = async function () {};
startTimer = function () {};
let loading = Promise.resolve();
$('#btnFolder').onclick = () => { loading = loadDemo(); return loading; };
$('#btnReconnect').hidden = true;
/* The tool only reads its browser store at start-up. If this browser has used the real tool from a file, keep that
   reading out of the demo: no "Reopen" button, and only the demo may set the reference image. */
const realRefSetFile = refSetFile; let demoRef = false;
refSetFile = function () { if (demoRef || arguments[0] == null) return realRefSetFile.apply(this, arguments); };
$('#dirInput').onchange = e => { e.target.value = ''; };
$('#btnSave').onclick = () => note('Demo only: in the real tool Save settings writes logo-layout.json');
$('#btnSvg').onclick = () => note('Demo only: in the real tool Export SVG saves the finished file');
$('#downloadSettings').onclick = () => note('Demo only: Download settings is switched off here');
$('#importSettings').onclick = () => note('Demo only: Load settings is switched off here');
$('#afPick').onclick = () => note('Demo only: adding files is switched off here');
$('#refLoad').onclick = () => loadBackdrop();
const page = $('#page');
page.setPointerCapture = () => {}; page.releasePointerCapture = () => {};   // lets scripted pointer events use the real drag code

/* ---------- 2. fictional sample logos (shapes and proportions like a real sponsor set) ---------- */
const P = 'Platinum Partner', K = 'Keystone Partners', W = 'Wine Partner', V = 'Venue Partner';
const SPEC = [
  ['1_' + P, [['01_Sample Harbour Group', 'svg', 'word', 4.49, '#1f4e8c', 'SAMPLE HARBOUR', 'GROUP']]],
  ['2_' + K, [
    ['01_Example North Studio', 'png', 'word', 4.7, '#2b2f36', 'EXAMPLE NORTH', 'STUDIO'],
    ['02_Sample Cedar Works', 'svg', 'stack', 1.41, '#2f7d4f', 'SAMPLE CEDAR', 'WORKS'],
    ['03_Example Lumen', 'jpg', 'icon', 3.36, '#c2410c', 'EXAMPLE', 'LUMEN'],
    ['04_Sample Orbit', 'svg', 'round', 1.09, '#6d28d9', 'SAMPLE', 'ORBIT'],
    ['05_Example Kite', 'png', 'icon', 2.75, '#0e7490', 'EXAMPLE', 'KITE & CO'],
    ['06_Sample Meridian', 'svg', 'word', 3.88, '#334155', 'SAMPLE MERIDIAN', 'BUILD'],
    ['07_Example Tessera', 'svg', 'icon', 2.93, '#b91c1c', 'EXAMPLE', 'TESSERA'],
    ['08_Sample Circle', 'png', 'badge', 1.0, '#0f766e', 'SAMPLE', 'CIRCLE'],
    ['09_Example Bluepoint', 'svg', 'word', 3.57, '#1d4ed8', 'EXAMPLE BLUEPOINT', 'DESIGN'],
    ['10_Sample Stone', 'jpg', 'stack', 2.1, '#57534e', 'SAMPLE STONE', 'PARTNERS']]],
  ['3_' + W, [['01_Example Vine', 'svg', 'tall', 0.77, '#7f1d1d', 'EXAMPLE', 'VINE CELLARS']]],
  ['4_' + V, [['01_Sample Hall', 'svg', 'stack', 1.3, '#0f172a', 'SAMPLE HALL', 'VENUE']]]
];
const FONT = 'Arial, Helvetica, sans-serif';
const txt = (x, y, s, size, w, fill, weight, anchor = 'start', ls = 0) =>
  `<text x="${x}" y="${y}" font-family="${FONT}" font-size="${size}" font-weight="${weight}" fill="${fill}" text-anchor="${anchor}" letter-spacing="${ls}" textLength="${w}" lengthAdjust="spacingAndGlyphs">${esc(s)}</text>`;
function drawLogo(kind, ratio, c, t1, t2) {
  const H = 200, Wd = Math.round(H * ratio); let b = '';
  if (kind === 'word') {            // wide wordmark with a small square mark
    b = `<rect x="0" y="40" width="120" height="120" rx="22" fill="${c}"/><path d="M28 132 L92 68 L92 132 Z" fill="#fff"/>` +
        txt(146, 118, t1, 86, Wd - 150, c, 700) + txt(148, 172, t2, 34, Math.min(220, Wd - 150), c, 400, 'start', 6);
  } else if (kind === 'icon') {     // icon plus two lines of text
    b = `<circle cx="90" cy="100" r="86" fill="${c}"/><path d="M50 128 L90 52 L130 128 Z" fill="#fff"/>` +
        txt(200, 92, t1, 62, Wd - 205, '#222', 700) + txt(200, 160, t2, 62, Wd - 205, c, 700);
  } else if (kind === 'stack') {    // emblem above a stacked name
    const m = Math.round(Wd / 2);
    b = `<path d="M${m} 4 L${m + 52} 34 L${m + 52} 94 L${m} 124 L${m - 52} 94 L${m - 52} 34 Z" fill="${c}"/><circle cx="${m}" cy="64" r="22" fill="#fff"/>` +
        txt(m, 166, t1, 40, Wd - 16, c, 700, 'middle') + txt(m, 196, t2, 24, Math.min(Wd - 40, 150), '#555', 400, 'middle', 4);
  } else if (kind === 'round') {    // round emblem with side rules
    const m = Math.round(Wd / 2);
    b = `<circle cx="${m}" cy="100" r="96" fill="none" stroke="${c}" stroke-width="12"/><circle cx="${m}" cy="100" r="70" fill="${c}"/>` +
        txt(m, 96, t1, 30, 104, '#fff', 700, 'middle') + txt(m, 128, t2, 26, 90, '#fff', 400, 'middle');
  } else if (kind === 'badge') {    // square badge
    b = `<rect x="0" y="0" width="${Wd}" height="200" rx="40" fill="${c}"/><circle cx="100" cy="66" r="30" fill="none" stroke="#fff" stroke-width="10"/>` +
        txt(100, 140, t1, 34, 140, '#fff', 700, 'middle') + txt(100, 178, t2, 30, 120, '#fff', 400, 'middle');
  } else {                           // tall stacked mark
    const m = Math.round(Wd / 2), g = [[0, 0], [-22, 0], [22, 0], [-11, 20], [11, 20], [0, 40]];
    b = `<path d="M${m} 6 C ${m + 30} 6 ${m + 36} 30 ${m + 8} 40 Z" fill="#3f6212"/>` + g.map(([dx, dy]) => `<circle cx="${m + dx}" cy="${62 + dy}" r="13" fill="${c}"/>`).join('') +
        txt(m, 150, t1, 30, Wd - 14, c, 700, 'middle') + txt(m, 186, t2, 20, Wd - 20, '#555', 400, 'middle', 2);
  }
  return { svg: `<svg xmlns="http://www.w3.org/2000/svg" width="${Wd}" height="${H}" viewBox="0 0 ${Wd} ${H}">${b}</svg>`, w: Wd, h: H };
}
async function toRaster(svg, w, h, type) {
  const url = URL.createObjectURL(new Blob([svg], { type: 'image/svg+xml' }));
  try {
    const img = await loadImg(url), k = 1.5, cv = document.createElement('canvas');
    cv.width = Math.round(w * k) + 40; cv.height = Math.round(h * k) + 40;
    const x = cv.getContext('2d');
    if (type === 'image/jpeg') { x.fillStyle = '#fff'; x.fillRect(0, 0, cv.width, cv.height); }
    x.drawImage(img, 20, 20, w * k, h * k);
    return await new Promise(res => cv.toBlob(res, type, 0.92));
  } finally { URL.revokeObjectURL(url); }
}
let files = null, backdrop = null;
async function buildFiles() {
  const out = [];
  for (const [folder, logos] of SPEC) {
    const list = [];
    for (const [base, ext, kind, ratio, colour, t1, t2] of logos) {
      const d = drawLogo(kind, ratio, colour, t1, t2), fn = base + '.' + ext;
      const blob = ext === 'svg' ? new Blob([d.svg], { type: 'image/svg+xml' }) : await toRaster(d.svg, d.w, d.h, ext === 'png' ? 'image/png' : 'image/jpeg');
      const file = new File([blob], fn, { type: blob.type, lastModified: 1765152000000 });
      const q = parseNum(base);
      list.push({ file, fname: fn, ext, num: q.num, name: q.name, sig: `${folder}/${fn}|${blob.size}|sample` });
    }
    const p = parseNum(folder); out.push({ folder, num: p.num, name: p.name, logos: list });
  }
  return out;
}
async function loadDemo() {
  if (!files) files = await buildFiles();
  S.source = 'demo'; S.dir = null; S.rootName = 'Sample logos'; S.canWrite = false;
  S.settings = defaultSettings();
  S.categories = files.map(c => ({ ...c, logos: c.logos.map(l => ({ ...l })) }));
  S.lastSig = signature(S.categories); S.sel.clear(); S.selected = null;
  await afterLoad();
}
async function backdropBlob() {     // a made-up event letterhead: navy bands, gold lines, white middle for the logos
  if (backdrop) return backdrop;
  const N = '#274c69', G = '#d8be83';
  const emblem = `<g transform="translate(120 100)"><circle r="54" fill="none" stroke="#fff" stroke-width="5"/>
<path d="M0 -36 L31 18 L-31 18 Z" fill="none" stroke="#fff" stroke-width="5" stroke-linejoin="round"/><circle cy="2" r="9" fill="${G}"/></g>`;
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1440" viewBox="0 0 1080 1440">
<rect width="1080" height="1440" fill="#ffffff"/><rect width="1080" height="200" fill="${N}"/><rect y="200" width="1080" height="6" fill="${G}"/>
<rect y="1385" width="1080" height="5" fill="${G}"/><rect y="1390" width="1080" height="50" fill="${N}"/>
<g fill="none" stroke="${G}" stroke-width="1.6" stroke-opacity=".75">
<path d="M0 150 Q60 170 88 200"/><path d="M0 172 Q32 182 50 200"/><line x1="20" y1="118" x2="20" y2="200"/><line x1="40" y1="176" x2="40" y2="200"/><line x1="50" y1="166" x2="50" y2="200"/>
<path d="M735 0 Q980 40 1038 200"/><line x1="1018" y1="60" x2="1018" y2="200"/><line x1="1030" y1="0" x2="1030" y2="200"/><line x1="1040" y1="100" x2="1040" y2="200"/>
<line x1="1050" y1="88" x2="1050" y2="200"/><line x1="1062" y1="84" x2="1062" y2="200"/><path d="M1030 112 L1080 70"/></g>
${emblem}<rect x="206" y="52" width="3" height="96" fill="#ffffff" fill-opacity=".8"/>
${txt(236, 108, 'SAMPLE EVENT 2026', 62, 520, '#ffffff', 700)}${txt(238, 146, 'ANNUAL DINNER · AN EXAMPLE BACKDROP', 22, 470, '#ffffff', 400, 'start', 4)}</svg>`;
  return backdrop = await toRaster(svg, 1080, 1440, 'image/png')
    .then(async b => { const img = await loadImg(URL.createObjectURL(b)); const cv = document.createElement('canvas'); cv.width = 1080; cv.height = 1440;
      cv.getContext('2d').drawImage(img, 20, 20, 1620, 2160, 0, 0, 1080, 1440); return new Promise(r => cv.toBlob(r, 'image/png')); });
}
async function loadBackdrop() {     // same steps as the tool's own file input, minus remembering the file
  const b = await backdropBlob(); demoRef = true; try { refSetFile(b, 'Sample event backdrop.png'); } finally { demoRef = false; } await pageFromImage();
}

/* ---------- 3. overlay: cursor, ring and a drag label ---------- */
const css = document.createElement('style');
css.textContent = `#btnReconnect{display:none!important}
#lgDemoCursor{position:fixed;left:640px;top:380px;width:26px;height:26px;z-index:99999;pointer-events:none;opacity:0;
filter:drop-shadow(0 2px 2px rgba(0,0,0,.35));transition:left .7s cubic-bezier(.45,0,.2,1),top .7s cubic-bezier(.45,0,.2,1),opacity .3s,transform .12s}
#lgDemoCursor.on{opacity:1}#lgDemoCursor.click{transform:scale(.8)}#lgDemoCursor path{fill:var(--lg-hi,#0c6b64);stroke:#fff;stroke-width:1.6;stroke-linejoin:round}
#lgDemoCursor.fast{transition:opacity .2s}
#lgDemoRing{position:fixed;z-index:99998;pointer-events:none;border:3px solid var(--lg-hi,#0c6b64);border-radius:10px;opacity:0;
box-shadow:0 0 0 6px color-mix(in srgb,var(--lg-hi,#0c6b64) 22%,transparent);transition:all .55s cubic-bezier(.22,1,.36,1)}
#lgDemoRing.on{opacity:1}#lgDemoRing.press{animation:lgPress .5s ease-out}#lgDemoRing.fast{transition:none}
@keyframes lgPress{from{box-shadow:0 0 0 0 color-mix(in srgb,var(--lg-hi,#0c6b64) 55%,transparent)}to{box-shadow:0 0 0 16px transparent}}
#lgDemoChip{position:fixed;z-index:99999;pointer-events:none;background:#fff;border:1px solid #c4c8d0;border-radius:8px;padding:3px 10px;font:600 12.5px system-ui,sans-serif;
box-shadow:0 6px 18px rgba(0,0,0,.18);opacity:0;transition:left .7s cubic-bezier(.45,0,.2,1),top .7s cubic-bezier(.45,0,.2,1),opacity .2s}#lgDemoChip.on{opacity:.95}`;
document.head.append(css);
const cursor = document.createElement('div'); cursor.id = 'lgDemoCursor'; cursor.setAttribute('aria-hidden', 'true');
cursor.innerHTML = '<svg viewBox="0 0 24 24" width="26" height="26"><path d="M4 2 L4 19 L8.6 14.6 L11.6 21.4 L14.6 20.1 L11.7 13.5 L18 13.4 Z"/></svg>';
const ringEl = document.createElement('div'); ringEl.id = 'lgDemoRing'; ringEl.setAttribute('aria-hidden', 'true');
const chip = document.createElement('div'); chip.id = 'lgDemoChip'; chip.setAttribute('aria-hidden', 'true');
document.body.append(cursor, ringEl, chip);

let run = 0, fast = false;
class Stop extends Error {}
const live = r => { if (r !== run) throw new Stop(); };
const wait = (ms, r) => new Promise((ok, no) => { if (fast) { r === run ? ok() : no(new Stop()); return; } setTimeout(() => r === run ? ok() : no(new Stop()), ms); });
const q = s => typeof s === 'string' ? document.querySelector(s) : s;
const centre = el => { const b = el.getBoundingClientRect(); return { x: b.left + b.width / 2, y: b.top + b.height / 2 }; };
function show(el) { el = q(el); if (!el) return null; const box = el.closest('aside,.inspector,#lgList,.stage'); if (box) el.scrollIntoView({ block: 'nearest', inline: 'nearest' }); return el; }
function ring(el, pad = 4) {
  el = q(el); if (!el) { ringEl.classList.remove('on'); return; }
  const b = el.getBoundingClientRect();
  Object.assign(ringEl.style, { left: b.left - pad + 'px', top: b.top - pad + 'px', width: b.width + 2 * pad + 'px', height: b.height + 2 * pad + 'px' });
  ringEl.classList.add('on');
}
async function point(target, r, opts = {}) {      // move the cursor to an element (or {x,y}); ring it unless told not to
  const el = target && target.nodeType ? show(target) : (typeof target === 'string' ? show(target) : null);
  const p = el ? centre(el) : target;
  if (!p) return null;
  cursor.style.left = (p.x + (opts.dx || 0)) + 'px'; cursor.style.top = (p.y + (opts.dy || 0)) + 'px'; cursor.classList.add('on');
  if (el && opts.ring !== false) ring(el, opts.pad);
  await wait(opts.ms || 800, r);
  return el;
}
async function press(r) { cursor.classList.add('click'); ringEl.classList.remove('press'); void ringEl.offsetWidth; ringEl.classList.add('press'); await wait(140, r); cursor.classList.remove('click'); }
async function click(sel, r, opts) { const el = await point(sel, r, opts); live(r); await press(r); el.click(); await wait(opts && opts.after || 500, r); return el; }
async function type(sel, value, r) {
  let el = await point(sel, r); live(r); await press(r); el.value = '';
  for (const ch of value) { el.value += ch; el.dispatchEvent(new Event('input', { bubbles: true })); await wait(fast ? 0 : 140, r); }
  el.dispatchEvent(new Event('change', { bubbles: true })); el.blur(); await wait(500, r);
}
function choose(sel, value) { const el = q(sel); el.value = value; el.dispatchEvent(new Event('change', { bubbles: true })); }
const pe = (type, el, x, y, extra = {}) => el.dispatchEvent(new PointerEvent(type, { bubbles: true, cancelable: true, composed: true, pointerId: 1, pointerType: 'mouse', isPrimary: true, button: 0, buttons: type === 'pointerup' ? 0 : 1, clientX: x, clientY: y, ...extra }));
async function drag(el, from, to, r, steps = 14) {  // scripted drag through the tool's own pointer handlers
  cursor.style.left = from.x + 'px'; cursor.style.top = from.y + 'px'; await wait(250, r);
  pe('pointerdown', el, from.x, from.y); cursor.classList.add('click');
  cursor.classList.add('fast');
  for (let i = 1; i <= steps; i++) {
    const x = from.x + (to.x - from.x) * i / steps, y = from.y + (to.y - from.y) * i / steps;
    cursor.style.left = x + 'px'; cursor.style.top = y + 'px'; pe('pointermove', page, x, y); await wait(fast ? 0 : 45, r);
  }
  pe('pointerup', page, to.x, to.y); cursor.classList.remove('click', 'fast'); await wait(400, r);
}
async function carry(label, from, to, r) {         // shows the category being dragged (the drop itself uses the tool's own drop code)
  chip.textContent = '⠿ ' + label; chip.style.transition = 'none'; chip.style.left = from.x + 14 + 'px'; chip.style.top = from.y + 10 + 'px';
  cursor.style.left = from.x + 'px'; cursor.style.top = from.y + 'px'; await wait(300, r);
  void chip.offsetWidth; chip.style.transition = ''; chip.classList.add('on'); cursor.classList.add('click');
  chip.style.left = to.x + 14 + 'px'; chip.style.top = to.y + 10 + 'px'; cursor.style.left = to.x + 'px'; cursor.style.top = to.y + 'px';
  await wait(900, r); cursor.classList.remove('click'); chip.classList.remove('on');
}
const menu = label => [...document.querySelectorAll('.inspector > details.tool-menu')].find(d => d.querySelector('summary').textContent === label);
async function openMenu(label, r) { const d = menu(label); if (!d.open) await click(d.querySelector('summary'), r, { after: 400 }); return d; }
const catSel = (attr, name) => `[${attr}="${CSS.escape(name)}"]`;
const img = key => document.querySelector(`#page image[data-key="${CSS.escape(key)}"]`);

/* ---------- 4. the steps: state before each step, then the action ---------- */
function closeAll() {
  document.querySelectorAll('details.tool-menu[open],details.file-menu[open],#lgList details[open]').forEach(d => d.open = false);
  lgOpen.clear(); const h = $('#helpDialog'); if (h && h.open) h.close();
  $('#btnMoveAll').classList.remove('on'); document.body.classList.remove('move-all'); $('#btnMoveAll').setAttribute('aria-pressed', 'false');
  $('#reportBox').open = false; $('aside').scrollTop = 0; $('.inspector').scrollTop = 0;
}
function emptyState() {
  S.categories = []; S.source = 'none'; S.rootName = ''; S.settings = defaultSettings(); S.sel.clear(); S.selected = null;
  if (REF.url) refSetFile(null);
  syncControls(); renderCats(); render(); ['#btnSave', '#btnSvg'].forEach(s => $(s).disabled = true); setStatus('No folder loaded');
}
/* What each finished step leaves behind, so a later step starts where the previous one ended. */
const SPACE = { gap: 40, rows: 24 }, HEAD = { fontFamily: 'Times New Roman', fontStyle: 'bold', size: 22, color: '#274c69', export: true };
const AFTER = {
  4: () => { migrateCategoryScale(); S.settings.scale.categoryBaseline[K] = 40; S.settings.scale.categoryBaseline[V] = 35; },
  5: () => { S.settings.cats[K].perRow = '3,4,3'; },
  6: () => { S.settings.selectionGroups = [{ id: 'sample-group', name: 'Group 1', color: '#3974ba', members: [W, V] }]; writeCategoryGroup([W, V]); },
  9: () => choose('#pagePreset', 'IG post 1080 × 1440'),
  10: async () => { await loadBackdrop(); S.settings.offset = { x: 0, y: 80 }; },
  11: () => { S.settings.gap = SPACE.gap; S.settings.spaceY = SPACE.rows; },
  12: () => { S.settings.cats[P].label = '白金伙伴 Platinum Partner'; Object.assign(S.settings.heading, HEAD); }
};
async function applyUpTo(n) {
  for (let i = 1; i < n; i++) if (AFTER[i]) await AFTER[i]();
  ensureCatSettings(); syncControls(); renderCats(); render();
}
async function setup(n) {
  closeAll(); ring(null); chip.classList.remove('on');
  if (n <= 2) { emptyState(); if (n === 2) { await loadDemo(); } return; }
  if (REF.url) refSetFile(null);
  await loadDemo(); await applyUpTo(n);
  if (window.LayoutHistory) LayoutHistory.reset();
}
const STEPS = {
  1: async r => {                                   // open the tool: the empty page, Help
    await wait(500, r); await click('#btnHelp', r, { after: 1600 });
    await point('#helpDialog .help-body', r, { ms: 1400 });
    await click('[data-help-close]', r); await point('#emptyOpen', r, { ms: 900 });
  },
  2: async r => {                                   // open the folder
    emptyState(); await wait(300, r); await click('#btnFolder', r, { after: 300 }); await loading; live(r); await wait(900, r);
    await point('#status', r, { ms: 1200 }); await point('#lgList', r, { ms: 1200 });
  },
  3: async r => {                                   // show / hide
    await click(catSel('data-category-visible', V), r, { after: 1300 });
    await click(catSel('data-category-visible', V), r, { after: 900 });
    const d = document.querySelector(catSel('data-lgcat', K)); await point(d.querySelector('summary .nm'), r); live(r); await press(r);
    lgOpen.add(K); d.open = true; await wait(700, r);
    const box = document.querySelector(catSel('data-lg', K + '/Example Kite'));
    await click(box, r, { after: 1300 });
    await click(document.querySelector(catSel('data-lg', K + '/Example Kite')), r, { after: 800 });
  },
  4: async r => {
    await type(catSel('data-category-scale', K), '40', r); await point('#page', r, { ms: 1300 });
    await type(catSel('data-category-scale', V), '35', r); await point('#page', r, { ms: 1300 });
  },
  5: async r => {
    await type(catSel('data-row', K), '2', r); await point('#page', r, { ms: 1800 });
    await type(catSel('data-row', K), '3,4,3', r); await point('#page', r, { ms: 1800 });
  },
  6: async r => {
    await click('#addSelectionGroup', r, { after: 900 });
    const gid = selectionGroups()[0].id, target = () => centre(document.querySelector(`[data-group-container="${gid}"]`));
    for (const name of [W, V]) {
      const grip = show(catSel('data-row-grip', name)); await point(grip, r, { ms: 600 });
      await carry(name, centre(grip), target(), r); live(r); assignSelectionGroup(name, gid); await wait(600, r);
    }
    const wSum = document.querySelector(catSel('data-lgcat', W) + ' > summary'), b = wSum.getBoundingClientRect();
    const grip = show(catSel('data-row-grip', V)); await point(grip, r, { ms: 500 });
    await carry(V, centre(grip), { x: b.right - 30, y: b.top + b.height / 2 }, r); live(r); handleCategoryDrop(V, W, 'right');
    await wait(500, r); await point('#page', r, { ms: 1500 });
  },
  7: async r => {                                   // one logo: click, wheel, drag, reset
    const key = K + '/Example Lumen'; let el = img(key); let p = centre(el);
    await point(p, r, { ring: false }); live(r); await press(r);
    pe('pointerdown', el, p.x, p.y); pe('pointerup', page, p.x, p.y); await wait(700, r);
    for (let i = 0; i < 7; i++) { el = img(key); p = centre(el); el.dispatchEvent(new WheelEvent('wheel', { bubbles: true, cancelable: true, deltaY: -100, clientX: p.x, clientY: p.y })); await wait(fast ? 0 : 160, r); }
    await wait(600, r); el = img(key); p = centre(el);
    await drag(el, p, { x: p.x + 46, y: p.y - 26 }, r); await wait(700, r);
    await click('#btnClearEdits', r, { after: 900 }); await click('#btnClearSelection', r, { after: 300 });
  },
  8: async r => {                                   // Move all
    await click('#btnMoveAll', r, { after: 600 }); ring('#btnMoveAll');      // the ring stays on Move all while dragging
    const b = page.getBoundingClientRect(), from = { x: b.left + b.width / 2, y: b.top + b.height * 0.45 };
    await point(from, r, { ring: false, ms: 600 }); live(r); ring('#btnMoveAll');
    await drag(page, from, { x: from.x, y: from.y + b.height * 0.12 }, r, 18); ring('#btnMoveAll'); await wait(900, r);
    await click('#btnMoveAll', r, { after: 700 }); ring('#btnMoveAll');
    await openMenu('Position', r); await point('#offY', r, { ms: 1300 });
    await click('#offReset', r, { after: 900 });
  },
  9: async r => {                                   // page setup
    await openMenu('Page setup', r); await point('#pagePreset', r, { ms: 700 }); live(r); await press(r);
    choose('#pagePreset', 'IG post 1080 × 1440'); await wait(1000, r);
    await point($('#pageW').closest('.row'), r, { ms: 1100 }); await point('#page', r, { ms: 1100 });
  },
  10: async r => {                                  // reference image, then move all into the empty area
    await openMenu('Reference image', r); await click('#refLoad', r, { after: 1300 });
    await point('#page', r, { ms: 1100 }); await openMenu('Position', r);
    await type('#offY', '80', r); await point('#page', r, { ms: 1300 });
  },
  11: async r => {                                  // spacing: the gaps between logos and between rows
    await openMenu('Spacing', r); await point($('#gap').closest('section'), r, { ms: 900 });
    await type('#gap', String(SPACE.gap), r); await point('#page', r, { ms: 1300 });
    await type('#spaceY', String(SPACE.rows), r); await point('#page', r, { ms: 1300 });
  },
  12: async r => {                                  // headings: wording, font, size, colour, export
    const d = document.querySelector(catSel('data-lgcat', P)); lgOpen.add(P); d.open = true; await wait(300, r);
    await type(catSel('data-category-heading', P), '白金伙伴 Platinum Partner', r); await point('#page', r, { ms: 900 });
    await openMenu('Headings', r); await point($('#headShow').closest('label'), r, { ms: 700 });
    await type('#headFont', HEAD.fontFamily, r);
    await point('#headStyle', r, { ms: 500 }); live(r); await press(r); choose('#headStyle', HEAD.fontStyle); await wait(600, r);
    await type('#headSize', String(HEAD.size), r);
    await type('#headColorHex', HEAD.color, r); await point('#page', r, { ms: 1100 });
    await click('#headExport', r, { after: 900 });
  },
  13: async r => {                                  // undo
    await type(catSel('data-row', K), '2', r); await point('#page', r, { ms: 1400 });
    await click('#undoLayout', r, { after: 1300 }); await point('#redoLayout', r, { ms: 800 });
  },
  14: async r => { await click('#reportSum', r, { after: 700 }); await point('#report', r, { ms: 1800 }); },
  15: async r => {                                  // save and export: shown, but switched off in this demo
    await click('header .file-menu > summary', r, { after: 600 }); await point('header .file-actions', r, { ms: 1500 });
    $('header .file-menu').open = false; await point('#status', r, { ms: 900 });
    await click('#btnSvg', r, { after: 900 }); await point('#status', r, { ms: 1100 });
  }
};
async function go(n, mode) {
  const r = ++run; fast = mode === 'final';
  [cursor, ringEl].forEach(e => e.classList.toggle('fast', fast));
  if (fast) cursor.classList.remove('on');
  try {
    await setup(n); live(r);
    await wait(fast ? 0 : 500, r);
    await STEPS[n](r);
    if (fast) cursor.classList.remove('on');
    parentWin && parentWin.postMessage({ lg: 'done', step: n }, '*');
  } catch (e) { if (!(e instanceof Stop)) { console.error(e); parentWin && parentWin.postMessage({ lg: 'error', step: n, message: String(e && e.message || e) }, '*'); } }
}
window.addEventListener('message', e => {
  if (!parentWin || e.source !== parentWin || !e.data || e.data.lg !== 'go') return;
  if (e.data.hi) document.documentElement.style.setProperty('--lg-hi', e.data.hi);
  go(+e.data.step, e.data.mode);
});
window.LogoGuideDemo = { go, steps: Object.keys(STEPS).length };
emptyState();
parentWin && parentWin.postMessage({ lg: 'ready' }, '*');
})();
