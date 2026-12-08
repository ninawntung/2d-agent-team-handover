---
name: affinity-booklet-ad-pdf-place
description: Place a client-supplied print-ready ad PDF (single page or DPS / double-page spread, e.g. 420x210 mm split into two 210x210 pages with 3 mm bleed and crop marks) onto booklet pages in Affinity as a placed PDF with passthrough, aligned on the trim, with bleed on the outer edges and a clean cut at the spine, and the page placeholders removed. Use when the user asks to put / place an ad PDF, CorpAd, sponsor ad, 廣告, DPS or full-page advert onto booklet / 场刊 / 特刊 pages (e.g. "put this PDF on page 36 and 37"). Never uses computer use.
---

# Place an ad PDF on booklet pages (Affinity)

Built on the HKIA 70th booklet (Nov 2026): Henderson Land CorpAd DPS on pages 36–37.

## Hard rules

- **Never use computer use** (no screenshots, clicks or typing in Affinity). The user asked for this after a computer-use click hit File › Close by mistake.
- The Affinity SDK has **no API to place a PDF** or to create or relink an EmbeddedDocumentNode. The only step that needs the user is the **File › Place** (文件 › 置入, Ctrl+Shift+M) of the first page. Ask them to do it, then do everything else by script.
- Keep the ad as a **placed PDF with passthrough on** (直通). The printer then gets the client's artwork untouched. Never flatten, rasterise, recolour or rebuild a client ad unless the user explicitly says so.
- Don't save the document (Ctrl+S is the user's). Remind them at the end.

## 0. Many ads at once (HKIA dinner booklet, 12 Nov 2026)

- **Page plan:** follow the logo folder sequence in `Desktop\HKIA booklet\Dinner Booklet Ad\<tier>-<n>_<Tier>_<Name>`, not the booklet's A→Z placeholders.
  - **Diamond = 2 pages each** (a spread). **Platinum and Gold = 1 page each.**
  - The order runs on from the first Diamond spread. In the HKIA booklet that's Henderson 36–37, Sino 38–39, SHK 40/41, Kitchen Infinity 42–43, Richford 44/45, Worldmate 46–47, Chinachem 48, HKHS 49, MTR 50, NWD 51, URA 52, China State 53, LWK 54, P&T 55, Jetway 56, SKK 57, Cheung Kong-Yeung 58, Lutron 59.
  - Missing ads keep a placeholder.
