# Compile an existing home

From the repository root, with Python 3.8+ and the repository’s Git LFS files available, run either build command. Each creates a self-contained static site without any installation, rendering or network access.

```sh
python3 sites/home-layout/compiler modern-block --out ./scratch/home-layout-demo/modern-block
python3 sites/home-layout/compiler mountain-house --out ./scratch/home-layout-demo/mountain-house
python3 -m http.server 8061 --bind 127.0.0.1 --directory ./scratch/home-layout-demo
```

Open [Modern Block](http://127.0.0.1:8061/modern-block/) or [Mountain House](http://127.0.0.1:8061/mountain-house/). The module and drawing data load over HTTP. Use a dedicated output directory. The compiler overwrites matching generated files and leaves unrelated files alone.

## Inputs and outputs

The first argument can also be a path to a trusted home folder. The compiler reads the home name, area convention and declared plan book from `project.json`. It reads the ordered `plans` and optional `supplemental_plans` from `gallery.json`. Each drawing needs a unique `level` and a home-relative PNG or SVG `path`. An explicit `title` and `caption` may accompany it. Matching sibling SVG, PNG and PDF files become local downloads. SVG takes priority for zoom. The SVG must be self-contained. PNG-only plans work with hand-authored targets. A PDF needs an SVG or PNG preview.

The output contains `index.html`, [runtime files](../design-system/) under `assets/`, drawing files under `plans/`, and [viewer data](../layout.schema.json) in `layout.json`. To integrate into another site, copy these directories and data, and use the [home-layout component](../README.md). Relative drawing URLs resolve beside the data file.

## Room and object detail

The reader pairs numbered SVG markers with dimensioned room schedules. It handles both standard SVG text and Matplotlib’s commented outline groups. It also attaches a two-axis measurement printed directly below a centered room label. Automatic hit regions cover the **labels**. Their on-screen size has no architectural meaning. Measurements come from the sheet including qualifications such as “zone”. Unmeasured labels remain unmeasured. Drawings with unsupported text layouts or no text still open for zoom and download.

For exact room, furnishing or garden regions, add `outputs/plans/hotspots.json` to a home or pass `--hotspots path/to/hotspots.json`. Each key matches a gallery level. A supplied array replaces auto-detection on that sheet only. An empty array turns off targets on that sheet. Coordinates are fractions of the full image from the upper left. The [component reference](../README.md) describes polygons, links and optional walkthrough URLs. Relative links need matching content at the destination.

```json
{
  "main": [
    {
      "title": "Study",
      "description": "View toward the garden.",
      "polygon": [[0.1, 0.2], [0.3, 0.2], [0.3, 0.4], [0.1, 0.4]]
    }
  ]
}
```

Run `python3 -m unittest discover -s sites/home-layout/compiler -v`. Tests exercise real plans, preserved measurements, invalid targets, per-sheet overrides and portable assets. Review generated targets visually against the original drawing after changing its layout.
