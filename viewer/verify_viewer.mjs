import assert from 'node:assert/strict';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const out=path.join(path.dirname(fileURLToPath(import.meta.url)),'dist');
import { mkdir } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { homedir } from 'node:os';
import { chromium } from 'playwright';
const base='http://127.0.0.1:8765';
const cached=path.join(homedir(),'.cache/ms-playwright/chromium-1243/chrome-linux64/chrome');
const browser=await chromium.launch({headless:true,executablePath:process.env.CABINET_BROWSER_PATH||(existsSync(cached)?cached:chromium.executablePath()),args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
const page=await browser.newPage({viewport:{width:1440,height:1000},deviceScaleFactor:1});
const errors=[],external=[];
page.on('pageerror',e=>errors.push(e.message));
page.on('console',m=>{if(m.type()==='error')errors.push(m.text());});
page.on('request',r=>{const u=new URL(r.url());if(['http:','https:'].includes(u.protocol)&&u.origin!==base)external.push(u.href);});
const state=()=>page.evaluate(()=>window.__cabinetViewer.getState());
const part=name=>page.evaluate(name=>window.__cabinetViewer.getPart(name),name);
const close=(a,b)=>assert.ok(Math.abs(a-b)<1e-6,`${a} != ${b}`);
const range=(id,value)=>page.locator(`#${id}`).evaluate((el,value)=>{el.value=String(value);el.dispatchEvent(new Event('input',{bubbles:true}));},value);
const settle=()=>page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));

async function verifyDoor(model) {
  const closed = await part('tank_access_door');
  const [width, thickness, height] = closed.size;
  const right = closed.center[0] + width / 2;
  const front = closed.center[1] - thickness / 2;
  const divider = await part('divider');
  const leftSide = await part('left_side');
  const fixedFront = await part('upper_fixed_front');
  const toiletFront = await part('toilet_drawer_front');

  close(closed.center[2] + height / 2, fixedFront.center[2] + fixedFront.size[2] / 2);
  close(closed.center[2] - height / 2, toiletFront.center[2] - toiletFront.size[2] / 2);
  for (const panel of [divider, leftSide, await part('right_side')]) {
    close(panel.center[1] - panel.size[1] / 2 - front - thickness, model.parameters.front_gap);
  }

  await page.click('[data-view="top"]');
  await page.uncheck('#top');
  for (const angle of [45, 90]) {
    await range('door', angle);
    const door = await part('tank_access_door');
    const rad = angle * Math.PI / 180;
    close(door.center[0], right - (width * Math.cos(rad) + thickness * Math.sin(rad)) / 2);
    close(door.center[1], front + (thickness * Math.cos(rad) - width * Math.sin(rad)) / 2);
    assert.deepEqual((await part('divider')).center, divider.center);
    assert.deepEqual((await part('toilet_drawer_front')).center, toiletFront.center);
  }
  const tank = await part('COMET_19L_reserved_envelope');
  assert.ok(right - thickness > tank.center[0] + tank.size[0] / 2, 'Tank clears the open door preview');
  await settle();
  await page.screenshot({ path: path.join(out, 'qa-door-open.png') });
  await page.click('#inspect-cups');
  await settle();
  assert.equal((await part('tank_access_door')).rotation, 0);
  assert.equal((await part('divider')).visible, false);
  assert.match(await page.innerText('#part-size'), /35 × 13 mm blind pockets/);
  await page.screenshot({ path: path.join(out, 'qa-hinge-cups.png') });
  await page.click('#reset');
  await range('door', 90);
  await page.click('#stowed');
  assert.deepEqual((await part('tank_access_door')).center, closed.center);
  await page.click('#reset');
}

async function verifyDogShelf(model) {
  await range('dog', 7.5);
  const moving = [
    'dog_edge_left', 'dog_edge_right', 'dog_sync_rod_installation_envelope',
    'dog_lock_left_installation_envelope', 'dog_release_right_installation_envelope',
  ];
  const fixed = [
    'dog_movento_left_installation_envelope', 'dog_latch_right_installation_envelope',
    'toilet_sled', 'drawer_1_front',
  ];
  for (const name of [...moving, ...fixed]) {
    const original = model.parts.find(entry => entry.name === name);
    close((await part(name)).center[1], original.center[1] - (moving.includes(name) ? 7.5 : 0));
  }

  await page.locator('#dog').press('End');
  await page.click('[data-check-id="dog-slides"]');
  assert.ok((await part('dog_lock_right_installation_envelope')).highlighted);
  assert.ok((await part('dog_movento_left_installation_envelope')).highlighted);
  await settle();
  await page.screenshot({ path: path.join(out, 'qa-dog-lock.png') });
  await page.click('#reset');
}

