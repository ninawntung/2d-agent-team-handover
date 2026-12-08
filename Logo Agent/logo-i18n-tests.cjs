// 中文 / English interface test. Runs the HTML from a temporary copy in a headless Edge/Chrome with a
// fresh profile and the built-in sample logos only. It never opens a visible window, never contacts
// the Logo Tool service and never touches client folders.
//   runtime\node.exe logo-i18n-tests.cjs [--expect-default zh|en] [--shots <folder>]
const fs = require('node:fs'), path = require('node:path'), os = require('node:os'), cp = require('node:child_process'), assert = require('node:assert/strict');
const arg = n => { const i = process.argv.indexOf(n); return i > 0 ? process.argv[i + 1] : null; };
const html = path.join(__dirname, 'logo-layout-tool.html'), shots = arg('--shots');
const declared = (fs.readFileSync(html, 'utf8').match(/const UI_LANG_DEFAULT = "(zh|en)";/) || [])[1];
const expected = arg('--expect-default') || declared;
const sleep = ms => new Promise(r => setTimeout(r, ms));
const ALLOWED = /\b(SVG|PNG|JPG|JPEG|PDF|PSD|HEX|RRGGBB|mm|px|pt|Ctrl|Shift|Esc|Z|Y|L|G|X|A[345]|Letter|IG|Instagram|Chrome|Edge|Per row|AM|PM|logo-layout\.json|LogoService\.pending)\b/g;

