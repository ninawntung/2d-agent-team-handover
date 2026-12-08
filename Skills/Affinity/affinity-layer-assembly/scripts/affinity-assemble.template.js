// GPT manifest assembly for Affinity (MCP execute_script).
// make_affinity_script.py replaces the PLAN placeholder below with data from assembly-plan.json:
//   {root, newDocument, canvas:{width,height,dpi}, groups:[{name, layers:[{name,file,frame,opacity,visible,rotation_deg}]}]}
// Groups and layers are listed back to front. Builds into Document.current unless newDocument is true.
const PLAN = __PLAN__;

const { Document, NewDocumentOptions } = require('/document.js');
const { AddChildNodesCommandBuilder, DocumentCommand } = require('/commands.js');
const { ContainerNodeDefinition, ImageNodeDefinition } = require('/nodes.js');
const { Bitmap } = require('/rasterobject.js');
const { RasterFormat } = require('affinity:raster');
const { UnitType } = require('affinity:common');
const { Transform } = require('/geometry.js');
const { Selection } = require('/selections.js');

let doc;
if (PLAN.newDocument) {
    const opts = NewDocumentOptions.createDefault();
    opts.units = UnitType.Pixel;
    opts.dpi = PLAN.canvas.dpi || 300;
    opts.width = PLAN.canvas.width;
    opts.height = PLAN.canvas.height;
    opts.rasterFormat = RasterFormat.RGBA8;
    doc = Document.create(opts);
} else {
    doc = Document.current;
}
const fmt = doc.format.value === 4 ? RasterFormat.CMYKA8 : RasterFormat.RGBA8;
const report = { session: doc.sessionUuid, size: [doc.widthPixels, doc.heightPixels], groups: [], errors: [] };

function add(target, fill) {
    const b = AddChildNodesCommandBuilder.create();
    b.setInsertionTarget(target);
    fill(b);
    const cmd = b.createCommand(false);
    doc.executeCommand(cmd);
    return cmd.newNodes[0];
}

function placeImage(group, layer) {
    const bm = Bitmap.loadFromFile(PLAN.root + '/' + layer.file, fmt);
    const def = ImageNodeDefinition.create(fmt);
    def.bitmap = bm;
    const img = add(group, b => b.addImageNode(def));
    if (!img) throw new Error('image node not created');
    const box = img.getExactSpreadBaseBox();
    const f = layer.frame;
    // Map the whole image box (transparent margins included) onto the frame.
    const xf = Transform.createTranslate(f.x, f.y)
        .multiply(Transform.createScale(f.width / box.width, f.height / box.height))
        .multiply(Transform.createTranslate(-box.x, -box.y));
    const sel = Selection.createEmpty(doc);
    sel.addNode(img);
    doc.executeCommand(DocumentCommand.createTransform(sel, xf));
    if (layer.visible === false) doc.executeCommand(DocumentCommand.createSetVisibility(sel, false));
    img.descriptionInterface.setUserDescription(layer.name);
    const got = img.getExactSpreadBaseBox();
    const err = Math.max(Math.abs(got.x - f.x), Math.abs(got.y - f.y),
        Math.abs(got.width - f.width), Math.abs(got.height - f.height));
    return { name: layer.name, bitmap: [bm.width, bm.height], nativeBox: [box.width, box.height],
             placed: [got.x, got.y, got.width, got.height].map(v => Math.round(v * 1000) / 1000),
             maxError: Math.round(err * 1000) / 1000 };
}

for (const g of PLAN.groups) {
    const before = doc.layers.length;
    const group = add(doc.currentSpread, b => b.addContainerNode(ContainerNodeDefinition.create(g.name)));
    if (!group || doc.layers.length !== before + 1) { report.errors.push('group not created: ' + g.name); continue; }
    const gr = { name: g.name, layers: [] };
    for (const layer of g.layers) {
        try { gr.layers.push(placeImage(group, layer)); }
        catch (e) { report.errors.push(layer.name + ': ' + e); }
    }
    report.groups.push(gr);
}
report.topLevelLayers = doc.layers.length;
console.log(JSON.stringify(report));