async function verifyStorageTravel(model) {
  const slider = page.getByRole('slider', { name: 'Storage drawers' });
  await slider.press('Home');
  await slider.press('ArrowRight');
  assert.equal(await page.innerText('#drawers-value'), '0.25″');
  assert.equal(await page.getAttribute('#stowed', 'aria-pressed'), 'false');

  const travel = model.storageDrawers.preview_travel_inches;
  await range('drawers', travel / 2);
  for (const entry of model.parts) {
    const moves = /^drawer_[12]_(front|inner_front|left|right|back|bottom)$/.test(entry.name);
    const center = (await part(entry.name)).center;
    close(center[1], entry.center[1] - (moves ? travel / 2 : 0));
  }

  await slider.press('End');
  await settle();
  await page.screenshot({ path: path.join(out, 'qa-storage-extended.png') });
  for (const index of [1, 2]) {
    const face = await part(`drawer_${index}_front`);
    close(face.center[1] - face.size[1] / 2, model.parameters.front_overhang - travel);
    const back = await part(`drawer_${index}_back`);
    close(back.center[1] + back.size[1] / 2, model.parameters.front_overhang + face.size[1]);
  }

  await page.click('#stowed');
  assert.equal(await slider.inputValue(), '0');
  await page.click('#deployed');
  assert.equal(Number(await slider.inputValue()), travel);
  await slider.press('ArrowLeft');
  assert.equal(await page.getAttribute('#deployed', 'aria-pressed'), 'false');
  await page.click('#reset');
}

async function verifyWaterPassage(model) {
  await page.uncheck('#envelopes');
  await page.click('[data-check-id="water-passage"]');
  const route = await part('water_passage_installation_envelope');
  assert.ok(route.visible && route.highlighted);
  const tank = await part('COMET_19L_reserved_envelope');
  const sled = await part('toilet_sled');
  const { water_entry_diameter, water_entry_height, water_entry_from_wall } = model.parameters;
  close(route.center[1], model.dimensions[1] - water_entry_from_wall);
  close(route.size[1], water_entry_diameter);
  close(route.center[2] - route.size[2] / 2, water_entry_height - water_entry_diameter / 2);
  assert.ok(route.center[1] - route.size[1] / 2 > tank.center[1] + tank.size[1] / 2);
  assert.ok(water_entry_height + water_entry_diameter / 2 < sled.center[2] - sled.size[2] / 2);

  await page.click('[data-view="rear"]');
  await settle();
  await page.screenshot({ path: path.join(out, 'qa-water-route.png') });
  await page.click('#reset');
}

async function verifyInspection(model) {
  await page.selectOption('#section-axis', 'x');
  assert.equal((await part('right_side')).visible, false);
  await page.check('#section-flip');
  assert.equal((await part('left_side')).visible, false);
  assert.equal((await part('right_side')).visible, true);
  await page.selectOption('#section-axis', 'y');
  await page.click('#deployed');
  const deployedEdge = model.parameters.front_overhang - model.parameters.toilet_travel;
  assert.ok(Number(await page.getAttribute('#section-position', 'min')) <= deployedEdge);

  await page.uncheck('#top');
  await page.uncheck('#envelopes');
  await page.selectOption('#section-axis', 'z');
  await page.click('[data-check-id="sink-template"]');
  for (const name of ['countertop', 'VA930_sink_reserved_envelope']) {
    const entry = await part(name);
    assert.ok(entry.visible && entry.highlighted, `Reveal hidden part: ${name}`);
  }
  await page.screenshot({ path: path.join(out, 'qa-engineering.png') });

  await page.click('#reset');
  await page.click('[data-view="front"]');
  const index = model.parts.findIndex(entry => entry.name === 'tank_access_door');
  await page.selectOption('#part-select', String(index));
  await page.click('#isolate');
  assert.equal((await part('divider')).visible, false);
  await page.click('#measure');
  await settle();
  const canvas = await page.locator('#canvas-host canvas').boundingBox();
  const [x, y] = (await part('tank_access_door')).screen;
  for (const delta of [-25, 25]) {
    await page.mouse.click(canvas.x + (1 + x) * canvas.width / 2 + delta, canvas.y + (1 - y) * canvas.height / 2);
  }
  const result = await page.innerText('#measure-result');
  const [inches, mm] = result.match(/[0-9.]+/g).map(Number);
  assert.ok(inches > 0 && Math.abs(inches * 25.4 - mm) < 0.07, result);
  await page.click('#reset');
  assert.equal((await part('divider')).visible, true);
  assert.equal(await page.isVisible('#measure-overlay'), false);
}