- **Supplied files:** a Diamond can arrive as one 2-page PDF or as two 1-page PDFs (e.g. SHK opA/opB, Richford 晚宴手冊-1/-2). Put "A"/"1" on the left page unless the user says otherwise.
- **The script can't move nodes between spreads.** `createMoveNodes`, `createMoveMappedNodes` and `createSetUserDescription` on a non-current spread all fail or do nothing. So each PDF must be placed directly on its own spread.
- **To keep the manual step to one pass:**
  1. Copy every ad into `Dinner Booklet Ad\0_To place (by page)\` named `p<page>[-<page2>]_<Tier>_<Name>.pdf` (e.g. `p38-39_Diamond_Sino Group.pdf`, `p40_Diamond_Sun Hung Kai A.pdf`).
  2. Ask the user to File › 置入, select all of them, then click once on the page named in each file while the Place panel (放置) steps through them. Two-page files: click the left page only.
  3. Warn them: **Esc closes the Place panel** and drops the unplaced files. If that happens, just re-place the rest.
  4. Afterwards, find the nodes by `imageFilePath` file name on each spread and parse the page numbers from it.
- **Centre, don't offset:** after switching to BleedBox, centre each ad on its page centre (left (P/2, P/2), right (1.5P, P/2)). This works for every box shape seen:
  - 216 mm bleed boxes
  - a 215.9 mm page whose only box is the media box (Richford 2)
  - a 216 mm page with trim box = bleed (SKK)
  - a 210 mm page with no bleed (LWK, so flag it)
  - Worldmate, whose crop marks sit at the 216 mm edge
- **Clip rectangles get a WHITE fill** (`FillDescriptor.createSolid(white)`). Many ad PDFs have transparent blank areas (e.g. Sino's footnote strip), so without the fill the page number and the booklet's off-white master show through.
- **Placeholder labels on pages still missing an ad:** rewrite them to the new sponsor with `createSetText`. Keep them within the page by shortening if needed, e.g. "Gold – China State", "Gold – Cheung Kong-Yeung". Delete "Platinum (4) - 4 pages" / "Gold (8) - 8 pages" section notes on pages that receive an ad.
- To find left/right, use the node's centre x versus P, not its x.

## 1. Inspect the PDF (Python, no Affinity)

```python
import pymupdf  # run with python -I
d = pymupdf.open(path)
for p in d: print(p.rect, p.trimbox, p.bleedbox)   # points; mm = pt / 72 * 25.4
```
- Typical printer output (`..._OP.pdf`): one PDF page per booklet page, MediaBox 666.28 pt (235 mm) incl. marks, TrimBox 595.28 pt = 210 mm at offset 35.5 pt (12.5 mm), BleedBox = trim + 3 mm.
- Render each page small (`get_pixmap(dpi=50)`) to see what each page shows. Don't assume PDF page 1 goes on the left. For the Henderson DPS the user wanted **PDF page 2 (tower photo) on the left page 36** and **PDF page 1 (green logo page) on the right page 37**, i.e. the reverse of the PDF order. Tell the user which PDF page goes where before you start, or follow the spread mock-up they show.
- To swap pages after placing, keep the nodes and clips where they are and swap each placed PDF's page with `createSetEmbeddedDocumentSelectedSpreadID` (left clip gets page 2's spreadID, right clip gets page 1's). The bleed box and passthrough stay as they are.
- Check the trim size matches the booklet page (`doc.spreads.at(i).getExactSpreadBaseBox()`, px = mm × dpi / 25.4). If not, stop and tell the user. Never scale an ad to fit.
- The user's files are often in subfolders (e.g. `Downloads\Dinner Booklet Ad\`). Find with `find` before assuming a path.

## 2. Find the spread

- Facing-page booklet: spread n holds pages 2n (left) and 2n+1 (right). Page 36–37 = spread 18. Confirm with the `<页码>` page-number nodes or `render_spread`.
- List the spread's children (description, type, box) to note placeholders: "Diamond – <name>" texts, "Diamond (6) - 12 pages" labels, yellow "圆" corner circles and empty "艺术文本".
- Make that spread current: `doc.executeCommand(DocumentCommand.createSetCurrentSpread(doc.spreads.at(n)))`.

## 3. Ask the user to place page 1 (the only manual step)

Tell them, in one short message:
> Pages X–Y are open in Affinity. Please do File › 置入 (Ctrl+Shift+M), pick `<file name>`, and click **once** anywhere on page X. Tell me when it's done. I'll handle size, bleed, page 2, clipping and cleanup.

Don't proceed until they confirm. Then find the node: the spread child with `constructor.name === 'EmbeddedDocumentNode'`.

## 4. Script the rest

```js
const {Document}=require('/document.js');
const {DocumentCommand,AddChildNodesCommandBuilder}=require('/commands.js');
const {Selection}=require('/selections.js');
const {Transform,Rectangle}=require('/geometry.js');
const {ShapeNodeDefinition}=require('/nodes.js');const {ShapeRectangle}=require('/shapes.js');
const {FillDescriptor}=require('/fills.js');const {LineStyleDescriptor}=require('/linestyle.js');
const {NodeMoveType,NodeChildType,PageBoundingBoxType}=require('affinity:dom');
const d=Document.current, s=d.spreads.at(SPREAD);
const B=3*d.dpi/25.4, P=210*d.dpi/25.4;          // bleed and page width in px
const sel=n=>{const x=Selection.createEmpty(d);x.addNode(n);return x;};
const eds=()=>[...s.children].filter(c=>c.constructor.name=='EmbeddedDocumentNode');
let e=eds()[0];
// a) bleed box + passthrough (the box switch keeps the trim position)
d.executeCommand(DocumentCommand.createSetEmbeddedDocumentPageBoundingBoxType(sel(e),PageBoundingBoxType.BleedBox));
e=eds()[0];
if(e.canSetPDFPassthrough && !e.PDFPassthrough) d.executeCommand(DocumentCommand.createSetEmbeddedDocumentPDFPassthrough(sel(e),true));
// b) move so the bleed box sits at (-B,-B) => trim exactly on the page
const mv=(n,x,y)=>{const b=n.getExactSpreadBaseBox();d.executeCommand(DocumentCommand.createTransform(sel(n),Transform.createTranslate(x-b.x,y-b.y)));};
mv(e,-B,-B);
// c) page 2 = duplicate + switch its PDF page
const ids=e.getSpreads();                 // [{spreadDescription:'页面 1',spreadID},{...'页面 2'...}]
const e2=e.duplicate();
d.executeCommand(DocumentCommand.createSetEmbeddedDocumentSelectedSpreadID(sel(e2),ids[1].spreadID));
const right=eds().find(n=>n.selectedSpreadId==ids[1].spreadID);
mv(right,P-B,-B);
```
Then **clip each page at the spine**. Make a no-fill rectangle per page, then move the placed PDF inside it. Re-find nodes after every command, because wrappers go stale.
- Left page rectangle: x −B to P, y −B to P+B.
- Right page rectangle: x P to 2P+B.

```js
const mk=(x,name)=>{const def=ShapeNodeDefinition.create(ShapeRectangle.create(),new Rectangle(x,-B,P+B,P+2*B),
  FillDescriptor.createNone(),FillDescriptor.createNone(),LineStyleDescriptor.createDefault(0),FillDescriptor.createNone());
  const b=AddChildNodesCommandBuilder.create();b.setInsertionTarget(s);b.addShapeNode(def);
  const c=b.createCommand(false);d.executeCommand(c);c.newNodes[0].descriptionInterface.setUserDescription(name);};
