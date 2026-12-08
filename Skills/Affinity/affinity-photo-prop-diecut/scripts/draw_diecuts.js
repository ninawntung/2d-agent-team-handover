// Affinity execute_script: replace the red die-cut lines with the ones in diecut.json.
// Each line goes inside its prop group as `Diecut_<suffix>`, red, 0.5 pt, no fill. Old Diecut_* lines are deleted.
const DOC_SESSION = '<doc.sessionUuid>';
const PROP_PATTERN = /^Prop_/;
const JSON_PATH = 'C:/Users/<USERNAME>/Desktop/_diecut_tmp/out/diecut.json'; // replace <USERNAME> with this PC's Windows user name

const {Document} = require('/document.js');
const {File} = require('/fs.js');
const {CurveBuilder, PolyCurve} = require('/geometry.js');
const {PolyCurveNodeDefinition} = require('/nodes.js');
const {FillDescriptor} = require('/fills.js');
const {Colour} = require('/colours.js');
const {LineStyleDescriptor} = require('/linestyle.js');
const {AddChildNodesCommandBuilder, DocumentCommand} = require('/commands.js');
const {Selection} = require('/selections.js');
const doc = [...Document.all].find(d => d.sessionUuid === DOC_SESSION);
const buf = File.readAll(JSON_PATH), arr = buf.array;
let s = ''; for (let i = 0; i < buf.length; i++) s += String.fromCharCode(arr[i]);
const data = JSON.parse(s);

const del = Selection.createEmpty(doc); let nd = 0;
for (const c of doc.spreads.at(0).children) if (PROP_PATTERN.test(c.description))
  for (const k of c.children) if (/^Diecut_/.test(k.description)) { del.addNode(k); nd++; }
if (nd) doc.executeCommand(DocumentCommand.createDeleteSelection(del));

const red = FillDescriptor.createSolid(Colour.createRGBA8({r: 255, g: 0, b: 0, alpha: 255}));
const wPx = 0.5 * doc.dpi / 72;   // 0.5 pt
let made = 0;
for (const c of doc.spreads.at(0).children) {
  const cs = data[c.description]; if (!cs) continue;
  const cb = CurveBuilder.create(), n = cs.length;
  cb.beginXY(cs[0][3][0], cs[0][3][1]);
  for (let j = 1; j <= n; j++) {
    const q = cs[j % n];
    cb.lineToXY(q[0][0], q[0][1]);
    cb.addBezierXY(q[1][0], q[1][1], q[2][0], q[2][1], q[3][0], q[3][1]);
  }
  cb.close();
  const pc = PolyCurve.create(); pc.addCurve(cb.createCurve());
  const def = PolyCurveNodeDefinition.create(pc, FillDescriptor.createNone(), red,
    LineStyleDescriptor.createDefault(wPx), FillDescriptor.createNone());
  const b = AddChildNodesCommandBuilder.create(); b.setInsertionTarget(c); b.addPolyCurveNode(def);
  const cmd = b.createCommand(false); doc.executeCommand(cmd);
  cmd.newNodes[0].descriptionInterface.setUserDescription('Diecut_' + c.description.replace(PROP_PATTERN, ''));
  made++;
}
doc.executeCommand(DocumentCommand.createSetSelection(Selection.createEmpty(doc)));
console.log('deleted', nd, 'made', made);
