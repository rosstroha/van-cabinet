// Coordinates match the STEP export: inches, front at y = 0, up along z.
function bounds(part) {
  const min = [Infinity, Infinity, Infinity];
  const max = [-Infinity, -Infinity, -Infinity];

  for (let i = 0; i < part.positions.length; i++) {
    const axis = i % 3;
    min[axis] = Math.min(min[axis], part.positions[i]);
    max[axis] = Math.max(max[axis], part.positions[i]);
  }

  return { x0: min[0], x1: max[0], y0: min[1], y1: max[1], z0: min[2], z1: max[2] };
}

export function measureCabinet(model) {
  const parts = new Map(model.parts.map(part => [part.name, part]));
  const top = bounds(parts.get('countertop'));
  const sink = bounds(model.parts.find(part => part.kind === 'sink'));
  const leftSide = bounds(parts.get('left_side'));
  const rightSide = bounds(parts.get('right_side'));
  const divider = bounds(parts.get('divider'));
  const door = bounds(parts.get('tank_access_door'));
  const rail = bounds(parts.get('mount_rail_left_high'));
  const fixedFront = bounds(parts.get('upper_fixed_front'));
  const drawer = bounds(parts.get('drawer_2_left'));
  const { plywood, width } = model.parameters;
  const cutout = {
    width: model.parameters.sink_cutout_width_mm,
    depth: model.parameters.sink_cutout_depth_mm,
  };
  const panelVolume = model.parts.reduce((sum, part) => sum + (part.panel ? part.volumeIn3 : 0), 0);
  const centerOffset = Math.max(0, Number((((divider.y0 + divider.y1) / 2) - ((sink.y0 + sink.y1) / 2)).toFixed(4)));

  return {
    parts, top, sink, cutout, leftSide, rightSide, divider, door, rail, fixedFront, drawer, plywood, width, panelVolume,
    front: divider.y0,
    back: divider.y1,
    doorBack: door.y1,
    centerOffset,
    seat: plywood / 2,
    bearing: top.z0 - plywood,
  };
}

export const proposals = {
  flat: {
    name: 'Flat stretchers',
    controls: [
      { key: 'web', label: 'Width across sink', min: 0.25, max: 1.5, step: 0.0625, value: 0.75 },
      { key: 'depth', label: 'Full board depth', min: 2, max: 4, step: 0.125, value: 2.5 },
    ],
    rigidity: 'The pair ties the sides to the divider. Narrowing the boards leaves less material to resist twisting near the sink.',
    machining: 'Cut four side seats and two through mortises. The orange tabs are part of the plywood divider. Allow for tool radius, stock thickness and assembly clearance.',
    mounting: 'Fasten the top through the wide ends. Check screw length and access above the rear mounting rails.',
    access: 'The open middle leaves room for plumbing. Checks use the outer 280 × 380 mm rim envelope, not the recessed bowl, sink clips or faucet shank.',
  },
  subtop: {
    name: 'Plywood subtop',
    controls: [
      { key: 'margin', label: 'Opening gap per side', min: 0.0625, max: 0.375, step: 0.0625, value: 0.125 },
    ],
    rigidity: 'A continuous sheet can brace the case against racking. The large opening leaves an open front notch or thin front edge and narrow side strips.',
    machining: 'Seat the sheet in two full-depth side rabbets and lower the divider to its underside. Cut the opening around the reserved sink box, separate from the countertop cutout.',
    mounting: 'The sheet gives a broad fastening surface. Check fastener reach through both layers and access to the rear anchors.',
    access: 'The opening tracks the outer 280 × 380 mm rim envelope, not the recessed bowl or clips. A drop-in sink lifts up through the countertop; check 1.25″ stacked thickness against clip travel and underside clamp or faucet-nut access.',
  },
  vertical: {
    name: 'Vertical stretchers',
    controls: [
      { key: 'height', label: 'Board height', min: 1.5, max: 4, step: 0.125, value: 2.5 },
    ],
    rigidity: 'Edgewise boards resist vertical bending. Four separate spans depend on the end joints for resistance to racking.',
    machining: 'Cut two boards per bay. Ends butt against full-height sides and divider. Confirm dowel or screw placement in the thin edges.',
    mounting: 'The rear pair sits directly ahead of the upper mounting rails and masks straight-on fastener access. Plan tool access before fitting the top and verify bolt and washer clearance.',
    access: 'The front boards reduce the service opening. Checks use the outer 280 × 380 mm rim envelope, not the recessed bowl, front clips or faucet plumbing behind the drawers.',
  },
  structural: {
    name: 'Structural countertop',
    controls: [],
    rigidity: 'The top alone ties the full-height panels together. Rigidity depends on the top material, the sink cutout and the joint design.',
    machining: 'The opening runs through the full top thickness. Confirm corner radii with the sink template before machining.',
    mounting: 'Attach the top directly to both sides, the back and the divider. Verify edge fastening, adhesive compatibility and the load path to van anchors.',
    access: 'Check the bowl, clips and faucet against the opening. Removing the countertop also removes the upper brace.',
  },
};

