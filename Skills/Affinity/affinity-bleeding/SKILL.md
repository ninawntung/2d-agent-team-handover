---
name: affinity-bleeding
description: Add print bleed to an Affinity artboard (backdrop, banner, poster, any large-format print) by enlarging only the artboard sheet on every side, keeping every element at its original size and relative position, and adding a grey trim line that marks the actual finished size. Also answers "how much bleed / ppi do I need" for large-format prints. Use when the user asks to add bleed, 出血, enlarge the artboard for bleed, or mark the trim / actual size in Affinity.
---

# Affinity bleed

Goal: artboard grows by the bleed on all four sides (e.g. 6000 × 2700 mm + 50 mm → 6100 × 2800 mm), no element is moved relative to the design or rescaled, and a grey line shows the finished size. Verified on the HKIA signing backdrop (Affinity 3.3.3, 100 dpi CMYK doc, 2 artboards, ~650 elements each).

## Step 0: connect

Load Affinity tools (ToolSearch `+Affinity`), read the `preamble` topic. Find the doc and artboards:

```js
const {Document}=require('/document.js');
const d=Document.current; const px=d.dpi/25.4;   // mm -> px
const abs=d.artboards;
for(let i=0;i<abs.length;i++){const b=abs.at(i).node.getExactSpreadBaseBox();
  console.log(i,abs.at(i).description,(b.width/px).toFixed(1),(b.height/px).toFixed(1));}
```

Several artboards can share a name (e.g. a stray "Signing Backdrop" holding only empty containers). Pick by name + size + content, and do every artboard the user names ("backdrop 1 and 2" = both).

## Step 1: how much bleed (if the user asks)

| Build | Bleed per side |
|---|---|
| Vinyl / fabric on a frame, eyelets or hem | 30–50 mm (default 50 mm) |
| Wrapped round a wooden frame or truss edge | frame depth + 30 mm (often 80–100 mm) |
| Rigid board panels (KT / foam board) | 5–10 mm |
| Tension fabric (SEG) | 20–30 mm, ask for printer template |

Safe area: keep text and logos ≥ 100 mm inside the trim on large backdrops. Resolution for 6 × 2.7 m class prints: 100–150 ppi at full size (≥ 100 minimum; 300 is not needed). Always say: confirm with the printer.

## Step 2: enlarge the artboard (one call per artboard)

Snapshot every descendant's spread box first, resize with `SpatialAnchor.Centre`, then verify.

```js
const {Document}=require('/document.js');const {SpatialAnchor}=require('affinity:dom');
const d=Document.current;const px=d.dpi/25.4;const BLEED=50, W=6000, H=2700, IDX=0;
function snap(n){const out=[];(function w(m){for(const k of (m.children?[...m.children]:[])){
  try{const b=k.getExactSpreadBaseBox();if(Math.abs(b.x)<1e300)out.push([b.x,b.y,b.width,b.height]);}catch(e){} w(k);}})(n);return out;}
const ab=d.artboards.at(IDX); const before=snap(ab.node);
d.setArtboardSizeWithAnchor(ab.node.artboardInterface,(W+2*BLEED)*px,(H+2*BLEED)*px,SpatialAnchor.Centre);
const n=d.artboards.at(IDX).node; const B=n.getExactSpreadBaseBox(); const after=snap(n);
let bad=0; for(let i=0;i<before.length;i++){const a=before[i],c=after[i];
  if(Math.abs(c[0]-a[0]-BLEED*px)>0.01||Math.abs(c[1]-a[1]-BLEED*px)>0.01||Math.abs(c[2]-a[2])>0.01||Math.abs(c[3]-a[3])>0.01)bad++;}
console.log('artboard mm',(B.width/px).toFixed(3),(B.height/px).toFixed(3),'elements',before.length,'bad',bad);
```

Gotchas (verified):
- Pass `ab.node.artboardInterface`. `ab.artboardInterface` on the `d.artboards.at(i)` wrapper is undefined → "Cannot read properties of undefined (reading 'handle')".
- The artboard keeps its top-left spread position and grows right/down; all children shift by exactly +bleed in x and y. That is correct: relative to the artboard every element is still bleed mm from the new edge, sizes unchanged. Pass criterion = every element offset by exactly the bleed and same width/height (`bad 0`). Do not "fix" the shift.
- Translating the artboard node with `DocumentCommand.createTransform` did nothing; not needed.
- Check that the enlarged artboard does not overlap the next artboard below/right. Affinity may push neighbouring artboards aside (with their contents) to avoid overlap; that is harmless, just mention it.
- Scaled documents: check the artboard size against the real size first. A 780 × 240 mm artboard for a 7.8 × 2.4 m print is 1:10, so 50 mm real bleed = 5 mm in the file, and use a thinner trim line (0.5 pt). Use the artboard's own measured W/H as the trim (e.g. 239.89 mm), and flag it if it is not exactly the stated size.
- After resizing, list each layer's box relative to the artboard and report which bleed edges are actually empty (e.g. a background that ends exactly at the trim on the right). An empty edge next to a white sponsor bar is harmless; next to a coloured background it is a mis-cut risk.

## Step 3: grey trim line (actual size)

```js
const {Document}=require('/document.js');const {AddChildNodesCommandBuilder}=require('/commands.js');
const {ShapeNodeDefinition}=require('/nodes.js');const {ShapeRectangle}=require('/shapes.js');const {Rectangle}=require('/geometry.js');
const {FillDescriptor}=require('/fills.js');const {Colour}=require('/colours.js');const {LineStyleDescriptor}=require('/linestyle.js');
const d=Document.current;const px=d.dpi/25.4;const BLEED=50,W=6000,H=2700;
for(const i of [0]){ const n=d.artboards.at(i).node; const A=n.getExactSpreadBaseBox();
  const def=ShapeNodeDefinition.create(ShapeRectangle.create(),new Rectangle(A.x+BLEED*px,A.y+BLEED*px,W*px,H*px),
    FillDescriptor.createNone(),FillDescriptor.createSolid(Colour.createRGBA8({r:128,g:128,b:128,alpha:255})),
    LineStyleDescriptor.createDefault(2*d.dpi/72),FillDescriptor.createNone());   // 2 pt grey
  const b=AddChildNodesCommandBuilder.create(); b.setInsertionTarget(n); b.addShapeNode(def);
  const cmd=b.createCommand(false); d.executeCommand(cmd);
  cmd.newNodes[0].descriptionInterface.setUserDescription(`Trim line ${W}x${H}mm (actual size - hide before print)`); }
```

It lands as the top layer of the artboard. Verify its box relative to the artboard is (bleed, bleed, W, H).

## Step 4: check and report

- `render_spread` with `d.sessionUuid`.
- Bleed fill: confirm the background's spread box covers the whole enlarged artboard; if not, say which edge is empty (do not stretch art unless asked).
- Flag elements that stop exactly at the trim but should run to the edge (e.g. a white sponsor bar at the top: sky shows in the bleed, so a mis-cut leaves a strip). Offer to extend them; don't do it unasked, since the user said not to move/rescale.
- Remind: hide the trim line before export; export the artboard as-is (the PDF page is the full 6100 × 2800 mm, so "Include bleed" 包含出血 is not needed) and tell the printer "50 mm bleed each side, trim to 6000 × 2700 mm"; the file is not saved (Ctrl+S).
