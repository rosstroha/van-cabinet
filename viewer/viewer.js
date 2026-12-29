import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { createMeasurement, createSection } from './inspection.js';
const $=id=>document.getElementById(id), host=$('canvas-host'), status=$('loading'), controlsField=$('controls'), labelsLayer=$('labels-layer');
const extensions = ['toilet', 'dog', 'drawers'];
const inchControls = [...extensions, 'explode'];
const defaults = {
  toilet: 0, dog: 0, drawers: 0, door: 0, explode: 0,
  fronts: true, top: true, envelopes: true, dimensions: false, labels: false,
};
const fields = Object.fromEntries(Object.keys(defaults).map(id => [id, $(id)]));
const state = { ...defaults };
const checkColors = { pass: 0x087558, warning: 0xba590d, blocked: 0xc62f1c, unknown: 0x435f9c };
let section, measurement;
let isolated = false;
let activeCheck = null;
const svgNamespace='http://www.w3.org/2000/svg';
const labelLeaders=document.createElementNS(svgNamespace,'svg');
labelLeaders.classList.add('part-label-leaders');
labelsLayer.append(labelLeaders);
const doorName = 'Sink & tank access door';
const frontNames=new Set(['tank_access_door','toilet_drawer_front','dog_front','drawer_1_front','drawer_2_front','upper_fixed_front','toe_kick']);
const labelNames=new Map([
 ['tank_access_door',doorName],
 ['drawer_1_front','Lower drawer'],
 ['drawer_2_front','Upper drawer'],
 ['upper_fixed_front','Upper fixed panel'],
 ['toilet_drawer_front','Toilet drawer front'],
 ['dog_front','Dog platform face'],
 ['dog_deck','Dog platform'],
 ['countertop','Countertop'],
 ['COMET_19L_reserved_envelope','Greywater tank'],
 ['VA930_sink_reserved_envelope','Sink'],
 ['toilet_335_reserved_envelope','Toilet'],
]);
const colors={wood:0xcba978,top:0x3d4d49,hardware:0x758078,toilet:0xcbd9d2,tank:0x76a79f,sink:0x97b3b5,pillar:0x327b91};
let scene,renderer,camera,orbit,dimensionsGroup,model,target,selected=null,records=[],frame=0,stopped=false,lastPointer;
const recordLabelAnchors=new Map();
const raycaster=new THREE.Raycaster(),pointer=new THREE.Vector2();
const inch=v=>`${Number(v.toFixed(2))}″`, deg=v=>`${Number(v.toFixed(1))}°`, title=v=>v.replaceAll('_',' ').replace(/\b\w/g,c=>c.toUpperCase());
function partTitle(name) {
  if (name === 'tank_access_door') return doorName;
  if (name.endsWith('_installation_envelope')) {
    return title(name.replace('_installation_envelope', ' clearance'))
      .replace('Tandem', 'TANDEM').replace('Southco', 'Southco catch').replace('Movento', 'MOVENTO');
  }
  return title(name);
}
const pivotColor = 0xb04a20;

function createDoorPivotVisuals(width, height) {
  // Schematic dashed axis line along the right front edge (not Euro hinge hardware).
  const axisGroup = new THREE.Group();
  const pivotMaterial = new THREE.MeshBasicMaterial({
    color: pivotColor,
    transparent: true,
    opacity: .92,
    depthWrite: false,
  });
  const dashPitch = 1.6;
  const dashLength = 0.85;
  const dashCount = Math.max(2, Math.floor((height - dashLength) / dashPitch) + 1);
  const span = (dashCount - 1) * dashPitch + dashLength;
  const startZ = -span / 2 + dashLength / 2;
  const dashGeo = new THREE.CylinderGeometry(0.045, 0.045, dashLength, 8);
  dashGeo.rotateX(Math.PI / 2);
  for (let i = 0; i < dashCount; i++) {
    const dash = new THREE.Mesh(dashGeo, pivotMaterial);
    dash.position.set(0, -0.04, startZ + i * dashPitch);
    dash.castShadow = false;
    dash.receiveShadow = false;
    dash.renderOrder = 7;
    axisGroup.add(dash);
  }

  // Schematic swing path guide shown in world orientation while the door is open.
  const arcZ = -height / 2;
  const guideGroup = new THREE.Group();
  const arcMaterial = new THREE.LineDashedMaterial({
    color: pivotColor,
    dashSize: 0.65,
    gapSize: 0.4,
    transparent: true,
    opacity: .78,
    depthWrite: false,
  });
  const closedRef = new THREE.Line(
    new THREE.BufferGeometry().setFromPoints([
      new THREE.Vector3(0, -0.04, arcZ),
      new THREE.Vector3(-width, -0.04, arcZ),
    ]),
    arcMaterial,
  );
  closedRef.computeLineDistances();
  closedRef.renderOrder = 7;
  const arcLine = new THREE.Line(new THREE.BufferGeometry(), arcMaterial);
  arcLine.renderOrder = 7;
  guideGroup.add(closedRef, arcLine);
  guideGroup.visible = false;

  return {
    axisGroup,
    guideGroup,
    arcLine,
    arcZ,
    width,
    pivotMaterial,
    arcMaterial,
    hingeMaterials: [pivotMaterial, arcMaterial],
  };
}