async function verifyComparisons(model) {
  await page.setViewportSize({ width: 1280, height: 960 });
  await page.goto(`${base}/compare.html`);
  await page.waitForSelector('#workbench:enabled');
  const status = page.locator('#comparison .summary strong').first();
  const { sink_cutout_width_mm: width, sink_cutout_depth_mm: depth } = model.parameters;
  const top = model.parts.find(entry => entry.name === 'countertop');
  const [w, d, t] = top.size;
  close(top.volumeIn3, (w * d - width * depth / 25.4 ** 2) * t);
  assert.equal(await page.inputValue('#proposal-a'), 'structural');
  assert.ok((await status.innerText()).includes(`${width} × ${depth} mm`));
  await page.uncheck('#sink');
  await page.click('[data-view="top"]');
  await page.click('#center');
  await settle();
  await page.screenshot({ path: path.join(out, 'qa-shifted-cutout.png') });
  await page.click('#reset');
  await page.selectOption('#proposal-b', 'subtop');
  await page.selectOption('#proposal-a', 'flat');
  await range('proposal-a-web', 0.75);
  await page.click('#baseline');
  assert.match(await status.innerText(), /front overlap/i);
  await page.screenshot({ path: path.join(out, 'qa-subtop.png') });
  await page.click('#center');
  // The shallower case cannot fit two ¾″ webs around the reserved sink.
  assert.match(await status.innerText(), /overlap/i);
  await range('proposal-a-web', 0.625);
  assert.doesNotMatch(await status.innerText(), /overlap/i);
  await range('proposal-a-web', 1.5);
  assert.match(await status.innerText(), /overlap/i);
  await page.click('#reset');
  await settle();
  await page.screenshot({ path: path.join(out, 'qa-comparison.png'), fullPage: true });

  await page.selectOption('#proposal-a', 'vertical');
  await page.selectOption('#proposal-b', 'structural');
  await page.click('[data-view="divider"]');
  await page.click('#center');
  await page.setViewportSize({ width: 390, height: 844 });
  await settle();
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'Mobile comparison');
  await page.screenshot({ path: path.join(out, 'qa-comparison-mobile.png'), fullPage: true });
}

async function verifyMaterials(model) {
  await page.goto(`${base}/review.html`);
  await page.locator('#content').waitFor();
  const panels = model.parts.filter(part => part.panel);
  const volume = panels.reduce((sum, panel) => sum + panel.volumeIn3, 0);
  assert.ok(volume > 0);

  await page.fill('#density', '');
  assert.doesNotMatch(await page.innerText('#weight'), /NaN|lb/);
  await page.fill('#density', '37.5');
  assert.equal(await page.innerText('#weight'), `${(volume * 37.5 / 1728).toFixed(1)} lb`);

  for (const length of [96, 48]) {
    await page.selectOption('#stock', String(length));
    const layouts = await page.locator('#layouts svg').evaluateAll(sheets => sheets.map(sheet =>
      Array.from(sheet.querySelectorAll('rect'), rect => ({
        name: rect.querySelector('title').textContent.split(':')[0],
        x: Number(rect.getAttribute('x')),
        y: Number(rect.getAttribute('y')),
        w: Number(rect.getAttribute('width')),
        h: Number(rect.getAttribute('height')),
      }))
    ));
    assert.deepEqual(
      layouts.flat().map(piece => piece.name).sort(),
      panels.map(panel => panel.name.replaceAll('_', ' ')).sort(),
      'Every panel has exactly one blank'
    );

    for (const sheet of layouts) {
      for (const [index, a] of sheet.entries()) {
        assert.ok(a.x >= 0.25 && a.y >= 0.25 && a.x + a.w <= length - 0.25 && a.y + a.h <= 47.75, a.name);
        for (const b of sheet.slice(index + 1)) {
          assert.ok(
            a.x + a.w + 0.25 <= b.x || b.x + b.w + 0.25 <= a.x ||
            a.y + a.h + 0.25 <= b.y || b.y + b.h + 0.25 <= a.y,
            `Blank spacing: ${a.name}, ${b.name}`
          );
        }
      }
    }
  }
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), 'Mobile stock layout');
  await page.screenshot({ path: path.join(out, 'qa-materials.png') });
}

