import * as THREE from 'three';

const $ = id => document.getElementById(id);
const axes = {
  x: { index: 0, origin: 'From left edge', sign: -1 },
  y: { index: 1, origin: 'From countertop front edge', sign: 1 },
  z: { index: 2, origin: 'Above floor', sign: -1 },
};

export function createSection(dimensions, onChange) {
  const axis = $('section-axis');
  const slider = $('section-position');
  const flip = $('section-flip');
  const plane = new THREE.Plane();
  const planes = [plane];

  function reset() {
    axis.value = 'off';
    flip.checked = false;
  }

  function update(records) {
    const key = axis.value;
    const cut = axes[key];
    $('section-controls').hidden = !cut;

    if (cut) {
      // Include the pull-outs in front of the origin and separated parts outside the case.
      let min = 0;
      let max = dimensions[cut.index];
      for (const { part, group } of records) {
        const center = part.center[cut.index] + group.position[key];
        const half = part.size[cut.index] / 2;
        min = Math.min(min, center - half);
        max = Math.max(max, center + half);
      }

      slider.min = Math.floor(min * 16) / 16;
      slider.max = Math.ceil(max * 16) / 16;
      const position = slider.valueAsNumber;
      plane.normal.set(0, 0, 0);
      plane.normal[key] = flip.checked ? -cut.sign : cut.sign;
      plane.constant = -position * plane.normal[key];
      $('section-origin').textContent = cut.origin;
      $('section-value').textContent = `${position}″`;
    }

    for (const { mesh, edges, part, group } of records) {
      mesh.material.clippingPlanes = cut ? planes : null;
      edges.material.clippingPlanes = cut ? planes : null;
      if (!cut || !group.visible) continue;

      const center = part.center[cut.index] + group.position[key];
      const distance = plane.normal[key] * center + plane.constant;
      group.visible = distance + part.size[cut.index] / 2 >= 0;
    }
  }

  axis.addEventListener('change', () => {
    const cut = axes[axis.value];
    flip.checked = false;
    if (cut) {
      slider.min = 0;
      slider.max = dimensions[cut.index];
      slider.value = dimensions[cut.index] / 2;
    }
    onChange();
  });
  slider.addEventListener('input', onChange);
  flip.addEventListener('change', onChange);

  return {
    reset,
    update,
    includes: point => axis.value === 'off' || plane.distanceToPoint(point) >= 0,
    clampLabel(point) {
      if (axis.value !== 'off' && plane.distanceToPoint(point) < 0) {
        plane.projectPoint(point, point);
      }
    },
    snapshot: () => ({
      sectionAxis: axis.value,
      sectionPosition: axis.value === 'off' ? null : slider.valueAsNumber,
      sectionFlipped: flip.checked,
    }),
  };
}

export function createMeasurement(host, camera) {
  const toggle = $('measure');
  const clearButton = $('measure-clear');
  const result = $('measure-result');
  const markers = [$('measure-a'), $('measure-b')];
  const line = $('measure-line');
  const points = [];
  const projected = new THREE.Vector3();
  let active = false;
  let distance = null;

  function clear() {
    points.length = 0;
    distance = null;
    result.textContent = 'Pick the first surface point';
    clearButton.disabled = true;
    $('measure-overlay').hidden = true;
  }

  function setActive(value) {
    active = value;
    clear();
    toggle.setAttribute('aria-pressed', String(active));
    host.classList.toggle('measuring', active);
    $('measure-bar').hidden = !active;
  }

  function add(point) {
    if (points.length === 2) clear();
    points.push(point);
    clearButton.disabled = false;
    $('measure-overlay').hidden = false;
    markers[1].style.display = line.style.display = points.length === 2 ? '' : 'none';
    if (points.length === 1) {
      result.textContent = 'Pick the second surface point';
      return;
    }

    distance = points[0].distanceTo(points[1]);
    result.textContent = `${distance.toFixed(3)}″ · ${(distance * 25.4).toFixed(1)} mm`;
  }

  function draw() {
    if (!points.length) return;
    const width = host.clientWidth;
    const height = host.clientHeight;
    for (const [index, point] of points.entries()) {
      projected.copy(point).project(camera);
      const x = (1 + projected.x) * width / 2;
      const y = (1 - projected.y) * height / 2;
      markers[index].setAttribute('cx', x);
      markers[index].setAttribute('cy', y);
      line.setAttribute(`x${index + 1}`, x);
      line.setAttribute(`y${index + 1}`, y);
    }
  }

  toggle.addEventListener('click', () => setActive(!active));
  clearButton.addEventListener('click', clear);
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && active) setActive(false);
  });

  return {
    get active() { return active; },
    add,
    clear,
    draw,
    reset: () => setActive(false),
    snapshot: () => ({ measuring: active, points: points.map(point => point.toArray()), distance }),
  };
}