function updateDoorSwingArc(record, angleDeg) {
  const { hingeGuide, arcLine, arcZ, doorWidth } = record;
  if (!hingeGuide || !arcLine) return;
  const angle = THREE.MathUtils.degToRad(angleDeg);
  const steps = Math.max(4, Math.ceil(angleDeg / 3));
  const points = [];
  for (let i = 0; i <= steps; i++) {
    const t = (angle * i) / steps;
    points.push(new THREE.Vector3(-doorWidth * Math.cos(t), -0.04 - doorWidth * Math.sin(t), arcZ));
  }
  const nextGeo = new THREE.BufferGeometry().setFromPoints(points);
  arcLine.geometry.dispose();
  arcLine.geometry = nextGeo;
  arcLine.computeLineDistances();
}
function fail(message){status.hidden=false;status.classList.add('error');status.querySelector('strong').textContent='The model could not be displayed';status.querySelector('span:last-child').textContent=message;controlsField.disabled=true;}
function geometryFor(part){
 if(!Array.isArray(part.positions)||part.positions.length%3||!part.positions.every(Number.isFinite)||!Array.isArray(part.indices)||part.indices.length%3||!part.indices.every(i=>Number.isInteger(i)&&i>=0&&i<part.positions.length/3))throw Error('A model part contains invalid geometry.');
 const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.Float32BufferAttribute(part.positions,3));geo.setIndex(part.indices);geo.computeVertexNormals();return geo;
}
function addPart(part,index){
 const envelope = ['toilet', 'tank', 'sink', 'pillar'].includes(part.kind) || part.name.endsWith('_installation_envelope');
 const geo=geometryFor(part);
 const material=new THREE.MeshStandardMaterial({color:colors[part.kind]??colors.wood,roughness:part.kind==='top'?.62:.84,metalness:part.kind==='hardware'?.3:0,transparent:envelope,opacity:envelope?.22:1,depthWrite:!envelope,side:THREE.DoubleSide,flatShading:true});
 material.clipShadows = true;
 const mesh = new THREE.Mesh(geo, material);
 mesh.receiveShadow = !envelope;
 const isDoor = part.name === 'tank_access_door';
 const group=new THREE.Group();
 const pivot = isDoor
  ? new THREE.Vector3(part.center[0] + part.size[0] / 2, part.center[1] - part.size[1] / 2, part.center[2])
  : new THREE.Vector3();
 geo.translate(-pivot.x,-pivot.y,-pivot.z);group.position.copy(pivot);group.add(mesh);
 const localBounds = new THREE.Box3(
  new THREE.Vector3(
   part.center[0] - part.size[0] / 2 - pivot.x,
   part.center[1] - part.size[1] / 2 - pivot.y,
   part.center[2] - part.size[2] / 2 - pivot.z,
  ),
  new THREE.Vector3(
   part.center[0] + part.size[0] / 2 - pivot.x,
   part.center[1] + part.size[1] / 2 - pivot.y,
   part.center[2] + part.size[2] / 2 - pivot.z,
  ),
 );
 let edgeGeo;
 if(Array.isArray(part.edges)&&part.edges.length&&part.edges.every(Number.isFinite)){edgeGeo=new THREE.BufferGeometry();edgeGeo.setAttribute('position',new THREE.Float32BufferAttribute(part.edges,3));edgeGeo.translate(-pivot.x,-pivot.y,-pivot.z);}else{edgeGeo=new THREE.EdgesGeometry(geo,28);}
 const edges=new THREE.LineSegments(edgeGeo,new THREE.LineBasicMaterial({color:envelope?0x618d87:0x655c48,transparent:true,opacity:envelope?.6:.25,depthTest:part.kind!=='sink'}));
 if(part.kind==='sink')edges.renderOrder=5;group.add(edges);
 let hingeExtras = {};
 if (isDoor) {
  const visuals = createDoorPivotVisuals(part.size[0], part.size[2]);
  group.add(visuals.axisGroup);
  scene.add(visuals.guideGroup);
  hingeExtras = {
   hingeGuide: visuals.guideGroup,
   arcLine: visuals.arcLine,
   arcZ: visuals.arcZ,
   doorWidth: visuals.width,
   pivotMaterial: visuals.pivotMaterial,
   arcMaterial: visuals.arcMaterial,
   hingeMaterials: visuals.hingeMaterials,
  };
 }
 scene.add(group);
 const direction=new THREE.Vector3(...part.center).sub(new THREE.Vector3(model.dimensions[0]/2,model.dimensions[1]/2,model.dimensions[2]/2));direction.set(direction.x/Math.max(1,model.dimensions[0]/2),direction.y/Math.max(1,model.dimensions[1]/2),direction.z/Math.max(1,model.dimensions[2]/2));
 const labelName=labelNames.get(part.name)??title(part.name);
 const label=makePartLabel(part,labelName);
 const [x,y,z]=part.center;
 const anchor=new THREE.Vector3(x-pivot.x,y-pivot.y,z-pivot.z);
 labelsLayer.append(label);
 const leader=document.createElementNS(svgNamespace,'line');
 leader.classList.add('part-label-leader');
 leader.dataset.partLabel=part.name;
 labelLeaders.append(leader);
 recordLabelAnchors.set(label,{anchor,width:label.offsetWidth,height:label.offsetHeight});
 // Storage drawers move only in the preview. Their hardware envelopes stay fixed.
 const extension = part.panel && part.name.startsWith('drawer_') ? 'drawers' : part.moving;
 const record = {
   part, group, mesh, edges, pivot, localBounds, direction, envelope, extension,
   index, label, leader, isDoor, ...hingeExtras,
 };
 mesh.userData.record = record;
 records.push(record);
 const option=document.createElement('option');option.value=String(index);option.textContent=partTitle(part.name);$('part-select').append(option);
}
function makePartLabel(part,name){
 const label=document.createElement('span');
 label.className='component-label';
 label.textContent=name;
 label.dataset.partLabel=part.name;
 return label;
}
function select(record) {
  selected = record;
  $('part-select').value = record ? String(record.index) : '';
  $('isolate').disabled = !record;

  if (!record) {
    isolated = false;
    $('part-name').textContent = 'Select a part';
    $('part-size').textContent = 'Click the cabinet to see part dimensions.';
    return;
  }

  const { part, envelope } = record;
  const details = [`${part.size.map(inch).join(' × ')} (W × D × H)`];
  if (part.kind === 'pillar') {
    details.push('Illustrative position');
  } else if (envelope) {
    details.push('Reserved component space');
  } else if (Number.isFinite(part.volumeIn3)) {
    details.push(`${part.volumeIn3.toFixed(2)} in³`);
  }
  if (part.name === 'tank_access_door') {
    details.push('Right-hinged at divider · left pull · illustrative front-edge pivot');
    details.push(model.engineering.find(check => check.id === 'hinge-cups').detail);
  }

  if (['right_side', 'divider', 'water_passage_installation_envelope'].includes(part.name)) {
    const { water_entry_diameter, water_entry_height, water_entry_from_wall } = model.parameters;
    details.push(
      `Water passage · Ø${inch(water_entry_diameter)} centered ${inch(water_entry_height)} above the floor ` +
      `and ${inch(water_entry_from_wall)} from the rear wall. Verify the bed side before drilling.`
    );
  }

  if (part.name === 'tank_base') {
    details.push('Permanent left floor mount. Keep vertical subfloor screws clear of the tank carrier.');
  }

  if (part.name === 'right_floor_strip') {
    details.push('Pocket-screw both ends to the divider and right side. Drive separate screws vertically into the subfloor.');
  }

  if (part.name.startsWith('lower_structural_rail_')) {
    details.push('Structural brace only. Use the back slots for wall fasteners and separate vertical screws into the subfloor.');
  }

  if (part.name === 'back') {
    details.push('Wall attachment · Long screws or bolts with large washers through the slots. Verify washer bearing and wall structure.');
  }

  if (part.name === 'dog_deck' || part.name.startsWith('dog_movento_')) {
    details.push('Blum MOVENTO 763.3810S · 15″ nominal extension. Drawer ratings do not cover jumping loads.');
  }
  if (part.name === 'dog_sync_rod_installation_envelope') {
    details.push(`Blum ZST.1089W · Cut length ${(part.size[0] * 25.4).toFixed(1)} mm. Verify the finished opening.`);
  }
  if (/^dog_(lock|latch|release)_/.test(part.name)) {
    details.push('Blum 295H5700 · Locks open on both sides at full extension. Lift either lever to release. Verify reach and engagement.');
  }

  if (part.name === 'drawer_1_front' || part.name === 'drawer_2_front') {
    details.push(`${inch(model.storageDrawers.usable_depth_mm / 25.4)} usable depth. Hide front panels to inspect the box. Confirm overlay attachment before drilling.`);
  }

  if (/^drawer_[12]_inner_front$/.test(part.name)) {
    details.push('Inner front · Seats in the side rabbets. Isolate and choose Rear to see the bottom groove.');
    details.push('Trial-fit the TANDEM runner and T51.1901 clip before cutting the lower reliefs.');
  }

  if (/^drawer_[12]_back$/.test(part.name)) {
    details.push('Blum TANDEM · 35 × 13 mm rear notches · Ø6 × 10 mm hook bores through the assembled joint.');
  }
  if (part.name.includes('_tandem_')) {
    const { runner, runner_length_mm } = model.storageDrawers;
    details.push(`${runner} · ${runner_length_mm} mm runner · T51.1901 clip mount unresolved. Trial-fit before drilling.`);
  }
  if (part.name.includes('_southco_')) {
    details.push('Southco C3-805 · combined catch and keeper space. Verify soft-close engagement with a loaded drawer.');
  }

  $('part-name').textContent = partTitle(part.name);
  $('part-size').textContent = details.join(' · ');
}