export function cutoutMargins(sink, cabinet) {
  const { top, cutout } = cabinet;
  const halfDepth = cutout.depth / 2 / 25.4;
  const centerY = (sink.y0 + sink.y1) / 2;
  return {
    front: centerY - halfDepth - top.y0,
    rear: top.y1 - (centerY + halfDepth),
  };
}

export function rectangle(x0, x1, y0, y1) {
  return [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
}

function area(points) {
  let twiceArea = 0;
  for (let i = 0; i < points.length; i++) {
    const [x, y] = points[i];
    const [nextX, nextY] = points[(i + 1) % points.length];
    twiceArea += x * nextY - nextX * y;
  }

  return Math.abs(twiceArea) / 2;
}

function checkSpan(span, sink) {
  if (!span) return { gap: null, conflict: null };
  const [y0, y1] = span;
  const overlapStart = Math.max(sink.y0, y0);
  const overlapEnd = Math.min(sink.y1, y1);
  if (overlapEnd > overlapStart + 1e-9) {
    return {
      gap: -(overlapEnd - overlapStart),
      conflict: rectangle(sink.x0, sink.x1, overlapStart, overlapEnd),
    };
  }

  return { gap: Math.max(sink.y0 - y1, y0 - sink.y1), conflict: null };
}

// Each profile drives both the rendered solid and its finished material volume.
export function design(cabinet, kind, dimensions, offset) {
  const { width, plywood, front, back, seat, leftSide, rightSide, divider, rail, fixedFront, top, bearing, drawer } = cabinet;
  const sink = { ...cabinet.sink, y0: cabinet.sink.y0 + offset, y1: cabinet.sink.y1 + offset };
  const boards = [];
  const seats = [];
  const tabs = [];
  const cuts = [];
  const left = leftSide.x0 + seat;
  const right = rightSide.x1 - seat;
  let frontEdge;
  let rearEdge;
  let sideGap;
  let openFront = false;
  let openRear = false;
  let frontSpan = null;
  let rearSpan = null;
  let bottom = top.z0;
  let railGap;
  let removed = 0;

  if (kind === 'flat' || kind === 'subtop') {
    bottom = bearing;
    railGap = bottom - rail.z1;
  }

  if (kind === 'flat') {
    const { depth, web } = dimensions;
    const relief = 0.125;
    const x0 = sink.x0 - relief;
    const x1 = sink.x1 + relief;
    const tabLength = 1.5;
    frontEdge = front + web;
    rearEdge = back - web;
    frontSpan = [front, frontEdge];
    rearSpan = [rearEdge, back];
    sideGap = relief;

    for (const [edge, direction] of [[front, 1], [back, -1]]) {
      const inside = edge + direction * depth;
      const narrow = edge + direction * web;
      const center = (edge + inside) / 2;
      const mortise = rectangle(divider.x0, divider.x1, center - tabLength / 2, center + tabLength / 2);
      const outline = [
        [left, edge], [right, edge], [right, inside], [x1, inside],
        [x1, narrow], [x0, narrow], [x0, inside], [left, inside],
      ];

      boards.push({ outline, holes: [mortise] });
      seats.push([Math.min(edge, inside), Math.max(edge, inside)]);
      tabs.push(mortise);
    }

    cuts.push({ count: 2, size: [right - left, depth, plywood], label: 'before relief' });
  }

  if (kind === 'subtop') {
    const { margin } = dimensions;
    frontEdge = sink.y0 - margin;
    rearEdge = sink.y1 + margin;
    sideGap = margin;
    const x0 = sink.x0 - margin;
    const x1 = sink.x1 + margin;
    openFront = frontEdge <= front + 1e-6;
    openRear = rearEdge >= back - 1e-6;
    const cutY0 = openFront ? front : frontEdge;
    const cutY1 = openRear ? back : rearEdge;
    frontSpan = openFront ? null : [front, frontEdge];
    rearSpan = openRear ? null : [rearEdge, back];

    if (openFront && openRear) {
      boards.push({ outline: rectangle(left, x0, front, back), holes: [] });
      boards.push({ outline: rectangle(x1, right, front, back), holes: [] });
    } else if (openFront) {
      boards.push({
        outline: [
          [left, front], [x0, front], [x0, cutY1], [x1, cutY1],
          [x1, front], [right, front], [right, back], [left, back],
        ],
        holes: [],
      });
    } else if (openRear) {
      boards.push({
        outline: [
          [left, front], [right, front], [right, back], [x1, back],
          [x1, cutY0], [x0, cutY0], [x0, back], [left, back],
        ],
        holes: [],
      });
    } else {
      boards.push({
        outline: rectangle(left, right, front, back),
        holes: [rectangle(x0, x1, cutY0, cutY1)],
      });
    }

    seats.push([front, back]);
    cuts.push({ count: 1, size: [right - left, back - front, plywood], label: 'before opening' });
    const cutLabel = openFront && openRear
      ? 'through slot'
      : openFront
        ? 'front notch'
        : openRear
          ? 'rear notch'
          : 'opening';
    cuts.push({ size: [x1 - x0, cutY1 - cutY0], label: cutLabel });
  }

  if (kind === 'vertical') {
    const { height } = dimensions;
    bottom = top.z0 - height;
    frontEdge = front + plywood;
    rearEdge = rail.y0 - plywood;
    frontSpan = [front, frontEdge];
    rearSpan = [rearEdge, rail.y0];
    railGap = rail.y0 - (rearEdge + plywood);

    for (const [x0, x1] of [[leftSide.x1, divider.x0], [divider.x1, rightSide.x0]]) {
      boards.push({ outline: rectangle(x0, x1, front, frontEdge), holes: [] });
      boards.push({ outline: rectangle(x0, x1, rearEdge, rail.y0), holes: [] });
      cuts.push({ count: 2, size: [x1 - x0, plywood, height], label: x0 === leftSide.x1 ? 'sink bay' : 'drawer bay' });
    }
  }

  if (kind === 'structural') {
    cuts.push({ size: [width, top.y1 - top.y0, top.z1 - top.z0], label: 'countertop blank' });
  }

  const thickness = top.z0 - bottom;
  const stock = boards.reduce((total, board) => {
    const openings = board.holes.reduce((sum, hole) => sum + area(hole), 0);
    return total + (area(board.outline) - openings) * thickness;
  }, 0);

  for (const [start, end] of seats) {
    removed += (end - start) * (2 * seat + plywood) * plywood;
  }
  for (const tab of tabs) {
    removed -= area(tab) * plywood;
  }

  const frontCheck = checkSpan(frontSpan, sink);
  const rearCheck = checkSpan(rearSpan, sink);
  const frontGap = frontCheck.gap;
  const rearGap = rearCheck.gap;
  const conflicts = [frontCheck.conflict, rearCheck.conflict].filter(Boolean);

  const railHeight = rail.z1 - rail.z0;
  const railMasked = kind === 'vertical'
    ? Math.max(0, Math.min(top.z0, rail.z1) - Math.max(bottom, rail.z0))
    : 0;
  const railMaskedShare = railHeight > 0 ? railMasked / railHeight : 0;
  const fixedFaceGap = kind === 'vertical' ? bottom - fixedFront.z0 : null;
  const overlapsY = (y0, y1) => y1 > drawer.y0 && y0 < drawer.y1;
  const rightBayBoards = boards.filter(board => {
    const xs = board.outline.map(([x]) => x);
    return Math.max(...xs) > divider.x1 && Math.min(...xs) < rightSide.x0;
  });
  const drawerOverlapsPlan = kind === 'structural'
    ? overlapsY(top.y0, top.y1)
    : rightBayBoards.some(board => {
        const ys = board.outline.map(([, y]) => y);
        return overlapsY(Math.min(...ys), Math.max(...ys));
      });
  const drawerHorizontalGap = drawerOverlapsPlan
    ? 0
    : rightBayBoards.reduce((closest, board) => {
        const ys = board.outline.map(([, y]) => y);
        const gap = Math.max(drawer.y0 - Math.max(...ys), Math.min(...ys) - drawer.y1, 0);
        return Math.min(closest, gap);
      }, Infinity);

  return {
    kind, sink, boards, seats, tabs, cuts, bottom, thickness, stock, removed, conflicts,
    frontGap, rearGap, sideGap, openFront, openRear, railGap, railHeight, railMasked, railMaskedShare,
    fixedFaceGap, drawerGap: bottom - drawer.z1, drawerOverlapsPlan, drawerHorizontalGap,
    cutoutMargins: cutoutMargins(sink, cabinet),
    frontRim: boards.length ? (openFront ? 0 : frontEdge - front) : null,
    rearRim: boards.length ? (openRear ? 0 : back - rearEdge) : null,
  };
}
