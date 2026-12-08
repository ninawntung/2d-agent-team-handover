// Affinity execute_script: soft gradient shadows + leg darkening for one person.
// Fill PERSON and the measured shoes (from feet_from_alpha.py), then run.
// Elliptical GRADIENT shadows fade to nothing; blurred vector ellipses leave a hard
// edge that reads as a disc under the feet and makes people look like they float.
const PERSON='Person - visitors talking';
const SHOES=[ // one entry per shoe: x range and sole bottom y (document px)
  {x0:462,x1:491,y:841},
  {x0:523,x1:544,y:817},   // back foot: higher
  {x0:570,x1:631,y:843},
];
const POOL_ALPHA=115, CONTACT_ALPHA=225, LEG_ALPHA=110;
const LEG_FRACTION=0.30;  // darken the lowest 30% of the person (knee to sole)
const PREFIX='Shadow - '+PERSON.replace(/^Person - /,'')+' ';

const {Document}=require('/document.js');
const N=require('/nodes.js');
const {DocumentCommand}=require('/commands.js');
const {Selection}=require('/selections.js');
const {ShapeRectangle}=require('/shapes.js');
const {FillDescriptor,GradientFill,GradientFillType}=require('/fills.js');
const {LineStyleDescriptor}=require('/linestyle.js');
const {Colour,Gradient}=require('/colours.js');
const {Rectangle,Transform}=require('/geometry.js');
const {NodeMoveType,NodeChildType}=require('affinity:dom');
const d=Document.current;
const ch=()=>[...d.currentSpread.children];
const sel=(...ns)=>{const s=Selection.createEmpty(d); ns.forEach(n=>s.addNode(n)); return s;};
const by=nm=>ch().find(n=>n.description===nm);
const col=a=>Colour.createRGBA8({r:14,g:15,b:20,alpha:Math.round(a)});

const old=ch().filter(n=>n.description.startsWith(PREFIX));
if(old.length) d.executeCommand(DocumentCommand.createDeleteSelection(sel(...old)));

function gshadow(name,cx,cy,rx,ry,alpha){
  const grad=Gradient.create([{colour:col(alpha),position:0,midpoint:0.5},{colour:col(alpha*0.5),position:0.5,midpoint:0.5},{colour:col(0),position:1,midpoint:0.5}]);
  const xf=Transform.createTranslate(cx,cy).multiply(Transform.createScale(rx,ry));
  const fd=FillDescriptor.create(GradientFill.create(grad,GradientFillType.Elliptical),false,xf,null,false);
  const def=N.ShapeNodeDefinition.create(ShapeRectangle.create(), new Rectangle(cx-rx,cy-ry,2*rx,2*ry), fd, FillDescriptor.createNone(), LineStyleDescriptor.createDefault(0), FillDescriptor.createNone());
  d.addNode(def,d.currentSpread); const n=ch()[ch().length-1]; n.descriptionInterface.setUserDescription(PREFIX+name);
  d.executeCommand(DocumentCommand.createMoveNodes(sel(n),by(PERSON),NodeMoveType.Before,NodeChildType.Main));
}
const xs=SHOES.flatMap(s=>[s.x0,s.x1]); const left=Math.min(...xs), right=Math.max(...xs);
const floorY=Math.max(...SHOES.map(s=>s.y)); const stance=right-left;
gshadow('pool',(left+right)/2,floorY-6,stance*0.6+25,(stance*0.6+25)/6,POOL_ALPHA);
SHOES.forEach((s,i)=>{const w=s.x1-s.x0; gshadow('contact '+(i+1),(s.x0+s.x1)/2+1,s.y-2,w*0.7+6,Math.max(5,w*0.15),CONTACT_ALPHA);});

// leg darkening, clipped inside the person layer
const p=by(PERSON); const b=p.getExactSpreadBaseBox();
const old2=[...p.children].filter(c=>c.description==='Match: darker toward floor');
if(old2.length) d.executeCommand(DocumentCommand.createDeleteSelection(sel(...old2)));
const top=b.y+b.height*(1-LEG_FRACTION), bot=b.y+b.height+2, H=bot-top;
const lg=Gradient.create([{colour:col(0),position:0,midpoint:0.5},{colour:col(LEG_ALPHA),position:1,midpoint:0.5}]);
const lxf=Transform.createTranslate(b.x+b.width/2,top).multiply(Transform.createRotate(Math.PI/2)).multiply(Transform.createScale(H,H));
const lfd=FillDescriptor.create(GradientFill.create(lg,GradientFillType.Linear),false,lxf,null,false);
d.addNode(N.ShapeNodeDefinition.create(ShapeRectangle.create(), new Rectangle(b.x-10,top,b.width+20,H), lfd, FillDescriptor.createNone(), LineStyleDescriptor.createDefault(0), FillDescriptor.createNone()), p);
const k=[...p.children]; k[k.length-1].descriptionInterface.setUserDescription('Match: darker toward floor');
d.executeCommand(DocumentCommand.createSetSelection(Selection.createEmpty(d)));
for(const n of ch()) if(n.description.startsWith(PREFIX)) console.log(n.description);