function stylePart(record) {
  const { mesh, edges, envelope, part, highlighted } = record;
  const context = activeCheck && !highlighted;
  const picked = record === selected;
  const emphasized = highlighted || picked;
  const tint = highlighted ? checkColors[activeCheck.status] : 0xb87828;

  // Ghost the assembly, but keep the checked edges visible through opaque parts.
  const transparent = Boolean(context || envelope);
  if (mesh.material.transparent !== transparent) {
    mesh.material.transparent = transparent;
    mesh.material.needsUpdate = true;
  }
  mesh.material.opacity = context ? .09 : envelope ? .22 : 1;
  mesh.material.depthWrite = !mesh.material.transparent;
  mesh.castShadow = mesh.material.depthWrite;
  mesh.material.emissive.setHex(emphasized ? tint : 0);
  mesh.material.emissiveIntensity = highlighted ? .46 : .16;

  edges.material.color.setHex(emphasized ? tint : envelope ? 0x618d87 : 0x655c48);
  edges.material.opacity = emphasized ? 1 : context ? .08 : envelope ? .6 : .25;
  edges.material.depthTest = !emphasized && part.kind !== 'sink';
  edges.material.depthWrite = false;
  edges.renderOrder = emphasized ? 6 : part.kind === 'sink' ? 5 : 0;
  if (record.pivotMaterial) record.pivotMaterial.opacity = context ? .14 : .92;
  if (record.arcMaterial) record.arcMaterial.opacity = context ? .12 : .78;
}