async function main() {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'logo-i18n-'));
  fs.copyFileSync(html, path.join(tmp, 'logo-layout-tool.html'));   // the bridge stays inactive on file://
  const profile = path.join(tmp, 'profile');
  const browser = ['C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Google/Chrome/Application/chrome.exe', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge'].find(fs.existsSync);
  if (!browser) throw Error('Microsoft Edge or Google Chrome is required');
  const child = cp.spawn(browser, ['--headless=new', '--disable-gpu', '--no-first-run', '--no-default-browser-check', '--lang=en-US', '--remote-debugging-port=0', '--user-data-dir=' + profile, 'about:blank'], { windowsHide: true, stdio: 'ignore' });
  let socket; const checks = [];
  try {
    let port; for (let i = 0; i < 150 && !port; i++) { try { port = fs.readFileSync(path.join(profile, 'DevToolsActivePort'), 'utf8').split('\n')[0]; } catch { await sleep(100); } }
    if (!port) throw Error('Renderer did not start');
    const targets = await (await fetch('http://127.0.0.1:' + port + '/json')).json();
    socket = new WebSocket(targets.find(x => x.type === 'page').webSocketDebuggerUrl);
    await new Promise((r, j) => { socket.onopen = r; socket.onerror = j; });
    let id = 0; const pending = new Map();
    socket.onmessage = e => { const b = JSON.parse(e.data); if (pending.has(b.id)) { pending.get(b.id)(b); pending.delete(b.id); } };
    const cdp = (method, params = {}) => new Promise((resolve, reject) => { const n = ++id; const t = setTimeout(() => { pending.delete(n); reject(Error('Timed out: ' + method)); }, 30000); pending.set(n, b => { clearTimeout(t); b.error ? reject(Error(b.error.message)) : resolve(b.result); }); socket.send(JSON.stringify({ id: n, method, params })); });
    const ev = async expression => { const b = await cdp('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true }); if (b.exceptionDetails) throw Error(expression.slice(0, 80) + ': ' + JSON.stringify(b.exceptionDetails.exception?.description || b.exceptionDetails.text)); return b.result.value; };
    await cdp('Emulation.setDeviceMetricsOverride', { width: 1600, height: 1000, deviceScaleFactor: 1, mobile: false });
    const url = 'file:///' + path.join(tmp, 'logo-layout-tool.html').replace(/\\/g, '/');
    const open = async () => { await cdp('Page.navigate', { url }); for (let i = 0; i < 100; i++) { await sleep(100); if (await ev('!!window.LogoI18n && document.readyState === "complete"')) return; } throw Error('Page did not load'); };
    await cdp('Page.enable'); await open();

    // 1. Default language of this copy (nothing stored yet)
    assert.equal(await ev('localStorage.getItem("logoLayout:uiLang")'), null);
    assert.equal(await ev('LogoI18n.lang'), expected, `default language should be ${expected}`);
    assert.equal(declared, expected);
    assert.equal(await ev('document.documentElement.lang'), expected === 'zh' ? 'zh-HK' : 'en');
    checks.push(`Default language with nothing stored is ${expected} (UI_LANG_DEFAULT = "${declared}")`);

    // 2. Load the built-in sample and reach every panel state
    await ev('document.querySelector("#emptySample").click()');
    for (let i = 0; i < 100 && !(await ev('!!(S.layout && S.layout.blocks.length)')); i++) await sleep(100);
    const prepare = `(async () => {
      document.querySelectorAll("details.tool-menu, details.lgcat, #reportBox, .file-menu").forEach(d => d.open = true);
      if (document.querySelector("#newCatBox").hidden) document.querySelector("#btnNewCat").click();
      if (!document.querySelector("[data-group-container]")) document.querySelector("#addSelectionGroup").click();
      const k = S.layout.blocks[0].rows[0][0].key; S.sel = new Set([k]); S.selected = k; render();
      document.querySelector("#btnMoveAll").click(); document.querySelector("#btnMoveAll").click();
      await new Promise(r => setTimeout(r, 300));
    })()`;
    await ev(prepare);

    const english = async () => ev(`(() => {
      const data = new Set([S.rootName, ...S.categories.flatMap(c => [c.name, c.folder, c.sourceName, catLabel(c), ...c.logos.flatMap(l => [l.name, l.fname])]), ...(S.settings.selectionGroups || []).map(g => g.name)].filter(Boolean));
      const clean = s => { s = s.replace(/「[^」]*」/g, ""); for (const d of [...data].sort((a, b) => b.length - a.length)) s = s.split(d).join(""); return s.replace(${ALLOWED}, "").replace(/\\d+:\\d+:\\d+/g, ""); };
      const bad = [], skip = "#page, script, style, pre, #btnLang, .nm, .report td:not(.warn), #afCat option, #selCat option, #restoreCategory option, #ncRowWith option";
      const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); for (let n; (n = w.nextNode());) { const el = n.parentElement; if (el.closest(skip)) continue; if (/[A-Za-z]{2,}/.test(clean(n.nodeValue))) bad.push(n.nodeValue.trim()); }
      document.querySelectorAll("[title],[placeholder],[aria-label]").forEach(el => { if (el.closest("#page, #btnLang")) return; for (const a of ["title", "placeholder", "aria-label"]) { const v = el.getAttribute(a); if (v && !el.matches(".nm, [data-category-heading]") && /[A-Za-z]{2,}/.test(clean(v))) bad.push(a + "=" + v); } });
      if (/[A-Za-z]{2,}/.test(clean(document.title))) bad.push("title=" + document.title);
      return [...new Set(bad)];
    })()`);

    // 3. Switch, scan, and compare layout/export/state in both languages
    const snapshot = () => ev(`(async () => {
      let svg = ""; const keep = saveOutput; saveOutput = async (blob, name) => { svg = await blob.text(); return name; };
      try { await exportSvg(); } finally { saveOutput = keep; }
      return { settings: JSON.stringify(S.settings), layout: JSON.stringify(S.layout.blocks.map(b => b.rows.map(r => r.map(it => [it.key, it.x, it.y, it.w, it.h])))) + JSON.stringify(S.layout.pg), svg, history: JSON.stringify(LayoutHistory.counts()), sel: [...S.sel].join("|"), preset: document.querySelector("#pagePreset").value, zoom: document.querySelector("#zoom").value };
    })()`);
    await ev('document.querySelector("#gap").value = 9; document.querySelector("#gap").dispatchEvent(new Event("change", {bubbles: true}))');   // one undoable edit
    await sleep(200);
    const setLang = async want => { if (await ev('LogoI18n.lang') !== want) await ev('document.querySelector("#btnLang").click()'); await sleep(150); assert.equal(await ev('LogoI18n.lang'), want); };
    await setLang('en'); const en = await snapshot();
    await setLang('zh'); const zh = await snapshot();
    assert.equal(await ev('localStorage.getItem("logoLayout:uiLang")'), 'zh');
    await setLang('en'); assert.equal(await ev('localStorage.getItem("logoLayout:uiLang")'), 'en');
    assert.equal(await ev('document.querySelector("#btnSvg").textContent'), 'Export SVG');
    await setLang('zh'); assert.equal(await ev('document.querySelector("#btnSvg").textContent'), '匯出 SVG');
    checks.push('Switch toggles 中文 ⇄ English and stores the choice in this browser');
    for (const k of ['settings', 'layout', 'svg', 'preset', 'zoom']) assert.equal(zh[k], en[k], k + ' differs between languages');
    assert(en.svg.startsWith('<?xml') && en.svg.length > 1000);
    checks.push(`Layout, settings and exported SVG identical in both languages (SVG ${en.svg.length} bytes)`);
    assert.equal(zh.history, en.history); assert.equal(zh.sel, en.sel); assert.notEqual(JSON.parse(en.history).undo, 0);
    checks.push('Switching keeps undo history ' + en.history + ' and the current selection');

    await ev(prepare);
    await ev('document.querySelector("#lgList").insertAdjacentHTML("beforeend", "<b id=probe>Probe text</b>")');
    assert.deepEqual(await english(), ['Probe text'], 'scanner must catch untranslated text');
    await ev('document.querySelector("#probe").remove()');
    assert.equal(await ev('!document.querySelector("#newCatBox").hidden && !!document.querySelector("#report table")'), true, 'panels reached');
    const left = [];
    for (const tab of ['start', 'arrange', 'save', 'keys']) {
      await ev(`document.querySelector("#btnHelp").click(); document.querySelector('[data-help-tab="${tab}"]').click()`);
      await sleep(80); left.push(...await english()); await ev('document.querySelector("#helpDialog").close()');
    }
    await ev('setStatus("Demo · 4 categories · 17 logos · updated 10:00:00"); document.querySelector("#ncAdd").click()'); await sleep(80);
    left.push(...await english());
    const unique = [...new Set(left)];
    assert.deepEqual(unique, [], 'English left in 中文 mode: ' + JSON.stringify(unique));
    assert.match(await ev('document.querySelector("#status").textContent'), /個類別/);
    await ev('setStatus("Settings loaded")'); await sleep(50);
    assert.deepEqual(await ev('[document.querySelector("#status").textContent, document.querySelector("#status").className]'), ["已載入設定", "status is-ok"]);
    await ev('setStatus("Save failed — Asset read failed")'); await sleep(50);
    assert.deepEqual(await ev('[document.querySelector("#status").textContent, document.querySelector("#status").className]'), ["儲存失敗 — 讀取素材失敗", "status is-warn"]);
    checks.push("Status dot colour (green/amber) still follows the message in 中文 mode");
    checks.push('No leftover English UI text in 中文 mode (all panels, menus, help tabs, size table, status, hints, titles and aria-labels scanned)');
    assert.equal(await ev('[...document.querySelectorAll(".lgcat .nm")].every(n => /[A-Za-z]/.test(n.textContent))'), true);
    checks.push('Category and logo names left as written');

    // 4. Remembered choice survives a reload; scripts' id/data-attribute hooks unchanged
    await open(); assert.equal(await ev('LogoI18n.lang'), 'zh');
    for (const sel of ['#btnFolder', '#btnSvg', '#btnSave', '#pageW', '#gap', '#headShow', '#btnMoveAll', '#btnHelp', '#undoLayout', '#redoLayout', '#lgSearch', '#addSelectionGroup', '#deleteCheckedLayout', '#resetSelected']) assert(await ev(`!!document.querySelector("${sel}")`), sel);
    assert.equal(await ev('[...document.querySelector("#pagePreset").options].every(o => /^[\\x20-\\x7e×]+$/.test(o.value))'), true);
    checks.push('Choice remembered after reload; control ids and English option values unchanged');
    await ev('localStorage.removeItem("logoLayout:uiLang")'); await open(); assert.equal(await ev('LogoI18n.lang'), expected);
    checks.push('Clearing the stored choice returns to this copy\'s default');

    // 5. Screenshots (optional)
    if (shots) {
      fs.mkdirSync(shots, { recursive: true });
      await ev('document.querySelector("#emptySample").click()');
      for (let i = 0; i < 100 && !(await ev('!!(S.layout && S.layout.blocks.length)')); i++) await sleep(100);
      const shot = async name => { await sleep(300); const r = await cdp('Page.captureScreenshot', { format: 'png' }); fs.writeFileSync(path.join(shots, name), Buffer.from(r.data, 'base64')); };
      for (const l of ['zh', 'en']) {
        await setLang(l);
        await ev('document.querySelectorAll(".inspector details.tool-menu").forEach(d => d.open = false); document.querySelector("#helpDialog").open && document.querySelector("#helpDialog").close(); S.sel.clear(); S.selected = null; document.querySelector("#reportBox").open = false; render(); window.scrollTo(0,0)');
        await shot(`logo-tool-${l}-main.png`);
        await ev(`(() => { const ms = [...document.querySelectorAll(".inspector details.tool-menu")]; ms.forEach(d => d.open = false); for (const id of ["gap", "headShow"]) document.getElementById(id).closest("details").open = true; const sp = document.getElementById("gap").closest("details"); document.querySelector(".inspector").scrollTop = sp.offsetTop - 40; })()`);
        await shot(`logo-tool-${l}-properties-spacing-headings.png`);
        await ev('document.querySelectorAll(".inspector details.tool-menu").forEach(d => d.open = false); document.querySelector(".inspector").scrollTop = 0; document.querySelector("#btnHelp").click()');
        await shot(`logo-tool-${l}-help.png`);
        await ev('document.querySelector("#helpDialog").close()');
      }
      checks.push('Screenshots saved to ' + shots);
    }
    console.log(JSON.stringify({ passed: checks.length, checks }, null, 2));
  } finally {
    if (socket) socket.close(); child.kill();
    await sleep(800); try { fs.rmSync(tmp, { recursive: true, force: true }); } catch {}
  }
}
main().catch(e => { console.error('FAILED: ' + e.message); process.exitCode = 1; });
