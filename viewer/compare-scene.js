import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { rectangle } from './compare-proposals.js';

function finish(color, lineColor, opacity = 1) {
  const transparent = opacity < 1;
  const face = new THREE.MeshStandardMaterial({
    color, opacity, transparent,
    depthWrite: !transparent,
    side: THREE.DoubleSide,
    flatShading: true,
    polygonOffset: true,
    polygonOffsetFactor: 1,
    polygonOffsetUnits: 1,
  });
  const line = new THREE.LineBasicMaterial({ color: lineColor });

  return { face, line };
}

const wood = finish(0xdfbd8e, 0x867354);
const hardware = finish(0x808b81, 0x536459);
const support = finish(0x43966e, 0x204835);
const tab = finish(0xfa9229, 0x9c450e);
const envelope = finish(0x509ab3, 0x367995, 0.18);
const ghost = finish(0x5a655f, 0x394b40, 0.12);
const structural = finish(0x43966e, 0x204835);
const overlap = finish(0xe34627, 0x942213);

function solid(geometry, material, edges = new THREE.EdgesGeometry(geometry)) {
  const mesh = new THREE.Mesh(geometry, material.face);
  mesh.add(new THREE.LineSegments(edges, material.line));
  return mesh;
}

function cadMesh(part, material, trim = 0) {
  // The upper plywood band is solid above every CAD hole and notch. Lower
  // only its top vertices, then rebuild that band around the seats and tabs.
  function positions(values) {
    const attribute = new THREE.Float32BufferAttribute(values, 3);
    if (trim) {
      const top = part.center[2] + part.size[2] / 2;
      for (let i = 0; i < attribute.count; i++) {
        if (Math.abs(attribute.getZ(i) - top) < 0.001) {
          attribute.setZ(i, top - trim);
        }
      }
    }

    return attribute;
  }

  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', positions(part.positions));
  geometry.setIndex(part.indices);
  const edges = new THREE.BufferGeometry();
  edges.setAttribute('position', positions(part.edges));

  return solid(geometry, material, edges);
}

function profile(outline, z, height, material, holes = []) {
  const points = polygon => polygon.map(([x, y]) => new THREE.Vector2(x, y));
  const shape = new THREE.Shape(points(outline));
  shape.holes = holes.map(hole => new THREE.Path(points(hole)));
  const geometry = new THREE.ExtrudeGeometry(shape, { depth: height, bevelEnabled: false });
  geometry.translate(0, 0, z);

  return solid(geometry, material);
}

function addSeats(panel, cabinet, design, name) {
  const { plywood, bearing, seat, width, divider, front, back, top } = cabinet;
  const isDivider = name === 'divider';
  const x0 = isDivider ? divider.x0 : name === 'left_side' ? 0 : width - plywood;
  const x1 = x0 + plywood;
  const end = isDivider ? back : top.y1;
  let cursor = front;

  for (const [start, stop] of design.seats) {
    if (start > cursor) {
      panel.add(profile(rectangle(x0, x1, cursor, start), bearing, plywood, wood));
    }
    if (!isDivider) {
      const outside = name === 'left_side' ? 0 : width - seat;
      panel.add(profile(rectangle(outside, outside + seat, start, stop), bearing, plywood, wood));
    }
    cursor = stop;
  }

  if (cursor < end) {
    panel.add(profile(rectangle(x0, x1, cursor, end), bearing, plywood, wood));
  }
  if (isDivider) {
    for (const outline of design.tabs) {
      panel.add(profile(outline, bearing, plywood, tab));
    }
  }
}

function countertop(cabinet, design) {
  const { top, cutout } = cabinet;
  const material = design.kind === 'structural' ? structural : ghost;
  if (design.sink.y0 === cabinet.sink.y0) {
    return cadMesh(cabinet.parts.get('countertop'), material);
  }

  const center = (design.sink.x0 + design.sink.x1) / 2;
  const halfWidth = cutout.width / 2 / 25.4;
  const hole = rectangle(
    center - halfWidth, center + halfWidth,
    top.y0 + design.cutoutMargins.front, top.y1 - design.cutoutMargins.rear,
  );
  const outline = rectangle(top.x0, top.x1, top.y0, top.y1);
  return profile(outline, top.z0, top.z1 - top.z0, material, [hole]);
}

function group(parent) {
  const child = new THREE.Group();
  parent.add(child);
  return child;
}

function clearGeometry(parent) {
  parent.traverse(object => object.geometry?.dispose());
  parent.clear();
}