function updateFocus() {
  $('isolate').setAttribute('aria-pressed', String(isolated));
  $('isolate').textContent = isolated ? 'Exit isolation' : 'Isolate selected part';
  $('clear-focus').hidden = !isolated && !activeCheck && !selected;

  const mode = $('focus-mode');
  mode.dataset.status = activeCheck?.status ?? '';
  if (activeCheck) {
    mode.textContent = `ENGINEERING / ${activeCheck.status.toUpperCase()}`;
  } else {
    mode.textContent = isolated ? 'ISOLATED PART' : selected ? 'SELECTED PART' : 'INTERACTIVE CAD MODEL';
  }
  $('focus-title').textContent = activeCheck?.title ?? (selected ? partTitle(selected.part.name) : 'Cabinet concept 01');

  for (const button of $('engineering-list').querySelectorAll('button')) {
    button.setAttribute('aria-pressed', String(button.dataset.checkId === activeCheck?.id));
  }
}

function sync() {
  for (const key of inchControls) {
    fields[key].value = state[key];
    $(`${key}-value`).textContent = inch(state[key]);
  }
  fields.door.value = state.door;
  $('door-value').textContent = deg(state.door);
  for (const key of ['fronts', 'top', 'envelopes', 'dimensions', 'labels']) {
    fields[key].checked = state[key];
  }
  const stowed = state.door === 0 && extensions.every(key => state[key] === 0);
  const deployed = extensions.every(key => state[key] === Number(fields[key].max));
  for (const [id, pressed] of [['stowed', stowed], ['deployed', deployed]]) {
    $(id).classList.toggle('active', pressed);
    $(id).setAttribute('aria-pressed', String(pressed));
  }
  $('measure-hint').textContent = state.explode
    ? 'Approximate distance with parts separated'
    : 'Approximate distance on visible surfaces';

  for (const record of records) {
    const { part, group, pivot, direction, envelope, isDoor } = record;
    record.highlighted = activeCheck?.parts.includes(part.name) ?? false;
    const shown = (!frontNames.has(part.name) || state.fronts)
      && (part.kind !== 'top' || state.top)
      && (!envelope || state.envelopes);
    group.visible = isolated ? record === selected : record.highlighted || shown;
    group.position.copy(pivot).addScaledVector(direction, part.kind === 'pillar' ? 0 : state.explode);
    group.rotation.z = isDoor ? THREE.MathUtils.degToRad(state.door) : 0;
    if (record.extension) group.position.y -= state[record.extension];
    if (isDoor && state.door > 0) updateDoorSwingArc(record, state.door);
  }

  section.update(records);
  if (selected && !selected.group.visible && !isolated) select(null);
  for (const record of records) {
    stylePart(record);
    if (record.hingeGuide) {
      record.hingeGuide.position.copy(record.group.position);
      record.hingeGuide.visible = record.group.visible && state.door > 0;
    }
    record.label.hidden = !state.labels || !record.group.visible;
    record.leader.style.display = record.label.hidden ? 'none' : '';
  }

  dimensionsGroup.visible = state.dimensions;
  updateFocus();
}

