// Affinity execute_script: dump every prop image's artwork mask for diecut.py.
// Edit DOC_SESSION, PROP_PATTERN and DIR before running. Affinity can only write on the Desktop.
const DOC_SESSION = '<doc.sessionUuid>';
const PROP_PATTERN = /^Prop_/;          // top-level groups that each hold one prop image
const DIR = 'C:/Users/<USERNAME>/Desktop/_diecut_tmp'; // replace <USERNAME> with this PC's Windows user name

const {Document} = require('/document.js');
const {File, FileSystemApi} = require('/fs.js');
const {Buffer} = require('/buffer.js');
const doc = [...Document.all].find(d => d.sessionUuid === DOC_SESSION);
try { FileSystemApi.createDirectory(DIR); } catch (e) {}
try { FileSystemApi.createDirectory(DIR + '/out'); } catch (e) {}
const meta = [];
for (const c of doc.spreads.at(0).children) {
  if (!PROP_PATTERN.test(c.description)) continue;
  for (const k of c.children) {
    if (k.storyInterface || !k.rasterInterface) continue;
    const ri = k.rasterInterface, W = ri.width, H = ri.height;
    const step = Math.max(1, Math.ceil(Math.max(W, H) / 2000));   // keep masks <= 2000 px
    const w = Math.floor(W / step), h = Math.floor(H / step);
    const u = new Uint8Array(ri.createCompatibleBuffer(true).buffer);
    const hb = Buffer.utf8(`P5\n${w} ${h}\n255\n`);
    const buf = Buffer.create(hb.length + w * h), a = buf.array, ha = hb.array;
    for (let i = 0; i < hb.length; i++) a[i] = ha[i];
    let o = hb.length;
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
      const i = ((y * step) * W + x * step) * 4, al = u[i + 3];
      // 255 = ink, 128 = opaque near-white, 0 = transparent
      a[o++] = (al >= 128 && !(u[i] > 235 && u[i + 1] > 235 && u[i + 2] > 235)) ? 255 : (al >= 128 ? 128 : 0);
    }
    const f = File.create(DIR + '/' + c.description + '.pgm', 'wb'); f.write(buf, buf.length); f.flush(); f.close();
    const b = k.getExactSpreadBaseBox();
    meta.push({name: c.description, W, H, step, w, h, box: [b.x, b.y, b.width, b.height]});
  }
}
const mf = File.create(DIR + '/meta.json', 'wb'); mf.writeString(JSON.stringify({dpi: doc.dpi, meta})); mf.close();
console.log('dumped', meta.length);
