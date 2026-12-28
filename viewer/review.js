const byId = id => document.getElementById(id);
const margin = 0.25;
const sheetWidth = 48;

function element(tag, text) {
  const node = document.createElement(tag);
  if (text !== undefined) {
    node.textContent = text;
  }
  return node;
}

function draw(parent, tag, attributes) {
  const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [name, value] of Object.entries(attributes)) {
    node.setAttribute(name, value);
  }
  parent.append(node);
  return node;
}

function groupPanels(panels) {
  const groups = new Map();
  for (const panel of panels) {
    const [length, width, thickness] = [...panel.size].sort((a, b) => b - a);
    const stock = panel.kind === 'top' ? 'Countertop' : 'Plywood';
    const key = `${stock} · ${thickness}″`;
    if (!groups.has(key)) {
      groups.set(key, []);
    }
    groups.get(key).push({ name: panel.name.replaceAll('_', ' '), length, width });
  }
  return groups;
}

// First-fit rows, widest blanks first. Keep each blank's long axis along the sheet.
function layout(blanks, length) {
  const sheets = [];
  for (const blank of blanks.toSorted((a, b) => b.width - a.width || b.length - a.length)) {
    if (blank.length + 2 * margin > length || blank.width + 2 * margin > sheetWidth) {
      throw new Error(`${blank.name} cannot fit on this sheet with the specified margin.`);
    }

    let sheet = sheets.find(candidate => candidate.rows.some(row => row.x + blank.length <= length - margin));
    if (!sheet) {
      sheet = sheets.find(candidate => candidate.y + blank.width <= sheetWidth - margin);
    }
    if (!sheet) {
      sheet = { rows: [], y: margin, pieces: [] };
      sheets.push(sheet);
    }

    let row = sheet.rows.find(candidate => candidate.x + blank.length <= length - margin);
    if (!row) {
      row = { x: margin, y: sheet.y };
      sheet.rows.push(row);
      sheet.y += blank.width + margin;
    }
    sheet.pieces.push({ ...blank, x: row.x, y: row.y });
    row.x += blank.length + margin;
  }
  return sheets;
}

function sheetView(stock, length, pieces, number) {
  const article = element('article');
  const title = `Sheet ${number} · ${stock}`;
  article.append(element('h3', title));
  const diagram = draw(article, 'svg', {
    viewBox: `0 0 ${length} ${sheetWidth}`,
    role: 'img',
    'aria-label': `${title}. Numbered blanks correspond to the list below.`,
  });
  const list = element('ol');
  for (const [index, piece] of pieces.entries()) {
    const { x, y, width, length, name } = piece;
    const size = `${length} × ${width}″`;
    const rect = draw(diagram, 'rect', {
      x, y, width: length, height: width, stroke: '#53654f', 'stroke-width': 0.16,
      fill: index % 2 ? '#cedbcc' : '#e5cca8',
    });
    draw(rect, 'title', {}).textContent = `${name}: ${size}`;
    draw(diagram, 'text', {
      x: x + length / 2, y: y + width / 2, 'dominant-baseline': 'central',
      'text-anchor': 'middle', 'font-size': Math.min(2.8, width * 0.86), fill: '#20372d',
    }).textContent = index + 1;
    const row = element('li');
    row.append(element('span', size), name);
    list.append(row);
  }
  article.append(list);
  return article;
}

function showStock(groups) {
  const length = Number(byId('stock').value);
  const cards = [];
  try {
    for (const [stock, blanks] of groups) {
      for (const sheet of layout(blanks, length)) {
        cards.push(sheetView(stock, length, sheet.pieces, cards.length + 1));
      }
    }
  } catch (error) {
    byId('sheets').textContent = 'No fit';
    byId('layouts').textContent = error.message;
    return;
  }
  byId('sheets').textContent = cards.length;
  byId('layouts').replaceChildren(...cards);
}

async function readJSON(path) {
  const response = await fetch(path);
  if (!response.ok) {
    throw new Error(`Cannot load ${path}. Rebuild the viewer.`);
  }
  return response.json();
}

async function init() {
  const [model, decisions] = await Promise.all([readJSON('./model.json'), readJSON('./files/decisions.json')]);
  const panels = model.parts.filter(part => part.panel);
  const groups = groupPanels(panels);
  const cubicFeet = panels.reduce((total, panel) => total + panel.volumeIn3, 0) / 1728;
  const density = byId('density');

  function showWeight() {
    byId('weight').textContent = density.validity.valid
      ? `${(cubicFeet * density.valueAsNumber).toFixed(1)} lb`
      : 'Enter density';
  }

  byId('revision').textContent = model.modelRevision;
  byId('count').textContent = panels.length;
  density.addEventListener('input', showWeight);
  byId('stock').addEventListener('change', () => showStock(groups));
  showWeight();
  showStock(groups);

  const record = document.querySelector('#decisions dl');
  for (const { status, title, detail } of decisions) {
    const entry = element('div');
    const heading = element('dt');
    heading.append(element('span', status), title);
    entry.append(heading, element('dd', detail));
    record.append(entry);
  }
  byId('loading-review').hidden = true;
  byId('content').hidden = false;
}

init().catch(error => {
  byId('loading-review').textContent = error.message;
});