function makeView(host, cabinet) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  host.append(renderer.domElement);
  const scene = new THREE.Scene();
  const camera = new THREE.OrthographicCamera(-20, 20, 14, -14, 0.1, 220);
  camera.up.set(0, 0, 1);
  camera.position.set(40, -60, 50);
  const orbit = new OrbitControls(camera, renderer.domElement);
  orbit.minZoom = 0.45;
  orbit.maxZoom = 12;
  const sun = new THREE.DirectionalLight(0xfff7e8, 1.9);
  sun.position.set(-20, -42, 65);
  const fill = new THREE.DirectionalLight(0xfffef9, 0.85);
  fill.position.set(50, 10, 20);
  scene.add(sun, fill, new THREE.HemisphereLight(0xffffff, 0xe1d5c3, 1.65));

  const fronts = group(scene);
  const sink = group(scene);
  const top = group(scene);
  const boards = group(scene);
  const supports = group(boards);
  const conflicts = group(boards);
  const joints = group(scene);
  const sidePanels = new Map();
  const frontNames = new Set(['tank_access_door', 'sink_service_front', 'toe_kick']);
  const { plywood, parts } = cabinet;

  for (const part of parts.values()) {
    if (['divider', 'left_side', 'right_side'].includes(part.name)) {
      const panel = group(scene);
      const full = cadMesh(part, wood);
      const trimmed = cadMesh(part, wood, plywood);
      panel.add(full, trimmed);
      sidePanels.set(part.name, { panel, full, trimmed });
    } else if (part.kind === 'sink') {
      sink.add(cadMesh(part, envelope));
    } else if (part.kind === 'top') {
      continue;
    } else if (part.name.endsWith('_front') || frontNames.has(part.name)) {
      fronts.add(cadMesh(part, wood));
    } else {
      const material = part.kind === 'wood' ? wood : part.kind === 'hardware' ? hardware : envelope;
      scene.add(cadMesh(part, material));
    }
  }

  function update(design) {
    clearGeometry(joints);
    clearGeometry(top);
    clearGeometry(conflicts);
    clearGeometry(supports);

    const seated = design.seats.length > 0;
    for (const [name, { full, trimmed }] of sidePanels) {
      full.visible = !seated;
      trimmed.visible = seated;
      if (seated) {
        const band = group(joints);
        band.name = name;
        addSeats(band, cabinet, design, name);
      }
    }

    const { bottom, thickness } = design;
    for (const board of design.boards) {
      supports.add(profile(board.outline, bottom, thickness, support, board.holes));
    }
    for (const outline of design.conflicts) {
      conflicts.add(profile(outline, bottom - 0.01, thickness + 0.02, overlap));
    }

    sink.position.y = design.sink.y0 - cabinet.sink.y0;
    top.add(countertop(cabinet, design));
    renderer.domElement.setAttribute('aria-label', host.getAttribute('aria-label'));
  }

  function display({ showFronts, showSink, showTop, separation }, kind) {
    fronts.visible = showFronts;
    sink.visible = showSink;
    top.visible = showTop || kind === 'structural';
    conflicts.visible = showSink;
    top.position.z = separation * 2;
    boards.position.z = separation;
    for (const [name, { panel }] of sidePanels) {
      panel.position.x = name === 'divider' ? 0 : (name === 'left_side' ? -1 : 1) * separation / 2;
    }
    for (const band of joints.children) {
      band.position.x = sidePanels.get(band.name).panel.position.x;
    }
  }

  function resize({ span, rise, crop }) {
    const { clientWidth: width, clientHeight: height } = host;
    const aspect = width / height;
    camera.top = Math.max(rise, span / aspect) / 2;
    camera.bottom = -camera.top;
    camera.right = camera.top * aspect;
    camera.left = -camera.right;
    camera.updateProjectionMatrix();
    renderer.clippingPlanes = crop ? [new THREE.Plane(new THREE.Vector3(0, 0, 1), -crop)] : [];
    renderer.setSize(width, height, false);
  }

  return { host, camera, orbit, update, display, resize, draw: () => renderer.render(scene, camera) };
}

export function comparisonViews(hosts, cabinet) {
  const views = hosts.map(host => makeView(host, cabinet));
  const { top, divider, front, width } = cabinet;
  const middle = width / 2;
  const y = (top.y0 + top.y1) / 2;
  const z = top.z0;
  const presets = {
    upper: { focus: [middle, y, z - 4.6], from: [0.43, -1, 1.1], span: 38, rise: 29.5, crop: z - 10 },
    top: { focus: [middle, y, z], from: [0, -0.0001, 1], span: 35, rise: 21, crop: z - 10 },
    divider: { focus: [divider.x0, front + 1.25, z + 0.4], from: [0.65, -1, 0.85], span: 11, rise: 7, crop: z - 4 },
    seat: { focus: [0, front + 1.25, z + 0.4], from: [0.85, -1, 0.85], span: 11, rise: 7, crop: z - 4 },
    whole: { focus: [middle, y, z / 2], from: [0.6, -1, 0.55], span: 42, rise: 50, crop: 0 },
  };
  let preset = presets.upper;
  let lift = 0;
  let frame;

  function draw() {
    if (frame) return;
    frame = requestAnimationFrame(() => {
      frame = null;
      for (const view of views) view.draw();
    });
  }

  function resize() {
    const { crop, rise, span } = preset;
    const fit = {
      crop,
      rise: preset === presets.top ? rise : rise + lift,
      span: span + lift,
    };
    for (const view of views) view.resize(fit);
    draw();
  }

  function display(settings, kinds) {
    const { separation, showTop } = settings;
    const visibleTop = showTop || kinds.includes('structural');
    const nextLift = separation * (visibleTop ? 2 : 1);

    for (const [index, view] of views.entries()) {
      view.display(settings, kinds[index]);
      view.camera.position.z += (nextLift - lift) / 2;
      view.orbit.target.z += (nextLift - lift) / 2;
    }

    if (nextLift !== lift) {
      lift = nextLift;
      resize();
    } else {
      draw();
    }
  }

  function setView(key) {
    preset = presets[key];
    const { camera, orbit } = views[0];
    orbit.target.set(...preset.focus);
    orbit.target.z += lift / 2;
    camera.position.set(...preset.from).setLength(85).add(orbit.target);
    camera.zoom = 1;
    orbit.update();
    sync(views[0], views[1]);
    resize();
  }

  function sync(source, peer) {
    peer.orbit.target.copy(source.orbit.target);
    peer.camera.position.copy(source.camera.position);
    peer.camera.quaternion.copy(source.camera.quaternion);
    peer.camera.zoom = source.camera.zoom;
    peer.camera.updateProjectionMatrix();
    draw();
  }

  const observer = new ResizeObserver(resize);
  for (const [index, view] of views.entries()) {
    view.orbit.addEventListener('change', () => sync(view, views[1 - index]));
    observer.observe(view.host);
  }
  setView('upper');

  return { views, setView, display };
}
