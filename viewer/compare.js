import { cutoutMargins, design, measureCabinet, proposals } from './compare-proposals.js';
import { comparisonViews } from './compare-scene.js';

const byId = id => document.getElementById(id);
const inch = value => `${Number(value.toFixed(4)) || 0}″`;
const volume = value => `${Number(value.toFixed(2))} in³`;
const size = values => values.map(inch).join(' × ');
const views = document.querySelectorAll('[data-view]');

function element(tag, text) {
  const node = document.createElement(tag);
  node.textContent = text;
  return node;
}

function instantiate(id, target) {
  const node = byId(id).content.firstElementChild.cloneNode(true);
  byId(target).append(node);
  return node;
}

function addRow(list, term, description, conflict = false) {
  const value = element('dd', description);
  value.classList.toggle('conflict', conflict);
  list.append(element('dt', term), value);
}

function makePanel(letter) {
  const preview = instantiate('preview', 'comparison');
  const analysis = instantiate('analysis', 'details');
  const select = preview.querySelector('select');
  const label = preview.querySelector('label');
  const stage = preview.querySelector('.stage');
  const summary = preview.querySelector('.summary strong');
  const dimensions = preview.querySelector('.dimensions');
  const notes = analysis.querySelector('.notes');
  const sizes = analysis.querySelector('.sizes');
  const measurements = analysis.querySelector('.measurements');

  select.id = `proposal-${letter.toLowerCase()}`;
  label.htmlFor = select.id;
  label.textContent = letter;
  select.setAttribute('aria-label', `Proposal ${letter}`);
  analysis.querySelector('.letter').textContent = letter;
  for (const [id, proposal] of Object.entries(proposals)) {
    select.add(new Option(proposal.name, id));
  }

  function configure() {
    const proposal = proposals[select.value];
    analysis.querySelector('.name').textContent = proposal.name;
    stage.setAttribute('aria-label', `Interactive model ${letter}: ${proposal.name}`);
    dimensions.replaceChildren();
    for (const control of proposal.controls) {
      const id = `${select.id}-${control.key}`;
      const label = element('label', control.label);
      label.className = 'slider';
      label.htmlFor = id;
      const input = document.createElement('input');
      Object.assign(input, {
        id,
        type: 'range',
        min: control.min,
        max: control.max,
        step: control.step,
        value: control.value,
        name: control.key,
      });
      const output = document.createElement('output');
      output.htmlFor.add(id);
      label.append(output, input);
      dimensions.append(label);
    }
    if (!proposal.controls.length) {
      dimensions.textContent = 'The CAD top stays visible because it acts as the support. No added boards.';
    }

    notes.replaceChildren();
    addRow(notes, 'Rigidity', proposal.rigidity);
    addRow(notes, 'Machining and joints', proposal.machining);
    addRow(notes, 'Mounting', proposal.mounting);
    addRow(notes, 'Plumbing and access', proposal.access);
  }

  function readDimensions() {
    const values = {};
    for (const input of dimensions.querySelectorAll('input')) {
      values[input.name] = input.valueAsNumber;
      input.labels[0].querySelector('output').value = inch(input.valueAsNumber);
    }
    return values;
  }

  function describe(cabinet, result) {
    const { stock, removed, frontGap, rearGap, sideGap, kind, railGap } = result;
    const net = stock - removed;
    const structural = kind === 'structural';
    const clash = result.conflicts.length > 0;
    const gap = Math.min(frontGap ?? Infinity, rearGap ?? Infinity, sideGap ?? Infinity);
    const frontClash = frontGap !== null && frontGap < 0;
    const rearClash = rearGap !== null && rearGap < 0;
    summary.classList.toggle('conflict', clash);
    if (structural) {
      summary.textContent = `Sink opening · ${cabinet.cutout.width} × ${cabinet.cutout.depth} mm`;
    } else if (clash) {
      const location = frontClash && rearClash ? 'Front & rear' : frontClash ? 'Front' : 'Rear';
      summary.textContent = `${location} overlap · ${inch(-gap)}`;
    } else {
      summary.textContent = `Min. sink to support · ${inch(gap)}`;
    }
    preview.querySelector('.volume').textContent = `${volume(net)} net added`;

    sizes.replaceChildren();
    for (const cut of result.cuts) {
      const count = cut.count ? `${cut.count} × ` : '';
      sizes.append(element('strong', `${count}${size(cut.size)} · ${cut.label}`));
    }
    if (kind === 'flat') {
      sizes.append(element('p', `${inch(cabinet.seat)} side seats · ${size([cabinet.plywood, 1.5])} through tabs · ${inch(sideGap)} side relief`));
    }
    if (kind === 'subtop') {
      const frontText = result.openFront ? 'open front notch' : `${inch(result.frontRim)} front strip`;
      const rearText = result.openRear ? 'open rear notch' : `${inch(result.rearRim)} rear strip`;
      sizes.append(element('p', `${inch(cabinet.seat)} side seats · ${frontText} · ${rearText}`));
    }
    if (kind === 'vertical') {
      sizes.append(element('p', 'Front and rear pairs, width × depth × height. No relief at the bowl.'));
    }
    if (structural) {
      sizes.append(element('p', 'Selected support design. The opening follows the sink in this preview.'));
    }

    measurements.replaceChildren();
    if (!structural) {
      for (const [location, gap, open] of [['Front', frontGap, result.openFront], ['Rear', rearGap, result.openRear]]) {
        if (open) {
          addRow(measurements, `${location} envelope gap`, `Open (${location.toLowerCase()} notch)`);
        } else {
          const label = gap < 0 ? 'overlap' : 'gap';
          addRow(measurements, `${location} envelope ${label}`, inch(Math.abs(gap)), gap < 0);
        }
      }
      const direction = kind === 'vertical' ? 'behind' : 'below';
      addRow(measurements, `Mount rail ${direction}`, railGap === 0 ? 'Flush · 0″' : inch(railGap));
      if (kind === 'vertical') {
        const pct = Math.round(result.railMaskedShare * 100);
        const railLabel = result.railMasked > 0
          ? `${inch(result.railMasked)} of ${inch(result.railHeight)} (${pct}%)`
          : `0″ of ${inch(result.railHeight)}`;
        addRow(measurements, 'Upper rail height masked', railLabel, result.railMasked > 0);
        if (result.fixedFaceGap < 0) {
          addRow(measurements, 'Front board vs. fixed face', `${inch(-result.fixedFaceGap)} below`, true);
        } else if (result.fixedFaceGap === 0) {
          addRow(measurements, 'Front board vs. fixed face', 'Flush · 0″');
        } else {
          addRow(measurements, 'Front board vs. fixed face', `${inch(result.fixedFaceGap)} above`);
        }
      }
    }
    addRow(measurements, 'Top in front of opening', inch(result.cutoutMargins.front));
    addRow(measurements, 'Top behind opening', inch(result.cutoutMargins.rear));
    const drawerLabel = result.drawerOverlapsPlan
      ? 'Overhead clearance to drawer box'
      : 'Drawer box Z offset (no Y overlap)';
    const drawerValue = result.drawerOverlapsPlan
      ? inch(result.drawerGap)
      : `${inch(result.drawerGap)} Z · ${inch(result.drawerHorizontalGap)} Y`;
    addRow(measurements, drawerLabel, drawerValue);
    addRow(measurements, 'Finished supports added', volume(stock));
    addRow(measurements, 'Sides and divider removed', volume(removed));
    if (Number.isFinite(cabinet.panelVolume)) {
      addRow(measurements, 'Total panel volume', volume(cabinet.panelVolume + net));
    }
  }

  return { select, dimensions, stage, configure, readDimensions, describe };
}