mk(-B,'<Client> ad – p<L> (clip)'); mk(P,'<Client> ad – p<R> (clip)');
// move left PDF into left clip, re-find, move right PDF into right clip (NodeMoveType.Inside, NodeChildType.Main)
```
- **Single-page ad:** skip step c. On a right page, move the bleed box to (P−B, −B) and clip x P to 2P+B. On a left page, clip x −B to P.
- **Cleanup:** delete the page's placeholders (the "Diamond …" texts, the "圆" circles, empty "艺术文本") with `createDeleteSelection`. Leave master items, such as `<页码>` page numbers, alone. The ad sits on top and covers them.

## 5. Verify and report

- Read back each placed PDF: `pageBoundingBoxType === 'BleedBox'`, `PDFPassthrough === true`, the correct `selectedSpreadId`, and boxes at (−B,−B) and (P−B,−B) with size P+2B.
- `render_spread` and compare with the PDF previews (left/right correct, no crop marks, nothing cut at the spine).
- Report:
  - which PDF page is on which booklet page;
  - 100% size, bleed box, passthrough on;
  - the layer names;
  - what was deleted;
  - that the on-screen colour can look different from the PDF (passthrough output uses the client's own colours; check the proof).
- Remind the user to save (Ctrl+S).

## Gotchas

- `Document.load(pdf)` opens the PDF as an editable document (fonts may substitute). It only works from the Desktop: Downloads gives PERMISSION_DENIED. Don't use it for client ads. Use it only to inspect, or if the user asks for an editable rebuild.
- `getSpreads()` on the placed PDF returns its pages. `enumerateSpreads` needs `(includeMasters, callback)`.
- If the Place step was done with the default page box (修剪框, trim), the node is P×P. Step 4a fixes it to the bleed box without moving the trim.
