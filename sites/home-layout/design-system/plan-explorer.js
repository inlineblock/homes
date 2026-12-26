import {zoomAt, pinchAt, hitTest, regionFor} from './plan-gestures.mjs';

const drawings = new WeakMap();
const clamp = (value, min, max) => Math.max(min, Math.min(max, value));
const icon = path => `<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor"
  stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"><path d="${path}"/></svg>`;
const enlarge = icon('M4 10V4h6m4 0h6v6m0 4v6h-6m-4 0H4v-6');
const cross = icon('M5 5l14 14M5 19L19 5');
const markup = `
  <div class="plan-explorer">
    <div class="plan-bar">
      <label class="plan-picker">
        <select aria-label="Select drawing"></select>
        ${icon('M6 9l6 6 6-6')}
      </label>
      <label class="plan-feature">
        ${icon('M12 2v4m0 12v4M2 12h4m12 0h4M4 12a8 8 0 1 0 16 0 8 8 0 1 0-16 0M12 12h.01')}
        <select aria-label="Explore drawing details"></select>
        ${icon('M6 9l6 6 6-6')}
      </label>
      <div class="plan-zoom" role="group" aria-label="Plan controls">
        <button type="button" data-zoom-out aria-label="Zoom out" title="Zoom out">${icon('M5 12h14')}</button>
        <button type="button" data-zoom-in aria-label="Zoom in" title="Zoom in">${icon('M5 12h14M12 5v14')}</button>
        <button class="plan-fit" type="button" data-fit aria-label="Fit drawing" title="Fit drawing">
          <output aria-label="Zoom level">100%</output>
        </button>
        <details class="plan-downloads">
          <summary aria-label="Download drawing" title="Download drawing">${icon('M12 3v12M7 10l5 5 5-5M4 15v5h16v-5')}</summary>
          <div data-plan-downloads></div>
        </details>
        <button type="button" class="plan-expand" aria-label="Expand floor plan" title="Expand">${enlarge}</button>
      </div>
    </div>
    <div class="plan-canvas" tabindex="0" role="region">
      <div class="plan-art">
        <svg class="plan-overlay" preserveAspectRatio="none" viewBox="0 0 1 1" aria-hidden="true">
          <polygon vector-effect="non-scaling-stroke"/>
        </svg>
      </div>
      <span class="plan-error" role="alert" hidden>Drawing unavailable. Open a copy from Downloads.</span>
      <aside class="plan-info" hidden>
        <button type="button" class="plan-clear" aria-label="Clear selection">${cross}</button>
        <div class="plan-reading">
          <h3></h3><strong></strong><p></p>
        </div>
        <div class="plan-actions">
          <button type="button" class="plan-locate">${icon('M3 10a7 7 0 1 0 14 0 7 7 0 1 0-14 0M15 15l6 6M7 10h6M10 7v6')}Focus</button>
          <a data-room-link hidden></a>
          <a data-walk-link hidden></a>
        </div>
      </aside>
    </div>
    <div class="plan-guidance">
      <span class="plan-mouse">Hover for details · Click to pin</span>
      <span class="plan-touch">Tap a detail to explore</span>
      <span class="plan-key">Use arrows to explore · Enter to pin · Esc to clear</span>
      <span class="plan-mouse">Double-click to zoom · Drag to pan</span>
      <span class="plan-touch">Pinch to zoom</span>
    </div>
  </div>
  <dialog class="plan-dialog" aria-label="Floor plan explorer"></dialog>`;

function safeLink(url) {
  if (!url) return null;
  try {
    const target = new URL(url, document.baseURI);
    if (['http:', 'https:', 'file:'].includes(target.protocol)) return target.href;
  } catch {
    return null;
  }
  return null;
}

/** Mount a set of sheets. Detail rectangles and polygon points are fractions
 * of the source sheet, measured from the upper left. All indices start at 0.
 */
