// Affinity execute_script: place an overlay PNG (from make_overlay.py) exactly over the
// render layer and directly above a given person layer.
// Set these four values first.
const OVERLAY_PATH='C:\\Users\\<USERNAME>\\Desktop\\...\\counter_overlay.png';
const OVERLAY_NAME='Counter overlay';
const RENDER_LAYER='背景';                      // the booth render layer's description
const ABOVE_PERSON='Person - receptionist';    // overlay goes directly above this layer
const BBOX=[25,155,1375,1033];                  // render PNG alpha bbox printed by make_overlay.py (L,T,R,B)
const PNG_SIZE=[1600,1091];                     // render PNG pixel size

const {Document}=require('/document.js');
const N=require('/nodes.js');
const {Selection}=require('/selections.js');
const {DocumentCommand,AddChildNodesCommandBuilder}=require('/commands.js');
const {Transform}=require('/geometry.js');
const {Bitmap,RasterFormat}=require('/rasterobject.js');
const {NodeMoveType,NodeChildType}=require('affinity:dom');
const d=Document.current;
const ch=()=>[...d.currentSpread.children];
const sel=n=>{const s=Selection.createEmpty(d); s.addNode(n); return s;};
const by=nm=>ch().find(n=>n.description===nm);

const fmt=d.format.toString()==='RGBA16'?RasterFormat.RGBA16:RasterFormat.RGBA8;
const bm=Bitmap.loadFromFile(OVERLAY_PATH, fmt);
const def=N.ImageNodeDefinition.create(fmt); def.bitmap=bm;
const bld=AddChildNodesCommandBuilder.create(); bld.setInsertionTarget(d.currentSpread); bld.addImageNode(def);
const cmd=bld.createCommand(false); d.executeCommand(cmd);
const ov=cmd.newNodes[0]; ov.descriptionInterface.setUserDescription(OVERLAY_NAME);

// file -> document mapping from the render layer's box vs the PNG alpha bbox
const rb=by(RENDER_LAYER).getExactSpreadBaseBox();
const sx=rb.width/(BBOX[2]-BBOX[0]), tx=rb.x-BBOX[0]*sx, ty=rb.y-BBOX[1]*sx;
let ob=ov.getExactSpreadBaseBox();
d.executeCommand(DocumentCommand.createTransform(sel(ov), Transform.createScale(PNG_SIZE[0]*sx/ob.width, PNG_SIZE[1]*sx/ob.height)));
ob=ov.getExactSpreadBaseBox();   // scale first, then fix position from the re-read box
d.executeCommand(DocumentCommand.createTransform(sel(ov), Transform.createTranslate(tx-ob.x, ty-ob.y)));
ob=ov.getExactSpreadBaseBox();
console.log('overlay at',ob.x.toFixed(2),ob.y.toFixed(2),'target',tx.toFixed(2),ty.toFixed(2));
d.executeCommand(DocumentCommand.createMoveNodes(sel(ov), by(ABOVE_PERSON), NodeMoveType.After, NodeChildType.Main));
d.executeCommand(DocumentCommand.createSetSelection(Selection.createEmpty(d)));