function updatePartLabels(){
 if (!state.labels) return;
 scene.updateMatrixWorld();
 camera.updateMatrixWorld();
 const bounds=host.getBoundingClientRect();
 const candidates=[];
 for(const record of records){
  if(!record.label)continue;
  if(!state.labels||!record.group.visible){
   record.label.hidden=true;
   record.leader.style.display='none';
   continue;
  }
  const {anchor,width,height}=recordLabelAnchors.get(record.label);
  const point=record.group.localToWorld(anchor.clone());
  section.clampLabel(point);
  point.project(camera);
  const visible=point.z>=-1&&point.z<=1&&Math.abs(point.x)<=1.15&&Math.abs(point.y)<=1.15;
  record.label.hidden=true;
  record.leader.style.display='none';
  if(visible){
   candidates.push({
    label:record.label,
    leader:record.leader,
    x:(point.x+1)*bounds.width/2,
    y:(1-point.y)*bounds.height/2,
    width,
    height,
   });
  }
 }
 candidates.sort((a,b)=>a.y-b.y||a.x-b.x);
 const placed=[];
 for(const candidate of candidates){
  const gap=5;
  const stepX=Math.max(candidate.width,100)+gap;
  const stepY=candidate.height+gap;
  let position=null;
  const offsets=[];

  for(let row=-8;row<=8;row++){
   for(let column=-8;column<=8;column++){
    offsets.push({
     x:column*stepX,
     y:row*stepY,
     distance:Math.hypot(column*stepX,row*stepY),
    });
   }
  }

  offsets.sort((a,b)=>a.distance-b.distance);

  for(const offset of offsets){
   const x=candidate.x+offset.x;
   const y=candidate.y+offset.y;
   const withinBounds=x>=candidate.width/2&&x<=bounds.width-candidate.width/2&&
    y>=candidate.height/2&&y<=bounds.height-candidate.height/2;
   const overlaps=placed.some(other=>
    Math.abs(x-other.x)<(candidate.width+other.width)/2+gap&&
    Math.abs(y-other.y)<(candidate.height+other.height)/2+gap
   );

   if(withinBounds&&!overlaps){
    position={x,y};
    break;
   }
  }

  const {x,y}=position??candidate;
  candidate.label.style.transform=`translate(-50%, -50%) translate(${x}px, ${y}px)`;
  candidate.label.hidden=false;
  candidate.leader.style.display='';
  candidate.leader.setAttribute('x1',String(candidate.x));
  candidate.leader.setAttribute('y1',String(candidate.y));
  candidate.leader.setAttribute('x2',String(x));
  candidate.leader.setAttribute('y2',String(y));
  candidate.leader.hidden=false;
  candidate.label.hidden=false;
  placed.push({...candidate,x,y});
 }
}
function labelSprite(text){const canvas=document.createElement('canvas');canvas.width=512;canvas.height=128;const ctx=canvas.getContext('2d');ctx.fillStyle='#f9f7f0';ctx.fillRect(0,0,512,128);ctx.fillStyle='#53634f';ctx.textAlign='center';ctx.textBaseline='middle';ctx.font='500 44px sans-serif';ctx.fillText(text,256,65);const texture=new THREE.CanvasTexture(canvas);texture.colorSpace=THREE.SRGBColorSpace;const sprite=new THREE.Sprite(new THREE.SpriteMaterial({map:texture,depthTest:false,transparent:true}));sprite.scale.set(7.3,1.825,1);sprite.renderOrder=10;return sprite;}
function addDimension(start,end,text,labelPosition){const line=new THREE.Line(new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(...start),new THREE.Vector3(...end)]),new THREE.LineBasicMaterial({color:0x8a967f,transparent:true,opacity:.8}));dimensionsGroup.add(line);const label=labelSprite(text);label.position.set(...labelPosition);dimensionsGroup.add(label);}
function makeDimensions(){const [w,d,h]=model.dimensions;dimensionsGroup=new THREE.Group();addDimension([0,-4,.1],[w,-4,.1],`${inch(w)} W`,[w/2,-4,.2]);addDimension([w+3,0,.1],[w+3,d,.1],`${inch(d)} D`,[w+3,d/2,.2]);addDimension([w+4,d,0],[w+4,d,h],`${inch(h)} H`,[w+4,d,h/2]);scene.add(dimensionsGroup);}
function setView(view){
 const [w,d,h]=model.dimensions;
 target.set(w/2,d/2-4,h/2);
 const distance=Math.max(w,d,h)*2.7;
 camera.up.set(0,0,1);

 if(view==='front'){
  camera.position.set(w/2,-distance,h/2);
 }else if(view==='rear'){
  camera.position.set(w/2,d+distance,h/2);
 }else if(view==='top'){
  camera.position.set(w/2,target.y-.01,distance+h);
 }else{
  const scale=host.clientWidth<600?.73:1;
  camera.position.set(w/2+50*scale,(d/2-4)-85*scale,h/2+43*scale);
 }

 orbit.target.copy(target);
 camera.lookAt(target);
 orbit.update();
 for(const button of document.querySelectorAll('[data-view]')){
  button.setAttribute('aria-pressed',String(button.dataset.view===view));
 }
}
function updateGeometry() {
  measurement.clear();
  sync();
}