function initialize(model) {
  const cabinet = measureCabinet(model);
  const panels = ['A', 'B'].map(makePanel);
  const scenes = comparisonViews(panels.map(panel => panel.stage), cabinet);
  const offset = byId('offset');
  const explode = byId('explode');
  const { sink, cutout, centerOffset } = cabinet;
  offset.max = String(Math.max(1, Number(centerOffset.toFixed(4))));
  byId('center').textContent = `Try +${inch(centerOffset)}`;
  byId('warning').textContent = `All options use the same ${cutout.width} × ${cutout.depth} mm opening. Below the top, clearance checks reserve the full sink footprint. Confirm the bowl, clips and faucet with the actual hardware.`;

  function display() {
    const settings = {
      showSink: byId('sink').checked,
      showTop: byId('top').checked,
      showFronts: byId('fronts').checked,
      separation: explode.valueAsNumber,
    };
    byId('separation').value = inch(settings.separation);
    scenes.display(settings, panels.map(panel => panel.select.value));
  }

  function updatePanel(index) {
    const panel = panels[index];
    const result = design(cabinet, panel.select.value, panel.readDimensions(), offset.valueAsNumber);
    panel.describe(cabinet, result);
    scenes.views[index].update(result);
  }

  function moveSink() {
    const shift = offset.valueAsNumber;
    byId('distance').value = inch(shift);
    byId('baseline').setAttribute('aria-pressed', String(shift === 0));
    byId('center').setAttribute('aria-pressed', String(Math.abs(shift - centerOffset) < 1e-6));
    const position = shift === 0 ? 'CAD position' : 'What-if only';
    const doorGap = sink.y0 + shift - cabinet.doorBack;
    const caseGap = sink.y0 + shift - cabinet.front;
    const rear = cabinet.back - sink.y1 - shift;
    const margins = cutoutMargins({ ...sink, y0: sink.y0 + shift, y1: sink.y1 + shift }, cabinet);
    const doorPhrase = doorGap < 0
      ? `${inch(-doorGap)} into the inside of the door`
      : `${inch(doorGap)} behind the inside of the door`;
    const casePhrase = caseGap < 0
      ? `${inch(-caseGap)} ahead of the divider front`
      : caseGap === 0
        ? 'flush with the divider front'
        : `${inch(caseGap)} behind the divider front`;
    const rearPhrase = rear < 0
      ? `${inch(-rear)} into the inner back face`
      : `${inch(rear)} before the inner back face`;
    byId('sink-note').textContent = `${position}: ${doorPhrase}, ${casePhrase}, ${rearPhrase}. The opening leaves ${inch(margins.rear)} of countertop at the wall.`;
    updatePanel(0);
    updatePanel(1);
    display();
  }

  function setView(key) {
    for (const button of views) {
      button.setAttribute('aria-pressed', String(button.dataset.view === key));
    }
    if (key === 'divider' || key === 'seat') {
      explode.value = 1.6;
      byId('fronts').checked = false;
      byId('top').checked = false;
    }
    scenes.setView(key);
    display();
  }

  function reset() {
    panels[0].select.value = 'structural';
    panels[1].select.value = 'flat';
    for (const panel of panels) panel.configure();
    offset.value = 0;
    explode.value = 0;
    byId('sink').checked = true;
    byId('top').checked = false;
    byId('fronts').checked = false;
    moveSink();
    setView('upper');
  }

  for (const [index, panel] of panels.entries()) {
    panel.select.addEventListener('change', () => {
      panel.configure();
      updatePanel(index);
      display();
    });
    panel.dimensions.addEventListener('input', () => {
      updatePanel(index);
      display();
    });
  }
  for (const button of views) {
    button.addEventListener('click', () => setView(button.dataset.view));
  }
  for (const input of document.querySelectorAll('.toolbar input')) {
    input.addEventListener('input', display);
  }
  offset.addEventListener('input', moveSink);
  byId('center').addEventListener('click', () => {
    offset.value = String(centerOffset);
    moveSink();
  });
  byId('baseline').addEventListener('click', () => {
    offset.value = 0;
    moveSink();
  });
  byId('reset').addEventListener('click', reset);
  reset();
  byId('status').hidden = true;
  byId('workbench').disabled = false;
  byId('reset').disabled = false;
}

try {
  const response = await fetch('./model.json');
  if (!response.ok) throw new Error(`CAD model request failed (${response.status}).`);
  initialize(await response.json());
} catch (error) {
  byId('status').textContent = `Cannot display the comparison. ${error.message}`;
}
