# Sites

Website projects live here, separate from architectural models and shared assets.

## Home Layout

[Compile a home into an interactive website](home-layout/compiler/README.md) or [embed the viewer](home-layout/README.md) in an existing page. The compiler reads a home's gallery and drawing files. Add a room map for clickable walls, fixtures, and links to a walkthrough.

```sh
python3 sites/home-layout/compiler modern-block --out scratch/modern-block
```

## HOMES — Architectural Collection

[Open the public website](https://homes-architectural-collection.inlineblock.chatgpt.site)

[Site project and update instructions](home-collection/README.md)

A luxury-style portfolio with a collection landing page and one page for each of the eight current home concepts. Includes photographic studies, architectural views, every available occupied-level plan and plan downloads. Twin Gables presents its current reviewed concept; the compact revision will replace it after model and gallery review.

`home-collection/` is a standalone Sites source repository nested in this folder. Its existing public Site identity is stored in `home-collection/.openai/hosting.json`.
