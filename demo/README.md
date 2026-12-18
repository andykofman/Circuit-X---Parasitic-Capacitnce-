# 2D capacitance solver · Interactive demo

Original development in this repository: April 2025. Browser edition: December 2026.

What happens if a metal shield between two wires loses its ground connection? Change the wire spacing and switch the strip between grounded and floating to compare the electric field and mutual capacitance.

From the repository root with Node.js 22.12+ and npm:

```sh
cd demo
npm ci
npm run dev
```

Open the local URL printed by Astro. To test the static build, run `npm run build` followed by `npm run preview`. Serve the build at the site root. The bundled examples need no Python process at runtime.

The browser reads precalculated fields from the December 2026 numerical study. The model describes a two-dimensional cross section. Values are capacitance per unit length, with no end effects.

From the repository root, install the study dependencies and regenerate the data.

```sh
python -m pip install -r requirements-study.txt
python -m pytest -q test_electrostatics.py
python demo/scripts/export-fields.py .
```

The exporter solves 19 unshielded, 15 grounded and 15 floating cases. It verifies charge conservation, symmetry and voltage bounds before writing the grids. At a 12 µm gap the mutual capacitance is 49.72 pF/m without the strip, 9.06 pF/m grounded and 64.63 pF/m floating.

## Source

The page lives in [src/pages/index.astro](src/pages/index.astro), with the interaction code in [src/components](src/components/) and data in [src/lib](src/lib/). Font licenses are included in [public/type](public/type/).
