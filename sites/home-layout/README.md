# Home Layout

An interactive HTML floor plan for static websites. Draw attention to a room, the table inside it, or a corner of the garden. The viewer keeps labels and dimensions legible as the drawing moves. It works with ordinary SVG or raster images and plain JSON. It has no runtime dependencies.

## Try it

From this directory, run `python3 -m http.server 8000`, then open the [Orchard studio example](http://localhost:8000/example/). The two original [drawings](example/studio.svg) and [sample data](example/studio.json) are self-contained. The garden sheet demonstrates a second scale. The worktable sits inside a larger room and the reading room has an L-shaped boundary.

## Embed a drawing

Copy the contents of [design-system](design-system/) to an asset directory with `python3 sync.py /path/to/website/assets`. Include one stylesheet and one module on the page. Use as many independent viewers as needed.

```html
<link rel="stylesheet" href="assets/plan-explorer.css">
<script type="module" src="assets/home-layout.js"></script>
<home-layout src="plans/studio.json">
  <noscript><a href="plans/studio.svg">Open the plan</a></noscript>
</home-layout>
```

Serve the page over HTTP or HTTPS. Serve both `.js` and `.mjs` as JavaScript modules. Images and download links in an external JSON file resolve relative to that file. A link beginning with `#` addresses a section of the page containing the viewer. Cross-origin JSON requires a server that allows the page to read it.

For a single HTML file with its own data, leave off `src` and embed a JSON block. Escape literal less-than signs in generated JSON as `\u003c` to keep the script boundary intact.

```html
<home-layout>
  <script type="application/json" data-plan-data>
    [{
      "id":"ground", "title":"Ground floor",
      "src":"plans/studio.svg", "width":1000, "height":640,
      "hotspots":[{
        "title":"Workroom", "dimensions":"16′ × 16′",
        "x":0.10, "y":0.125, "w":0.48, "h":0.75,
        "description":"The windows face the orchard.",
        "href":"#workroom", "linkLabel":"See photos", "walk":"/tour/#workroom"
      }]
    }]
  </script>
</home-layout>
```

## Describe a plan

The [JSON Schema](layout.schema.json) describes an ordered array of drawings. Give each drawing a unique `id`, a `title`, an image `src`, and its full `width` and `height`, including margins. Add a descriptive `caption` for assistive technology. The optional `downloads` array holds objects with a `label` and an `href`. The optional `hotspots` array holds the details.

| Detail | Meaning |
| --- | --- |
| `title` | Name in the picker and detail card |
| `x`, `y`, `w`, `h` | Rectangle measured from its upper left |
| `polygon` | Alternative boundary as three or more `[x,y]` points in perimeter order |
| `dimensions`, `description` | Measured dimensions and a short explanation, both supplied as text |
| `href`, `linkLabel` | Room page or anchor and its link label |
| `walk`, `walkLabel` | A link into a walkthrough for this room and its optional label |
| `targetIndex` | Redirect a label or second hit region to a zero-based hotspot index on this sheet |

Use fractions between 0 and 1 for coordinates. Divide horizontal pixels by drawing width and vertical pixels by drawing height. The origin is at top left and Y increases downward. The smallest matching area wins when objects overlap. Use verified measurements for dimensions. The viewer does not infer real-world distances from the artwork.

## Interaction and API

Hover to preview a detail. Click or tap to pin it, then use **Focus** to frame it. The detail picker reaches small objects without pointing. Use the arrow keys on the focused drawing and press Enter to pin or Escape to clear. Drag to pan, pinch or use the zoom buttons to change scale, and press the percentage button to fit. Expand opens a modal viewer.

For the custom element, wait for `home-layout-ready` before calling `selectSheet(index)`, `selectDetail(index)` or `fit()`. Use zero-based indices and `selectDetail(-1)` to clear. Setting a new `src` cancels any pending request. The `home-layout-error` event exposes `event.detail.error`. Optional `error-label` and `retry-label` attributes set the loading error text.

```js
document.addEventListener('home-layout-select', event => {
  const {sheet, detail, sheetIndex, detailIndex} = event.detail;
  console.log(sheet.id, detail.title, sheetIndex, detailIndex);
});
```

For a page builder, use `<div data-plan-explorer>` with the same inline `script[data-plan-data]` and load `plan-explorer.js` directly. Or mount a viewer in a plain container from JavaScript. Use one mounting method per container.

```js
import {createPlanExplorer, prepareSheets} from './assets/home-layout.js';
const viewer = createPlanExplorer(container, prepareSheets(drawings, document.baseURI));
viewer.selectSheet(0);
viewer.selectDetail(1);
// Remove listeners before discarding the host container.
viewer.destroy();
```

## Build and test

The [compiler](compiler/README.md) adapts home project data. The runtime can be copied without it. `python3 sync.py /path/to/assets --check` compares the deployed runtime to the canonical sources byte for byte. Drawing data stays with each host site.

Run `npm test` with Node 20 or later for geometry, validation and zoom checks. Run `npm run test:browser` with Playwright and its Chromium browser installed for desktop and touch interaction checks. The browser test serves its own fixture through request interception.

Original code by Homes project contributors, MIT. The sample drawings are original concept illustrations under CC BY 4.0.