function buildChecks() {
  const list = $('engineering-list');
  const checks = model.engineering ?? [];
  $('check-count').textContent = checks.length || '';
  if (!checks.length) {
    list.textContent = 'No engineering checks in this export.';
    return;
  }

  for (const check of checks) {
    const names = check.parts.filter(name => records.some(record => record.part.name === name));
    const card = document.createElement(names.length ? 'button' : 'div');
    card.className = 'check';
    card.dataset.status = check.status;
    card.dataset.checkId = check.id;

    const badge = document.createElement('span');
    badge.className = 'check-status';
    badge.textContent = check.status;
    const heading = document.createElement('strong');
    heading.textContent = check.title;
    const detail = document.createElement('span');
    detail.className = 'check-detail';
    detail.textContent = check.detail;
    card.append(badge, heading, detail);

    if (names.length) {
      const parts = document.createElement('span');
      parts.className = 'check-parts';
      parts.textContent = names.map(name => labelNames.get(name) ?? partTitle(name)).join(' · ');
      card.append(parts);
      card.type = 'button';
      card.addEventListener('click', () => {
        select(null);
        activeCheck = activeCheck === check ? null : check;
        if (activeCheck) section.reset();
        updateGeometry();
      });
    }
    list.append(card);
  }
}

function choosePart(value) {
  const record = value === '' ? null : records[Number(value)];
  if (record && !isolated) {
    activeCheck = null;
    if (frontNames.has(record.part.name)) state.fronts = true;
    if (record.part.kind === 'top') state.top = true;
    if (record.envelope) state.envelopes = true;
  }
  select(record);
  if (record && !record.group.visible) section.reset();
  updateGeometry();
}

