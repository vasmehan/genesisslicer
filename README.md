# GenesisSlicer

An open research project to build an AI-native 3D printing slicer that lays infill along the stress lines in a part.

**First goal:** at least **20% more breaking force** than OrcaSlicer at **equal mass**, with no more than 15% extra print time, measured on printed parts and published with every result, failures included.

- **Project site and progress:** [vasmehan.github.io/genesisslicer/site](https://vasmehan.github.io/genesisslicer/site/)
- **Simulation results, round 1:** [vasmehan.github.io/genesisslicer/results](https://vasmehan.github.io/genesisslicer/results/)
- **Full plan:** [web page](https://vasmehan.github.io/genesisslicer/plan/plan.html) · [PDF](plan/GenesisSlicer-project-plan.pdf)

> **Status: simulation only. Nothing has been printed or measured yet.**
> Every number in this repository so far comes from a computer model. None of it is a strength claim.

## Round 1: simulation results

Five test parts, each with its own load case. For each part we compare a normal ±45° grid infill with a prototype that follows the principal stress directions. Both use the **same total line length** (within 2%), so the same plastic.

"Along the load" is how much of the infill runs in the direction of the main stress at its spot, weighted by how hard that spot is loaded. It is a **geometric indicator from a 2D model, not strength**.

| Part | Grid, along the load | Stress lines, along the load | Line length difference |
|---|---:|---:|---:|
| Cantilever | 51.9% | 64.3% | +0.1% |
| Three-point bending beam | 53.5% | 75.4% | −1.9% |
| L-bracket | 56.0% | 74.2% | +1.1% |
| Hook | 51.1% | 82.3% | −1.2% |
| Tensile specimen (ISO 527 1A) | 50.4% | 57.1% | +0.8% |

On average the stress-line infill puts about 18 percentage points more of its length along the load. Whether that turns into more breaking force is exactly what the printed tests have to show.

| Hook: stress field | Grid infill | Stress-line infill |
|---|---|---|
| ![Hook stress field](results/hook_stress.png) | ![Hook grid infill](results/hook_grid.png) | ![Hook stress-line infill](results/hook_lines.png) |

## What is in this repository

| Folder | What it is |
|---|---|
| `genesis/` | Research code: test parts (`parts.py`), meshing and STL export (`mesh.py`), 2D finite-element stress model (`fea.py`), grid and stress-line infill plus the comparison metric (`infill.py`) |
| `scripts/run_all.py` | Runs the whole round: parts, STLs, stress fields, both infills, pictures, `results.json` and the results page |
| `parts/` | The five test parts as STL files |
| `results/` | Round 1 pictures, raw numbers (`results.json`) and the results page |
| `plan/` | The project plan as a web page, PDF and Markdown |
| `site/` | The progress website, served at vasmehan.github.io/genesisslicer/site, with the plan and the crowdfunding campaign text in `site/docs/` |

## Run it yourself

Python 3.10 or newer:

```
pip install -r requirements.txt
python scripts/run_all.py
```

It takes about a minute and rewrites `parts/` and `results/`.

## How the model works, and its limits

- 2D plane-stress, linear elastic, nominal PLA (E = 3500 MPa, ν = 0.35), linear triangle elements (scikit-fem).
- Loads are 100 N (500 N for the tensile bar). Supports and loads are applied on small regions, so stresses right at those regions are not meaningful; we report the 99th percentile of von Mises stress.
- Infill is modelled as lines in one layer. Perimeters, layer bonding, anisotropy of printed plastic, travel moves and print time are not modelled yet.
- Stress lines are evenly spaced streamlines of both principal directions (Jobard–Lefer style), with spacing tuned until total length matches the grid.

## Next steps

1. Slice the same parts in OrcaSlicer and PrusaSlicer as baselines.
2. Turn stress-line infill into printable G-code and check it with a deterministic validator.
3. Print both versions on the same printer with the same filament and weight, break them on a test rig, publish force curves and fracture photos.

## License

Not chosen yet. Until a license is added, the code and documents are published for reading and review.

Project lead: Vasilije Mehandzic.
