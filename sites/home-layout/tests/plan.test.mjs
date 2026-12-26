import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {prepareSheets} from '../design-system/plan-data.mjs';
import {hitTest, regionFor, zoomAt, pinchAt} from '../design-system/plan-gestures.mjs';

const plans = JSON.parse(readFileSync(new URL('../example/studio.json', import.meta.url)));
const base = 'https://example.org/plans/studio.json';

test('independent drawings resolve links relative to the JSON and retain page anchors', () => {
  const [studio, garden] = prepareSheets(plans, base);
  assert.equal(studio.src, 'https://example.org/plans/studio.svg');
  assert.equal(studio.hotspots[0].href, '#workroom');
  assert.equal(studio.hotspots[0].walk, '#walk');
  assert.deepEqual(garden.downloads, []);
  assert.equal(plans[0].src, 'studio.svg');
});

test('a furnished corner selects its object before the enclosing room', () => {
  const details = prepareSheets(plans, base)[0].hotspots;
  const order = details.map(regionFor).sort((a,b) => a.area-b.area);
  for (const [x, y, index] of [[.39,.47,1],[.33,.69,0],[.63,.73,2],[.75,.68,3],[.98,.12,-1]]) {
    assert.equal(hitTest(order,x,y),index);
  }
});

test('malformed geometry and dangerous destinations do not reach the viewer', () => {
  const example = plans[0];
  const bad = change => prepareSheets([{...example, hotspots:[{...example.hotspots[0], ...change}]}],base);
  assert.throws(() => bad({href:'javascript:alert(1)'}));
  assert.throws(() => bad({polygon:[[.1,.1],[.1,.1],[.1,.2]]}));
  assert.throws(() => bad({x:.96}));
  assert.throws(() => bad({w:0}));
  assert.throws(() => bad({targetIndex:2}));
  assert.throws(() => prepareSheets([example, example],base));
});

test('wheel and pinch preserve the focal point while moving and clamp the zoom', () => {
  const view = {zoom:1,x:0,y:0};
  assert.deepEqual(zoomAt(view,2,{x:60,y:-20}),{zoom:2,x:-60,y:20});
  assert.equal(zoomAt(view,100,{x:0,y:0}).zoom,8);
  assert.equal(zoomAt(view,0,{x:0,y:0}).zoom,1);
  const next = pinchAt(view,[{x:-30,y:0},{x:30,y:0}],[{x:-40,y:8},{x:80,y:8}]);
  assert.deepEqual(next,{zoom:2,x:20,y:8});
});
