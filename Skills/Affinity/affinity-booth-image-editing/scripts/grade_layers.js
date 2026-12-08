// Affinity execute_script: tutor's Photoshop grade as top-level adjustment layers.
// Converts the document to 16-bit, then adds Exposure, Levels (offset/gamma),
// Brightness/Contrast, Vibrance and a Split Toning stand-in for the Kodak LUT.
const {Document}=require('/document.js');
const {DocumentCommand}=require('/commands.js');
const {RasterFormat}=require('/rasterobject.js');
const N=require('/nodes.js');
const d=Document.current;

const P={exposure:0.34, offset:-0.0178, gamma:0.87, brightness:0.06, contrast:-0.28, vibrance:0.41, saturation:0.20};

if(d.format.toString()!=='RGBA16') d.executeCommand(DocumentCommand.createConvertDocumentFormat(RasterFormat.RGBA16));
function add(def,name){const c0=d.currentSpread.children.length; d.addNode(def,d.currentSpread);
  const ch=[...d.currentSpread.children]; if(ch.length===c0) throw 'add failed: '+name;
  ch[ch.length-1].descriptionInterface.setUserDescription(name);}

let ep=N.ExposureAdjustmentParameters.create(); ep.exposure=P.exposure;
add(N.ExposureAdjustmentRasterNodeDefinition.create(ep),'Exposure +'+P.exposure);

let lp=N.LevelsAdjustmentParameters.create();
lp.masterParameters={blackLevel:Math.max(0,-P.offset), whiteLevel:1, gamma:1/P.gamma, outputBlackLevel:0, outputWhiteLevel:1};
add(N.LevelsAdjustmentRasterNodeDefinition.create(lp,N.ColourSpaceType.RGB),'Offset '+P.offset+' / Gamma '+P.gamma+' (Levels)');

let bp=N.BrightnessContrastAdjustmentParameters.create(); bp.brightness=P.brightness; bp.contrast=P.contrast;
add(N.BrightnessContrastAdjustmentRasterNodeDefinition.create(bp),'Brightness '+P.brightness*100+' / Contrast '+P.contrast*100);

let vp=N.VibranceAdjustmentParameters.create(); vp.vibrance=P.vibrance; vp.saturation=P.saturation;
add(N.VibranceAdjustmentRasterNodeDefinition.create(vp),'Vibrance +'+P.vibrance*100+' / Saturation +'+P.saturation*100);

let sp=N.SplitToningAdjustmentParameters.create();
sp.shadowsHue=190*Math.PI/180; sp.shadowsSaturation=0.18; sp.highlightsHue=35*Math.PI/180; sp.highlightsSaturation=0.14; sp.balance=0.5;
add(N.SplitToningAdjustmentRasterNodeDefinition.create(sp),'Kodak 5218/2383 look (Split Toning, LUT substitute)');

for(const n of d.currentSpread.children) console.log(n.constructor.name,'|',n.description);