function pick(event) {
  const start = lastPointer;
  lastPointer = null;
  if (!start || start.id !== event.pointerId || Math.hypot(event.clientX - start.x, event.clientY - start.y) > 5) return;

  const box = renderer.domElement.getBoundingClientRect();
  pointer.set((event.clientX - box.left) / box.width * 2 - 1, -(event.clientY - box.top) / box.height * 2 + 1);
  scene.updateMatrixWorld();
  camera.updateMatrixWorld();
  raycaster.setFromCamera(pointer, camera);
  const meshes = records.filter(record => record.group.visible && (!activeCheck || record.highlighted))
    .map(record => record.mesh);
  const hit = raycaster.intersectObjects(meshes, false).find(hit => section.includes(hit.point));

  if (measurement.active) {
    if (hit) measurement.add(hit.point);
    return;
  }
  if (!hit && isolated) return;
  select(hit?.object.userData.record ?? null);
  sync();
}

function wireControls() {
  measurement = createMeasurement(host, camera);
  section = createSection(model.dimensions, updateGeometry);
  buildChecks();

  for (const [key, field] of Object.entries(fields)) {
    field.addEventListener('input', () => {
      state[key] = field.type === 'checkbox' ? field.checked : Number(field.value);
      if (['fronts', 'top', 'envelopes'].includes(key)) {
        isolated = false;
        activeCheck = null;
      }
      if (key === 'labels' || key === 'dimensions') sync();
      else updateGeometry();
    });
  }
  $('stowed').addEventListener('click', () => {
    for (const key of extensions) state[key] = 0;
    state.door = 0;
    updateGeometry();
  });
  $('deployed').addEventListener('click', () => {
    for (const key of extensions) state[key] = Number(fields[key].max);
    updateGeometry();
  });
  $('reset').addEventListener('click', () => {
    Object.assign(state, defaults);
    activeCheck = null;
    section.reset();
    measurement.reset();
    select(null);
    sync();
    setView('iso');
  });
  $('inspect-cups').addEventListener('click', () => {
    const door = records.find(record => record.isDoor);
    Object.assign(state, { door: 0, fronts: true, explode: 0, labels: false, dimensions: false });
    section.reset();
    measurement.reset();
    activeCheck = null;
    select(door);
    isolated = true;
    sync();
    setView('rear');
    orbit.target.set(...door.part.center);
    camera.position.copy(orbit.target);
    camera.position.y += door.part.size[2] * 1.85;
    orbit.update();
  });
  $('part-select').addEventListener('change', event => choosePart(event.target.value));
  $('isolate').addEventListener('click', () => {
    isolated = !isolated;
    activeCheck = null;
    updateGeometry();
  });
  $('clear-focus').addEventListener('click', () => {
    activeCheck = null;
    select(null);
    updateGeometry();
  });
  for (const button of document.querySelectorAll('[data-view]')) {
    button.addEventListener('click', () => setView(button.dataset.view));
  }

  renderer.domElement.addEventListener('pointerdown', event => {
    lastPointer = event.isPrimary && event.button === 0
      ? { id: event.pointerId, x: event.clientX, y: event.clientY }
      : null;
  });
  renderer.domElement.addEventListener('pointerup', pick);
  renderer.domElement.addEventListener('pointercancel', () => {
    lastPointer = null;
  });
  $('measure').disabled = false;
}