try{
 await mkdir(out,{recursive:true});
 await page.goto(base,{waitUntil:'networkidle'});
 await page.waitForFunction(()=>window.__cabinetViewer&&document.querySelector('#loading').hidden);
 const model=await page.evaluate(async()=>(await fetch('./model.json')).json());
 assert.equal(Number(await page.locator('#toilet').getAttribute('max')),model.parameters.toilet_travel,'Toilet control follows model travel');
 assert.equal(Number(await page.locator('#dog').getAttribute('max')),model.parameters.dog_travel,'Dog control follows model travel');
 assert.equal((await state()).partCount,model.parts.length);
 assert.equal(await page.locator('#part-select option').count(),model.parts.length+1);
 const partLabels=page.locator('.component-label[data-part-label]');
 assert.equal(await partLabels.count(),model.parts.length,'Every model part has a label');
 const labeledParts=await partLabels.evaluateAll(labels=>labels.map(label=>label.dataset.partLabel));
 assert.deepEqual(new Set(labeledParts),new Set(model.parts.map(part=>part.name)),'Part labels cover each unique model part');
 const labelLeaders=page.locator('.part-label-leader');
 assert.equal(await labelLeaders.count(),model.parts.length,'Every part label has a leader line');
 const lowerDrawerLabel=page.locator('.component-label[data-part-label="drawer_1_front"]');
 const lowerDrawerLeader=page.locator('.part-label-leader[data-part-label="drawer_1_front"]');
 const greywaterAccessLabel=page.locator('.component-label[data-part-label="tank_access_door"]');
 const sinkEnvelopeLabel=page.locator('.component-label[data-part-label="VA930_sink_reserved_envelope"]');
 const countertopLabel=page.locator('.component-label[data-part-label="countertop"]');
 const dogFrontLabel=page.locator('.component-label[data-part-label="dog_front"]');
 assert.equal(await lowerDrawerLabel.textContent(),'Lower drawer');
 assert.equal(await lowerDrawerLabel.isVisible(),false,'Component labels start hidden');
 await page.locator('#labels').check();
 assert.equal(await greywaterAccessLabel.isVisible(),true,'Greywater access label is visible');
 assert.equal(await countertopLabel.isVisible(),true,'Countertop label is visible');
 assert.equal(await dogFrontLabel.textContent(),'Dog platform face');
 assert.equal(await dogFrontLabel.isVisible(),true,'Dog platform face label is visible');
 await page.locator('#labels').uncheck();
 assert.equal(await lowerDrawerLabel.isVisible(),false,'Component label toggle hides labels');
 assert.equal(await lowerDrawerLeader.isVisible(),false,'Part label toggle hides leader lines');
 await page.locator('#labels').check();
 await settle();
 assert.equal(await lowerDrawerLabel.isVisible(),true,'Component label toggle restores labels');
 const leaderState=await lowerDrawerLeader.evaluate(line=>({
  display:getComputedStyle(line).display,
  x1:Number(line.getAttribute('x1')),
  y1:Number(line.getAttribute('y1')),
  x2:Number(line.getAttribute('x2')),
  y2:Number(line.getAttribute('y2')),
 }));
 assert.notEqual(leaderState.display,'none','Part label toggle restores leader lines');
 assert.ok(leaderState.x1!==leaderState.x2||leaderState.y1!==leaderState.y2,'Leader line has length');
 const top = await part('countertop');
 const edge = top.center[1] - top.size[1] / 2;
 for (const name of ['tank_access_door', 'upper_fixed_front', 'drawer_1_front',
                     'drawer_2_front', 'dog_front', 'toilet_drawer_front']) {
   const face = await part(name);
   close(face.size[1], model.parameters.front_thickness);
   close(face.center[1] - face.size[1] / 2 - edge, model.parameters.front_overhang);
 }
 const foot=await part('c_pillar_foot_illustrative');
 assert.deepEqual(foot.size,[model.parameters.c_pillar_foot_width,model.parameters.c_pillar_foot_depth,model.parameters.c_pillar_foot_height]);
 close(foot.center[0],model.parameters.c_pillar_foot_width/2);
 close(foot.center[1],model.dimensions[1]-model.parameters.c_pillar_foot_depth/2);
 await page.locator('[data-view="rear"]').click();
 await settle();
 assert.equal(await page.locator('[data-view="rear"]').getAttribute('aria-pressed'),'true');
 await page.selectOption('#part-select',String(model.parts.findIndex(p=>p.name==='c_pillar_foot_illustrative')));
 assert.match(await page.locator('#part-size').innerText(),/Illustrative position/);
 await page.screenshot({path:path.join(out,'qa-desktop-rear.png')});
 await page.locator('[data-view="front"]').click();await settle();
 assert.ok((await part('VA930_sink_reserved_envelope')).screen[0]<(await part('toilet_335_reserved_envelope')).screen[0],'Sink must be left of toilet');
 const canvas=await page.locator('#canvas-host canvas').boundingBox(),projected=(await part('tank_access_door')).screen;
 await page.mouse.click(canvas.x+(projected[0]+1)*canvas.width/2,canvas.y+(1-projected[1])*canvas.height/2);
 assert.equal((await state()).selected,'tank_access_door','Canvas raycast selection');
 const doorIndex=model.parts.findIndex(p=>p.name==='toilet_drawer_front');
 await page.selectOption('#part-select',String(doorIndex));
 assert.equal((await state()).selected,'toilet_drawer_front');
 assert.match(await page.locator('#part-name').innerText(),/Toilet Drawer Front/);
 assert.match(await page.locator('#part-size').innerText(),/W × D × H/);
 await page.locator('#reset').click();await page.locator('.sidebar').evaluate(el=>el.scrollTop=0);await settle();await page.screenshot({path:path.join(out,'qa-desktop-stowed.png')});
 await page.locator('#labels').check();
 const leftSideLabel=page.locator('.component-label[data-part-label="left_side"]');
 await page.locator('[data-view="rear"]').click();
 await settle();
 assert.equal(await leftSideLabel.isVisible(),true,'Labels update after camera movement');
 await page.locator('[data-view="iso"]').click();
 await settle();
 const beforeToilet=await part('toilet_sled'),beforeToiletFront=await part('toilet_drawer_front'),beforeDog=await part('dog_deck');
 const beforeDogFront=await part('dog_front');
 await range('toilet',9);assert.equal((await state()).toilet,9);
 close((await part('toilet_drawer_front')).position[1]-beforeToiletFront.position[1],-9);
 await range('dog',6);assert.equal((await state()).dog,6);
 await page.locator('#deployed').click();
 close((await part('toilet_sled')).position[1]-beforeToilet.position[1],-model.parameters.toilet_travel);
 close((await part('dog_deck')).position[1]-beforeDog.position[1],-model.parameters.dog_travel);
 close((await part('dog_front')).position[1]-beforeDogFront.position[1],-model.parameters.dog_travel);
 await page.locator('#fronts').uncheck();await page.locator('#top').uncheck();
 assert.equal(await greywaterAccessLabel.isVisible(),false,'Access label hides with front panels');
 assert.equal(await sinkEnvelopeLabel.isVisible(),true,'Interior component label appears with fronts hidden');
 assert.equal(await countertopLabel.isVisible(),false,'Countertop label hides with countertop');
 for(const name of ['tank_access_door','toilet_drawer_front','countertop'])assert.equal((await part(name)).visible,false);
 await page.locator('#dimensions').check();assert.equal((await state()).dimensions,true);
 await page.locator('[data-view="iso"]').click();await settle();await page.screenshot({path:path.join(out,'qa-desktop-extended-interior.png')});
 await page.locator('#envelopes').uncheck();
 for(const p of model.parts.filter(p=>['toilet','tank','sink','pillar'].includes(p.kind)))assert.equal((await part(p.name)).visible,false,p.name);
 await page.selectOption('#part-select',String(doorIndex));assert.equal((await state()).fronts,true);assert.equal((await part('toilet_drawer_front')).visible,true);
 const unexploded=await part('left_side');await range('explode',3);assert.notDeepEqual((await part('left_side')).position,unexploded.position);
 await page.locator('#stowed').click();const stowed=await state();assert.equal(stowed.toilet+stowed.dog,0);
 await page.locator('[data-view="top"]').click();await settle();assert.ok((await part('VA930_sink_reserved_envelope')).screen[0]<(await part('toilet_335_reserved_envelope')).screen[0],'Top view keeps sink on left');assert.equal(await page.locator('[data-view="top"]').getAttribute('aria-pressed'),'true');
 await page.locator('#reset').click();
 await verifyDogShelf(model);
 await verifyStorageTravel(model);
 await verifyWaterPassage(model);
 assert.deepEqual(await state(), {
   toilet: 0, dog: 0, drawers: 0, door: 0, explode: 0,
   fronts: true, top: true, envelopes: true, dimensions: false, labels: false,
   partCount: model.parts.length, selected: null,
 });
 await verifyDoor(model);
 for (const index of [1, 2]) {
   const name = `drawer_${index}_inner_front`;
   const overlay = `drawer_${index}_front`;
   const face = await part(overlay);
   const inner = await part(name);
   const side = await part(`drawer_${index}_left`);
   const back = await part(`drawer_${index}_back`);

   close(inner.size[1], side.size[0]);
   close(inner.center[1] - inner.size[1] / 2, face.center[1] + face.size[1] / 2);
   close(side.size[1], model.storageDrawers.preview_travel_inches);
   close(back.center[1] - back.size[1] / 2 - inner.center[1] - inner.size[1] / 2, 14);
   close(back.center[1] + back.size[1] / 2 - inner.center[1] + inner.size[1] / 2, side.size[1]);
   await page.uncheck('#fronts');
   assert.equal((await part(overlay)).visible, false);
   assert.ok((await part(name)).visible);

   await page.selectOption('#part-select', String(model.parts.findIndex(entry => entry.name === name)));
   await page.click('#isolate');
   await page.click('[data-view="rear"]');
   await settle();
   assert.ok((await part(name)).visible);
   assert.equal((await part(`drawer_${index}_bottom`)).visible, false);
   assert.match(await page.innerText('#part-size'), /bottom groove/);
   await page.screenshot({ path: path.join(out, `qa-drawer-${index}.png`) });
   await page.click('#reset');
   await page.uncheck('#envelopes');
   const runner = `drawer_${index}_tandem_left_installation_envelope`;
   assert.equal((await part(runner)).visible, false);
   await page.click(`[data-check-id="drawer-${index}"]`);
   assert.ok((await part(runner)).highlighted);
   assert.ok((await part(name)).highlighted);
   await page.click(`[data-check-id="catch-${index}"]`);
   const catchSpace = await part(`drawer_${index}_southco_installation_envelope`);
   assert.ok(catchSpace.visible && catchSpace.highlighted);
   const cabinetBack = await part('back');
   const catchRear = catchSpace.center[1] + catchSpace.size[1] / 2;
   const insideBack = cabinetBack.center[1] - cabinetBack.size[1] / 2;
   assert.ok(insideBack > catchRear, 'Latched catch must clear the back panel');
   close(catchRear - catchSpace.size[1], back.center[1] + back.size[1] / 2);
   assert.equal((await part(runner)).highlighted, false);
   await page.click('[data-view="top"]');
   await settle();
   await page.screenshot({ path: path.join(out, `qa-catch-${index}.png`) });
   await page.click('#reset');
 }
 await verifyInspection(model);
 await page.setViewportSize({width:390,height:844});await page.locator('.sidebar').evaluate(el=>el.scrollTop=0);await page.locator('[data-view="iso"]').click();await settle();await page.evaluate(()=>window.scrollTo(0,0));
 assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'Mobile horizontal overflow');
 const mobileCanvas=await page.locator('#canvas-host canvas').boundingBox();assert.ok(mobileCanvas.width>300&&mobileCanvas.height>=250);
 await page.screenshot({path:path.join(out,'qa-mobile.png')});
 await verifyMaterials(model);
 await verifyComparisons(model);
 assert.deepEqual(errors,[],'Browser errors');assert.deepEqual(external,[],'External requests');
 console.log(`PASS: ${model.parts.length} parts, orientation, selection, motion, visibility, views, reset, inspection, materials, proposals, mobile and local assets.`);
}finally{await browser.close();}