export function createPlanExplorer(mount, sheets) {
  if (!Array.isArray(sheets) || !sheets.length) throw new Error('At least one drawing is required.');
  drawings.get(mount)?.destroy();
  const events = new AbortController();
  const listen = (node, name, callback, settings) =>
    node.addEventListener(name, callback, {...settings, signal: events.signal});
  const fragment = document.createElement('template');
  fragment.innerHTML = markup;
  const explorer = fragment.content.querySelector('.plan-explorer');
  const dialog = fragment.content.querySelector('dialog');
  mount.append(fragment.content);
  const find = selector => explorer.querySelector(selector);
  const canvas = find('.plan-canvas');
  const art = find('.plan-art');
  const shape = find('.plan-overlay polygon');
  const picker = find('.plan-picker select');
  const details = find('.plan-feature select');
  const expand = find('.plan-expand');
  const info = find('.plan-info');
  const downloads = find('.plan-downloads');
  const out = find('[data-zoom-out]');
  const into = find('[data-zoom-in]');
  const output = find('output');
  const error = find('.plan-error');
  const pointers = new Map();
  let press = null, pinch = null, lastTap = null, safariGesture = null;
  let sheetIndex, image, regions = [], hitOrder = [];
  let optionIndex = [];
  let active = -1, selected = -1;
  let view = {zoom: 1, x: 0, y: 0};
  let width, height, sheetWidth, sheetHeight;
  const sheet = () => sheets[sheetIndex];

  function point(event) {
    const rect = canvas.getBoundingClientRect();
    return {x: event.clientX - rect.left - width / 2, y: event.clientY - rect.top - height / 2};
  }

  function at(position) {
    if (!error.hidden) return -1;
    const index = hitTest(hitOrder, .5 + (position.x - view.x) / sheetWidth, .5 + (position.y - view.y) / sheetHeight);
    return sheet().hotspots?.[index]?.targetIndex ?? index;
  }

  function bounds(index) {
    const region = regions[index];
    const left = width / 2 + view.x - sheetWidth / 2, top = height / 2 + view.y - sheetHeight / 2;
    return {left: left + sheetWidth * region.left, right: left + sheetWidth * region.right,
      top: top + sheetHeight * region.top, bottom: top + sheetHeight * region.bottom};
  }

  // The information card lives in viewport pixels, independent of the sheet's scale.
  function positionInfo() {
    if (active < 0 || info.hidden) return;
    const box = bounds(active);
    const w = info.offsetWidth, h = info.offsetHeight;
    const middleX = (box.left + box.right) / 2, middleY = (box.top + box.bottom) / 2;
    let top = middleY - h / 2, left = box.right + 14;
    if (left + w + 10 > width) {
      if (box.left > w + 24) left = box.left - 14 - w;
      else {
        left = middleX - w / 2;
        top = middleY > height / 2 ? box.top - 14 - h : box.bottom + 14;
      }
    }
    info.style.left = clamp(left, 10, width - w - 10) + 'px';
    info.style.top = clamp(top, 10, height - h - 10) + 'px';
  }

  function show(index) {
    if (active === index && info.classList.contains('is-pinned') === (selected >= 0)) return;
    active = index;
    info.hidden = index < 0;
    info.classList.toggle('is-pinned', selected >= 0);
    canvas.classList.toggle('is-inspecting', index >= 0);
    if (index < 0) {
      shape.removeAttribute('points');
      return;
    }
    const detail = sheet().hotspots[index];
    shape.setAttribute('points', regions[index].points.map(pair => pair.join(',')).join(' '));
    const reading = find('.plan-reading');
    reading.setAttribute('aria-live', selected >= 0 || canvas.matches(':focus-visible') ? 'polite' : 'off');
    find('.plan-reading h3').textContent = detail.title;
    find('.plan-reading strong').textContent = detail.dimensions || '';
    find('.plan-reading p').textContent = detail.description || '';
    for (const [selector, url, label] of [
      ['[data-room-link]', detail.href, detail.linkLabel || 'View details ↗'],
      ['[data-walk-link]', detail.walk, detail.walkLabel || 'Walk through ↗']
    ]) {
      const link = find(selector);
      const href = safeLink(url);
      link.hidden = !href;
      if (href) {
        link.href = href;
        link.textContent = label;
      } else {
        link.removeAttribute('href');
      }
    }
    info.scrollTop = 0;
    positionInfo();
  }


  function draw() {
    const oldWidth = sheetWidth;
    const resized = canvas.clientWidth !== width || canvas.clientHeight !== height;
    width = canvas.clientWidth;
    height = canvas.clientHeight;
    if (!width || !height) return;
    const scale = Math.min((width - 24) / sheet().width, (height - 24) / sheet().height);
    sheetWidth = sheet().width * scale * view.zoom;
    sheetHeight = sheet().height * scale * view.zoom;
    // Keep the same part of the sheet centered through rotations and full screen.
    if (resized && oldWidth) {
      view.x *= sheetWidth / oldWidth;
      view.y *= sheetWidth / oldWidth;
    }
    const limit = size => view.zoom > 1 ? Math.max(0, size / 2 - 16) : 0;
    view.x = clamp(view.x, -limit(sheetWidth), limit(sheetWidth));
    view.y = clamp(view.y, -limit(sheetHeight), limit(sheetHeight));
    art.style.width = sheetWidth + 'px';
    art.style.height = sheetHeight + 'px';
    const left = view.x + (width - sheetWidth) / 2;
    const top = view.y + (height - sheetHeight) / 2;
    art.style.transform = `translate(${left}px, ${top}px)`;
    const label = `${Math.round(view.zoom * 100)}%`;
    if (output.value !== label) output.value = label;
    canvas.classList.toggle('is-zoomed', view.zoom > 1);
    out.disabled = view.zoom <= 1;
    into.disabled = view.zoom >= 8;
    positionInfo();
  }

  function fit() {
    view = {zoom: 1, x: 0, y: 0};
    draw();
  }

  function zoomTo(next, origin = {x: 0, y: 0}) {
    view = zoomAt(view, next, origin);
    draw();
  }

  function zoomStep(direction) {
    const stops = [1, 1.25, 1.5, 2, 3, 4, 6, 8];
    if (direction < 0) stops.reverse();
    zoomTo(stops.find(stop => (stop - view.zoom) * direction > .001) ?? view.zoom);
  }

  function locate(index, magnify) {
    const region = regions[index];
    if (!region || !sheetWidth || !sheetHeight) return;
    const w = sheetWidth / view.zoom, h = sheetHeight / view.zoom;
    // Reserve enough space to read the card alongside or below the selection.
    const side = width > 620;
    const freeWidth = width - (side ? info.offsetWidth + 50 : 40);
    const freeHeight = height - (side ? 40 : info.offsetHeight + 50);
    const scale = Math.min(freeWidth / (w * (region.right - region.left)),
      freeHeight / (h * (region.bottom - region.top)));
    const zoom = magnify ? clamp(scale, 1, 8) : view.zoom;
    const x = (.5 - (region.left + region.right) / 2) * w * zoom;
    const y = (.5 - (region.top + region.bottom) / 2) * h * zoom;
    view = {zoom, x: x - (width - freeWidth) / 2 + 20, y: y - (height - freeHeight) / 2 + 20};
    draw();
  }

  function selectDetail(index) {
    if (index !== -1 && !regions[index]) return;
    selected = index;
    details.value = String(optionIndex[index] ?? -1);
    show(index);
    if (index === -1) return;
    const box = bounds(index);
    if (box.top < 0 || box.bottom > height || box.left < 0 || box.right > width) locate(index, true);
    mount.dispatchEvent(new CustomEvent('home-layout-select', {
      bubbles: true, composed: true,
      detail: {sheet: sheet(), detail: sheet().hotspots[index], sheetIndex, detailIndex: index},
    }));
  }

  function populateDetails(items) {
    // A chair may be repeated around a table. Keep every footprint clickable
    // while offering one menu entry for a set of identical objects.
    const unique = new Map();
    optionIndex = items.map((item, i) => {
      const key = JSON.stringify([item.title, item.dimensions, item.description, item.href, item.walk]);
      if (!unique.has(key)) unique.set(key, item.targetIndex ?? i);
      return unique.get(key);
    });
    const choices = [...unique.values()];
    details.replaceChildren(new Option(`Explore ${choices.length} details`, '-1'));
    for (const index of choices) {
      const {title, dimensions} = items[index];
      const repeated = choices.some(i => i !== index && items[i].title === title);
      const label = repeated && dimensions ? `${title} · ${dimensions}` : title;
      details.add(new Option(label, index));
    }
    details.parentElement.hidden = !items.length;
    explorer.classList.toggle('has-details', items.length > 0);
  }

  function selectSheet(index) {
    if (!sheets[index]) return;
    sheetIndex = index;
    picker.value = String(index);
    pointers.clear();
    press = pinch = lastTap = safariGesture = null;
    canvas.classList.remove('is-dragging');
    canvas.setAttribute('aria-label', `${sheet().title} interactive plan`);
    downloads.open = false;
    const links = find('[data-plan-downloads]');
    links.replaceChildren();
    for (const item of sheet().downloads || []) {
      const href = safeLink(item.href);
      if (!href) continue;
      const link = document.createElement('a');
      link.textContent = item.label;
      link.href = href;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      links.append(link);
    }
    downloads.hidden = !links.childElementCount;
    const items = sheet().hotspots || [];
    regions = items.map(regionFor);
    hitOrder = [...regions].sort((a, b) => a.area - b.area);
    populateDetails(items);
    selectDetail(-1);
    image?.remove();
    error.hidden = true;
    image = new Image(sheet().width, sheet().height);
    image.alt = sheet().caption || sheet().title;
    image.draggable = false;
    image.onerror = event => {
      if (event.target === image) {
        selectDetail(-1);
        error.hidden = false;
      }
    };
    image.src = sheet().src;
    art.prepend(image);
    fit();
  }

  sheets.forEach((item, i) => picker.add(new Option(item.title, i)));
  listen(picker, 'change', () => selectSheet(Number(picker.value)));
  listen(details, 'change', () => selectDetail(Number(details.value)));
  listen(find('.plan-clear'), 'click', () => {
    selectDetail(-1);
    canvas.focus({preventScroll: true});
  });
  listen(find('.plan-locate'), 'click', () => locate(selected, true));
  listen(out, 'click', () => zoomStep(-1));
  listen(into, 'click', () => zoomStep(1));
  listen(find('[data-fit]'), 'click', fit);
  listen(document, 'pointerdown', event => {
    if (downloads.open && !event.composedPath().includes(downloads)) downloads.open = false;
  });
  listen(expand, 'click', () => {
    if (dialog.open) {
      dialog.close();
      return;
    }
    mount.style.minHeight = mount.offsetHeight + 'px';
    dialog.append(explorer);
    expand.innerHTML = cross;
    expand.title = 'Close';
    expand.setAttribute('aria-label', 'Close expanded floor plan');
    dialog.showModal();
    draw();
    canvas.focus({preventScroll: true});
  });
  listen(dialog, 'close', () => {
    mount.append(explorer);
    mount.style.minHeight = '';
    expand.innerHTML = enlarge;
    expand.title = 'Expand';
    expand.setAttribute('aria-label', 'Expand floor plan');
    draw();
    expand.focus({preventScroll: true});
  });

  listen(explorer, 'keydown', event => {
    if (event.key === 'Escape' && downloads.open) {
      downloads.open = false;
      downloads.querySelector('summary').focus();
    } else if (event.key === 'Escape' && active >= 0) {
      selectDetail(-1);
      canvas.focus({preventScroll: true});
    } else if (event.target !== canvas || event.ctrlKey || event.metaKey || event.altKey) return;
    else if (event.key === '+' || event.key === '=') zoomStep(1);
    else if (event.key === '-') zoomStep(-1);
    else if (event.key === '0' || event.key === 'Home') fit();
    else if (event.key === 'Enter') selectDetail(active === selected && selected >= 0 ? -1 : Math.max(active, 0));
    else {
      const moves = {ArrowLeft: [60, 0], ArrowRight: [-60, 0], ArrowUp: [0, 60], ArrowDown: [0, -60]};
      if (!moves[event.key]) return;
      const [dx, dy] = moves[event.key];
      if ((view.zoom <= 1 || event.shiftKey) && regions.length) {
        const direction = dx + dy > 0 ? -1 : 1;
        const start = active < 0 ? (direction < 0 ? regions.length : -1) : active;
        const index = (start + direction + regions.length) % regions.length;
        if (selected >= 0) selectDetail(index);
        else {
          show(index);
          if (view.zoom > 1) locate(index, false);
        }
      } else {
        view.x += dx;
        view.y += dy;
        draw();
      }
    }
    event.preventDefault();
  });
  listen(canvas, 'wheel', event => {
    if (!event.ctrlKey && !event.metaKey) return;
    event.preventDefault();
    if (selected < 0) show(-1);
    zoomTo(view.zoom * Math.exp(-event.deltaY * .01), point(event));
  }, {passive: false});

  function startPinch() {
    pinch = pointers.size === 2 ? {view: {...view}, points: [...pointers.values()]} : null;
  }

  listen(canvas, 'pointerdown', event => {
    if (event.button !== 0 || info.contains(event.target)) return;
    canvas.setPointerCapture(event.pointerId);
    const position = point(event);
    pointers.set(event.pointerId, position);
    press = pointers.size === 1 ? {id: event.pointerId, position, moved: false, time: event.timeStamp} : null;
    if (pointers.size > 1) lastTap = null;
    startPinch();
    canvas.focus({preventScroll: true});
  });
  listen(canvas, 'pointermove', event => {
    const after = point(event);
    if (!pointers.has(event.pointerId)) {
      if (!pointers.size && selected < 0 && event.pointerType !== 'touch') show(at(after));
      return;
    }
    const before = pointers.get(event.pointerId);
    pointers.set(event.pointerId, after);
    if (press && Math.hypot(after.x - press.position.x, after.y - press.position.y) > 5) press.moved = true;
    if (pointers.size === 1 && (!press || press.moved)) {
      if (selected < 0) show(-1);
      view.x += after.x - before.x;
      view.y += after.y - before.y;
      canvas.classList.add('is-dragging');
      draw();
    } else if (pointers.size === 2 && pinch) {
      if (selected < 0) show(-1);
      view = pinchAt(pinch.view, pinch.points, [...pointers.values()]);
      draw();
    }
  });
  listen(canvas, 'pointerleave', () => {
    if (selected < 0) show(-1);
  });
  listen(canvas, 'blur', () => {
    if (selected < 0) show(-1);
  });

  function tap(event, position) {
    const double = lastTap && event.timeStamp - lastTap.time < 320 &&
      Math.hypot(position.x - lastTap.position.x, position.y - lastTap.position.y) < 24;
    if (double || event.shiftKey) {
      zoomTo(event.shiftKey || view.zoom === 8 ? view.zoom / 2 : view.zoom * 2, position);
      lastTap = null;
      return;
    }
    const index = at(position);
    selectDetail(selected === index ? -1 : index);
    lastTap = {time: event.timeStamp, position};
  }

  function release(event) {
    if (!pointers.has(event.pointerId)) return;
    const position = point(event);
    const tapped = event.type === 'pointerup' && press && press.id === event.pointerId && !press.moved
      && Math.hypot(position.x - press.position.x, position.y - press.position.y) <= 5
      && event.timeStamp - press.time < 500;
    if (tapped) tap(event, position);
    else lastTap = null;
    pointers.delete(event.pointerId);
    press = null;
    startPinch();
    if (!pointers.size) canvas.classList.remove('is-dragging');
  }
  ['pointerup', 'pointercancel', 'lostpointercapture'].forEach(name => listen(canvas, name, release));
  // Safari sends native gesture events for trackpad pinch. Other browsers send Ctrl+wheel.
  listen(canvas, 'gesturestart', event => {
    event.preventDefault();
    safariGesture = {view: {...view}, origin: point(event)};
    press = lastTap = null;
  }, {passive: false});
  listen(canvas, 'gesturechange', event => {
    event.preventDefault();
    if (!safariGesture || pointers.size >= 2) return;
    zoomToGesture(event.scale);
  }, {passive: false});
  function zoomToGesture(scale) {
    view = zoomAt(safariGesture.view, safariGesture.view.zoom * scale, safariGesture.origin);
    draw();
  }
  listen(canvas, 'gestureend', event => {
    event.preventDefault();
    safariGesture = null;
  }, {passive: false});

  const observer = new ResizeObserver(draw);
  selectSheet(0);
  observer.observe(canvas);
  function destroy() {
    events.abort();
    observer.disconnect();
    if (dialog.open) {
      dialog.close();
      mount.style.minHeight = '';
    }
    explorer.remove();
    dialog.remove();
    drawings.delete(mount);
  }
  const api = {selectSheet, selectDetail, fit, destroy};
  drawings.set(mount, api);
  return api;
}

document.querySelectorAll('[data-plan-explorer]').forEach(mount => {
  const data = mount.querySelector('script[data-plan-data]');
  if (data) createPlanExplorer(mount, JSON.parse(data.textContent));
});
