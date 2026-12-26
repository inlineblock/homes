import {regionFor} from './plan-gestures.mjs';

function requiredText(value, field) {
  if (typeof value !== 'string' || !value.trim()) throw new TypeError(`Missing ${field}`);
  return value;
}

function link(value, base, field) {
  const href = requiredText(value, field).trim();
  const url = new URL(href, base);
  if (!['https:', 'http:'].includes(url.protocol)) throw new TypeError(`Invalid ${field} URL`);
  // Fragment links always refer to the embedding page, even with external JSON.
  return href.startsWith('#') ? href : url.href;
}

function prepareHotspot(detail, index, base) {
  const field = `hotspot ${index + 1}`;
  requiredText(detail.title, field + ' title');
  for (const key of ['dimensions', 'description', 'linkLabel', 'walkLabel']) {
    if (detail[key] !== undefined && typeof detail[key] !== 'string') {
      throw new TypeError(`Expected text for ${field} ${key}`);
    }
  }
  if (detail.polygon !== undefined) {
    if (!Array.isArray(detail.polygon) || detail.polygon.length < 3 ||
        detail.polygon.some(point => !Array.isArray(point) || point.length !== 2 || !point.every(Number.isFinite))) {
      throw new TypeError(`Invalid ${field} polygon`);
    }
  } else if (![detail.x, detail.y, detail.w, detail.h].every(Number.isFinite) || detail.w <= 0 || detail.h <= 0) {
    throw new TypeError(`Invalid ${field} rectangle`);
  }
  const {left, right, top, bottom, area} = regionFor(detail, index);
  if (left < 0 || right > 1 + 1e-8 || top < 0 || bottom > 1 + 1e-8 || !area) {
    throw new RangeError(`The coordinates for ${detail.title} must cover an area inside the sheet`);
  }
  const normalized = {...detail, x: left, y: top, w: right - left, h: bottom - top};
  for (const key of ['href', 'walk']) {
    if (detail[key]) normalized[key] = link(detail[key], base, key);
  }
  return normalized;
}

/** Validate the public JSON format without mutating a caller's drawings. */
export function prepareSheets(sheets, base) {
  if (!Array.isArray(sheets) || !sheets.length) throw new TypeError('Provide at least one drawing');
  const ids = new Set();
  return sheets.map(sheet => {
    requiredText(sheet.id, 'drawing ID');
    requiredText(sheet.title, 'drawing title');
    if (ids.has(sheet.id)) throw new TypeError(`Duplicate drawing ID: ${sheet.id}`);
    ids.add(sheet.id);
    if (![sheet.width, sheet.height].every(n => Number.isFinite(n) && n > 0)) {
      throw new RangeError(`Missing size for ${sheet.title}`);
    }
    for (const {targetIndex} of sheet.hotspots ?? []) {
      if (targetIndex !== undefined && !(Number.isInteger(targetIndex) && sheet.hotspots[targetIndex])) {
        throw new RangeError(`Unknown hotspot target in ${sheet.title}`);
      }
    }
    return {
      ...sheet, caption: sheet.caption || sheet.title, src: link(sheet.src, base, 'drawing'),
      downloads: (sheet.downloads ?? []).map(item => ({
        label: requiredText(item.label, 'download label'),
        href: link(item.href, base, 'download')
      })),
      hotspots: (sheet.hotspots ?? []).map((detail, i) => prepareHotspot(detail, i, base))
    };
  });
}
