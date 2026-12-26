// Keep the drawing coordinate beneath the gesture fixed as its scale changes.
export function zoomAt(view, nextZoom, origin) {
  const zoom = Math.max(1, Math.min(8, nextZoom));
  const ratio = zoom / view.zoom;
  return {zoom, x: origin.x - (origin.x - view.x) * ratio, y: origin.y - (origin.y - view.y) * ratio};
}

export function pinchAt(view, start, current) {
  const midpoint = pair => ({x: (pair[0].x + pair[1].x) / 2, y: (pair[0].y + pair[1].y) / 2});
  const distance = pair => Math.hypot(pair[1].x - pair[0].x, pair[1].y - pair[0].y);
  const origin = midpoint(start), target = midpoint(current);
  const result = zoomAt(view, view.zoom * distance(current) / Math.max(1, distance(start)), origin);
  return {...result, x: result.x + target.x - origin.x, y: result.y + target.y - origin.y};
}

// Coordinates are normalized to the entire sheet. Prefer an object over the
// larger room containing it, independently of the order in the source file.
export function regionFor(detail, index) {
  const {x, y, w, h} = detail;
  const points = detail.polygon ?? [[x, y], [x + w, y], [x + w, y + h], [x, y + h]];
  const xs = points.map(point => point[0]), ys = points.map(point => point[1]);
  const left = Math.min(...xs), top = Math.min(...ys);
  const right = Math.max(...xs), bottom = Math.max(...ys);
  let area = 0;
  for (let i = 0, j = points.length - 1; i < points.length; j = i++) {
    area += xs[j] * ys[i] - xs[i] * ys[j];
  }
  return {index, points, left, top, right, bottom, area: Math.abs(area) / 2};
}

export function hitTest(regions, x, y) {
  for (const region of regions) {
    const {left, top, right, bottom, points} = region;
    if (x < left || x > right || y < top || y > bottom) continue;
    let inside = false;
    for (let i = 0, j = points.length - 1; i < points.length; j = i++) {
      const [ax, ay] = points[i], [bx, by] = points[j];
      if ((ay > y) !== (by > y) && x < ax + (y - ay) * (bx - ax) / (by - ay)) inside = !inside;
    }
    if (inside) return region.index;
  }
  return -1;
}