function resize(){const {width,height}=host.getBoundingClientRect();if(!width||!height)return;renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,2));renderer.setSize(width,height,false);camera.aspect=width/height;camera.updateProjectionMatrix();}
async function init(){try{
 const response=await fetch('./model.json',{credentials:'same-origin'});if(!response.ok)throw Error('Model data is unavailable. Rebuild the viewer and reload this page.');model=await response.json();
 if(!Array.isArray(model.parts)||!model.parts.length||!Array.isArray(model.dimensions)||model.dimensions.length!==3||!model.dimensions.every(n=>Number.isFinite(n)&&n>0))throw Error('The model data is incomplete. Rebuild the viewer and reload this page.');
 try{renderer=new THREE.WebGLRenderer({antialias:true,alpha:false});}catch{throw Error('This browser could not start WebGL. Enable hardware acceleration or open the viewer in another browser.');}
 renderer.setClearColor(0xeeeae2);renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.25;renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;
 renderer.localClippingEnabled = true;
 renderer.domElement.setAttribute('aria-label','Cabinet model. Drag to orbit and scroll to zoom. Use camera buttons and part selector for keyboard controls.');renderer.domElement.setAttribute('role','img');host.append(renderer.domElement);
 renderer.domElement.addEventListener('webglcontextlost',e=>{e.preventDefault();stopped=true;cancelAnimationFrame(frame);fail('The graphics connection was interrupted. Reload this page to restore the model.');});
 scene=new THREE.Scene();scene.fog=new THREE.Fog(0xeeeae2,160,300);scene.add(new THREE.HemisphereLight(0xfffcf4,0x90977b,2.4));
 const key=new THREE.DirectionalLight(0xfff4df,3.3);key.position.set(-25,-45,90);key.castShadow=true;key.shadow.mapSize.set(2048,2048);Object.assign(key.shadow.camera,{left:-65,right:65,top:65,bottom:-65,near:1,far:220});key.shadow.normalBias=.08;key.shadow.bias=-.00025;key.target.position.set(15,4,10);scene.add(key,key.target);
 const fill=new THREE.DirectionalLight(0xe0ebe8,1.4);fill.position.set(55,45,50);scene.add(fill);
 const floor=new THREE.Mesh(new THREE.PlaneGeometry(600,600),new THREE.MeshStandardMaterial({color:0xeeeae2,roughness:1}));floor.position.z=-.12;floor.receiveShadow=true;scene.add(floor);
 const grid=new THREE.GridHelper(140,28,0xc6ccbd,0xd9dcd1);grid.rotation.x=Math.PI/2;grid.position.set(15,0,-.1);grid.material.transparent=true;grid.material.opacity=.34;scene.add(grid);
 camera=new THREE.PerspectiveCamera(37,1,.1,500);camera.up.set(0,0,1);target=new THREE.Vector3();orbit=new OrbitControls(camera,renderer.domElement);orbit.enableDamping=true;orbit.dampingFactor=.08;orbit.minDistance=25;orbit.maxDistance=190;orbit.maxPolarAngle=Math.PI*.49;orbit.screenSpacePanning=true;
 model.parts.forEach(addPart);makeDimensions();const [w,d,h]=model.dimensions;$('width-value').textContent=inch(w);$('depth-value').textContent=inch(d);$('height-value').textContent=inch(h);
 fields.toilet.max = String(model.parameters.toilet_travel);
 fields.dog.max = String(model.parameters.dog_travel);
 fields.drawers.max = String(model.storageDrawers.preview_travel_inches);
 wireControls();sync();setView('iso');const observer=new ResizeObserver(resize);observer.observe(host);resize();window.addEventListener('resize',resize);controlsField.disabled=false;status.hidden=true;
 window.__cabinetViewer = Object.freeze({
   getState: () => ({ ...state, partCount: records.length, selected: selected?.part.name ?? null }),
   getInspection: () => ({
     ...section.snapshot(),
     ...measurement.snapshot(),
     isolated,
     checkId: activeCheck?.id ?? null,
     highlighted: records.filter(record => record.highlighted).map(record => record.part.name),
   }),
   getPart(name) {
     const record = records.find(record => record.part.name === name);
     if (!record) return null;
     scene.updateMatrixWorld(true);
     camera.updateMatrixWorld(true);
     const center = new THREE.Vector3(...record.part.center).sub(record.pivot).applyMatrix4(record.group.matrixWorld);
     return {
       name,
       visible: record.group.visible,
       highlighted: record.highlighted,
       position: record.group.position.toArray(),
       rotation: record.group.rotation.z,
       center: center.toArray(),
       screen: center.clone().project(camera).toArray(),
       size: [...record.part.size],
     };
   },
   setView,
 });
 function render() {
   if (stopped) return;
   orbit.update();
   updatePartLabels();
   measurement.draw();
   renderer.render(scene, camera);
   frame = requestAnimationFrame(render);
 }
 render();
 }catch(error){fail(error instanceof Error?error.message:'Reload the page to try again.');}}
init();
