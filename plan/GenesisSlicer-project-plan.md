# GenesisSlicer: project plan

Dec 12, 2026 · Author: Vasilije Mehandzic

Project site: [genesisslicer.com](https://genesisslicer.com/) · Code and results: [github.com/vasmehan/genesisslicer](https://github.com/vasmehan/genesisslicer)

## Summary

GenesisSlicer starts from one measurable goal: infill that follows the stress lines inside a part, on an ordinary 3-axis printer, aiming for at least 20% higher breaking force than OrcaSlicer at the same mass. Only once that goal is proven by measurement does the project widen to perimeters, toolpaths, a physical model and learning from real prints.

Three principles hold from day one:

- **AI proposes, a deterministic engine decides.** No path goes into G-code until the validator checks it (geometry, machine limits, flow, collisions).
- **Measurement is the main product.** Without test prints and a testing rig, there is no claim that anything is better.
- **Build on, don't repeat.** Arachne, adaptive layers and curved slicing already exist; the project starts where they stop.

## What already exists

Most ideas in the thesis already have a published paper or an implementation, but none of them optimizes a print for the part's load in an everyday slicer. That is the space for GenesisSlicer.

| Approach | What it does | What remains open |
| --- | --- | --- |
| [Arachne](https://research.tudelft.nl/en/publications/a-framework-for-adaptive-width-control-of-dense-contour-parallel-) (Kuipers et al., CAD 2020) | Variable-width perimeters; the default generator in [PrusaSlicer 2.5+](https://help.prusa3d.com/article/arachne-perimeter-generator_352769?product=mini) | Width is chosen by geometry, not by load; users report seam and gap-fill problems with a 0.6 mm nozzle |
| [Adaptive layer height](https://www.obico.io/blog/orca-slicer-adaptive-and-variable-layer-height-guide-smoother-3d-prints/) (Orca, PrusaSlicer) | Thinner layers on slopes, thicker ones on flat areas; 27.7% shorter print on a sphere example | The criterion is surface finish, not strength |
| [CurviSlicer](https://courant.nyu.edu/gcl/papers/2019-CurviSlicer.pdf) (Etienne et al., ACM TOG 2019) | Slightly curved layers on a 3-axis printer; volume error of 57 mm³ versus 149 mm³ for adaptive slicing | Needs a pointed nozzle, slope limited by collisions, strength not measured |
| [S³-Slicer](https://guoxinfang.github.io/S3_Slicer) (Zhang, Fang et al., SIGGRAPH Asia 2022) | Curved layers for support-free printing, strength and better surfaces | Needs a multi-axis printer |
| [Principal stress line infill](https://par.nsf.gov/servlets/purl/10281574) (Sales, Kwok, Chen, JMP 2021) | Turns an FEA stress field into paths; 54.6% higher breaking force than Triangle infill at the same mass (cantilever) | Research prototype, 2D per layer, in no slicer |
| [Camera error correction](https://pmc.ncbi.nlm.nih.gov/articles/PMC9378646) (Brion, Pattinson, Nature Comm. 2022) | A network trained on about 1.2 million images corrects flow, speed, Z offset and temperature during printing | Fixes the print in progress, doesn't teach the slicer for the next one |
| [FullControl](https://pypi.org/project/fullcontrol/) (Python, GPLv3) | Paths designed point by point, without a slicer | Good reference for the output format, not an optimizer |

**Libraries to reuse:**

- [Clipper2](https://angusj.com/clipper2/Docs/Overview.htm): polygon offsetting and boolean operations, free for commercial use too.
- [Manifold](https://github.com/elalish/manifold): reliable mesh boolean operations, Apache-2.0, with Python and Rust bindings.
- libslic3r from [PrusaSlicer](https://en.wikipedia.org/wiki/PrusaSlicer) and [OrcaSlicer](https://www.linuxlinks.com/orcaslicer-g-code-generator-3d-printers/) is AGPLv3, and CuraEngine [stayed AGPL](https://community.ultimaker.com/topic/18824-cura-license-update-%E2%80%93-from-agpl-to-lgpl/). If their code is built in, GenesisSlicer becomes AGPL too; if they are used only for comparison, the license choice stays open.

## The first measurable goal

The first goal is load-aware infill on one 3-axis printer: at the same mass as OrcaSlicer, the part should carry at least 20% more force, with at most 15% longer print time.

Why this goal:

- **The proof already exists.** The principal stress line paper showed 54.6% higher breaking force at the same mass, but only as a research prototype. The job is to turn that into a reliable slicer, not to invent it from scratch.
- **It works on an ordinary printer.** Non-planar and multi-axis slicing need a special nozzle or machine; infill needs nothing.
- **Measurement is cheap and clear.** Breaking force, mass and time are measured with a testing rig, a scale and a timer, with no subjective scoring.
- **Arachne already solved perimeters** by geometry, so a different perimeter algorithm would struggle to show a big difference.

What the user gives: the model, the material, where the part is supported and where the force acts (in the first version, a choice among a few typical cases). What the slicer does: it computes the stress field (FEA), then adapts infill density and direction to that field, while perimeters and the rest come from proven algorithms.

The goal is dropped if, after Phase 2, the gain is under 10% on two of three benchmark parts.

## How we measure

Every result compares GenesisSlicer with OrcaSlicer and PrusaSlicer on the same printer, the same spool of filament and the same number of perimeters, with mass matched within ±2%.

**Benchmark parts:**

1. A cantilever with the same geometry as in the stress line paper, for a direct comparison with the published result.
2. A three-point bending beam, sized per ISO 178.
3. An L-bracket with two screw holes, as a realistic machine part.
4. A hook, for load along a curved path.
5. A tensile specimen per ISO 527, only for calibrating the material in the physical model.

**Metrics:**

| Metric | How it is measured | Target versus Orca |
| --- | --- | --- |
| Breaking force (N) | Testing rig, constant speed of 5 mm/min | At least +20% |
| Specific strength (N/g) | Breaking force divided by mass | At least +20% |
| Stiffness (N/mm) | Slope of the force-displacement curve | Not worse |
| Mass (g) | Scale accurate to 0.01 g | Within ±2% |
| Print time (min) | Real time from the printer, not the slicer's estimate | At most +15% |
| Dimensional accuracy (mm) | Micrometer, 5 points per part | Not worse |

**Procedure:**

1. 5 pieces for each combination of part and slicer, printed in random order to avoid effects of humidity and nozzle wear.
2. Parts rest 48 hours at room temperature before testing.
3. For every piece we keep the G-code (with a hash), the settings, mass, time, force-displacement curve and a photo of the fracture.
4. A result counts only if the difference is statistically significant (Welch t-test, p < 0.05), and it is shown with a 95% confidence interval.

This whole loop, from G-code to the results table, must be automated by the end of Phase 1, because every future algorithm will go through it.

## Architecture

The AI layer only proposes parameters and variants, while a deterministic engine computes geometry and paths and alone decides what becomes G-code.

&#91;embedded content: architecture · 4 engines, a validator and a learning loop\]

Every printed and measured variant goes into the results database, from which the learning engine calibrates the physical model, so each round improves the prediction for the next one. In the first version, the optimizer is classic optimization over an FEA model, and machine learning comes in only once the database has enough measured prints.

## Project phases

The project runs in six phases, and it moves to the next phase only when the previous phase passes its measured check.

&#91;embedded content: project phases · 6 phases, 5 measured checks\]

Phase 2 is the first real test of the thesis; Phases 0 and 1 exist so its result can be trusted. A rough estimate for one person with AI agents is about 6 to 9 months until Phase 2 passes its check, but it depends most on how fast physical tests go, so the estimate gets corrected after Phase 0. Our own printer, a QIDI Q3D Combo, arrives about mid-March 2027. Until then a print service in Fernley, Nevada prints the first test parts, and the full physical tests start once the Q3D is here.

## Team

- **Wes, founder (US):** owns the project and makes the decision at the end of each phase.
- **Vasilije Mehandzic, project lead (CEO)\*:** runs the day-to-day research: test rounds, the testing rig, contact with a university lab and, later, the community testers. The role is unpaid for now.
- **AI agents:** write code and test variants in simulation, as described under Where AI agents work.

\* The project lead may change.

For now nobody is paid from the budget: the team writes the code, runs the research and builds the testing rig itself, so the money goes only to equipment, filament and shipping. If a paid lead joins later, for example an expert in mechanical engineering, that becomes a new line in the budget. A contract with someone in another country has tax and legal effects on both sides, so check them before signing. A lead in Serbia may also make it easier to use a testing rig at a local university.

## Financial plan

The project is paid for in small funding phases. Each starts only once the one before it is done, and rounded to thousands most paid phases come to about $1,000; the whole plan comes to about $8,000 to $10,000. Funding phase 1, the simulations, costs nothing, because they run on our own Ryzen 9 computer. Until our own printer arrives, funding phase 2 pays a print service in Fernley, Nevada to print the first test parts. Funding phase 3, the printer, is already paid: we bought a QIDI Q3D Combo for $799 from our own funds on December 14, 2026, and it arrives about mid-March 2027. From then the work starts in earnest: funding phase 4 is the measuring tools and filament, funding phase 5 the testing rig, and the first real test of the idea comes after that, at about $2,000 to $3,000 in all. How the phases after the Q3D are paid for is still open. The table below keeps the detailed estimate.

All figures are estimates in US dollars, at US prices in December 2026. Equipment, filament and printing include Nevada sales tax for Washoe County, 8.265%; shipping doesn't, and amounts are rounded to $10. The budget has no AI token or salary costs: the team does the work itself. The low end assumes a cheaper frame for the testing rig and no optional equipment.

**Assumptions:**

- **Printing before the Q3D arrives:** Layers Layers 3D in Fernley lists PLA at $0.05 to $0.12 per gram, with a $10 minimum order and local pickup. We count 75 parts: the five benchmark parts, 5 copies each, sliced three ways (OrcaSlicer, PrusaSlicer and our first stress-line infill). At 10 to 25 g per part that is 0.75 to 1.9 kg, about $40 to $240 with tax. The service has to print from our files and settings for the comparison to be fair; that still has to be checked with them.
- **Filament:** PLA Rapido costs $24.99 per kg, about $27 with tax, and we count the same price for PETG, which comes in from Phase 3. One benchmark part is 10 to 25 g, plus about 30% for calibration and failed prints; Phase 2 is about 640 parts. The 20 kg bought in funding phases 4 and 5 also cover research Phases 1 and 2.
- **Testers, from Phase 3:** each round, a tester gets 2 spools (one for the tests, one as a thank-you), about $54 with tax, plus shipping of the spools and prepaid return shipping for the parts, about $20 to $30. That is about $75 to $85 per tester per round in the US; shipping to other countries costs more.
- **Equipment:** the Q3D Combo at the price we paid, the second printer at its listed price and the testing rig from its parts list; the rest is approximate and should be checked before buying.
- **Server, optional:** if we need more computing than our own computer gives, a Hetzner AX102 server (16-core Ryzen 9 7950X3D, 128 GB RAM, 2 × 1.92 TB NVMe) can be rented for €259 a month plus €129 once, about $280 a month and $140 once at the ECB rate of December 11, 2026 (1 EUR = 1.0820 USD). It is rented month by month, only when needed, and is not in the totals.

| Funding phase | What it pays for | Equipment | Filament and printing | Shipping | Total |
| --- | --- | --- | --- | --- | --- |
| 2 · Printing service | About 75 first test parts printed in Fernley until the Q3D arrives | 0 | 40–240 | 0 | 40–240 |
| 3 · Our printer, paid | QIDI Q3D Combo, bought December 14, 2026 from our own funds; arrives about mid-March 2027 | 799 | 0 | 0 | 799 |
| 4 · Measuring tools and filament | Scale and measuring tools, 10 kg PLA | 70–130 | 270 | 0 | 340–400 |
| 5 · Testing rig | Rig parts, 10 kg PLA; Phase 0 check | 780–890 | 270 | 0 | 1,050–1,160 |
| 6 · Second printer | QIDI Plus5 Combo, or a second Q3D; research Phase 3 | 920 | 0 | 0 | 920 |
| 7 · First 5 testers | Spools and shipping | 0 | 480 | 100–150 | 580–630 |
| 8 · Next 5 testers | Spools and shipping; Phase 3 check | 0 | 480 | 100–150 | 580–630 |
| 9 · Learning from prints, part 1 | Camera, accelerometer, filament; research Phase 4 | 50–140 | 500 | 130–200 | 680–840 |
| 10 · Learning from prints, part 2 | Optional thermal camera, filament | 0–430 | 500 | 130–200 | 630–1,130 |
| 11 · Learning from prints, part 3 | Filament and shipping; Phase 4 check | 0 | 500 | 130–200 | 630–700 |
| 12 · New directions, part 1 | Hosting, filament; research Phase 5 | 0–50 | 680 | 200–300 | 880–1,030 |
| 13 · New directions, part 2 | Hosting, filament | 0–50 | 680 | 200–300 | 880–1,030 |
| **All paid phases** | | **2,620–3,410** | **4,400–4,600** | **990–1,500** | **8,010–9,510** |

The research phases (0 to 5, under Project phases) run alongside the funding phases. Besides funding phase 1, two research steps need no money and so have no funding phase of their own: the slicer core (Phase 1), whose code is written while we wait for the Q3D, and load-aware infill with about 640 test parts (Phase 2), tested on the Q3D after funding phase 5 and printed from the 20 kg already bought.

Equipment by funding phase:

- **Funding phase 3:** the QIDI Q3D Combo, 799, paid December 14, 2026 from our own funds, arriving about mid-March 2027. It is a CoreXY printer with a 260 × 260 × 260 mm build volume, a 0.4 mm nozzle and a heated chamber up to 70 °C, and its QIDI Box dries filament, so no separate dryer is needed.
- **Funding phase 4:** a scale (0.01 g), micrometer, calipers and humidity meter, 60–120; 70–130 with tax.
- **Funding phase 5:** a testing rig built from parts, modeled on the open MT-02 rig from TU Wien (up to 3.5 kN), 724–822 depending on the frame; 780–890 with tax.
- **Funding phase 6:** the QIDI Plus5 Combo as the second printer, 849; 920 with tax. A second Q3D can take its place.
- **Funding phase 9:** a camera, 30–100, and an accelerometer, 10–30; about 50–140 with tax.
- **Funding phase 10:** a thermal camera, 0–400 (optional); 0–430 with tax.
- **Funding phases 12 and 13:** hosting for the site and results, 0–50 each.

### How to start slowly

Money is spent only once the previous step works:

1. **Funding phase 1, now until the Q3D arrives, $0:** simulations run on our own Ryzen 9 computer, and we set up the repository, automatic slicing with OrcaSlicer and PrusaSlicer, and the results database.
2. **Funding phase 2, until the Q3D arrives, about $40 to $240:** a print service in Fernley prints the first benchmark parts from our files, so print settings and part masses can be compared before our own printer arrives.
3. **Funding phase 3, $799, paid:** the QIDI Q3D Combo, ordered December 14, 2026 and arriving about mid-March 2027; from then the benchmark parts are printed on it, and print time is compared.
4. **Funding phase 4, under $1,000:** a scale and the other measuring tools, and 10 kg of PLA.
5. **Funding phase 5, about $1,000:** the parts for the self-built rig and 10 kg of PLA; then breaking force is measured and the Phase 0 check is done.

After that the slicer core is finished at no cost, and the Phase 2 check is done on the Q3D with filament already bought. The second printer comes in funding phase 6, for research Phase 3, and testers from funding phase 7, when there is a result worth checking on other printers, so the call for testers can start once Phase 2 passes. How the phases after the Q3D are paid for is still open; we'll decide as we go.

## Protecting the idea

Publishing this plan protects the idea against other people's patents, but not against copying.

- **Copyright** covers the text, the diagrams and, later, the code, but not the idea. Anyone may build a similar slicer.
- **Prior art:** once the plan is published with a date, it counts as prior art, so no one else can patent what it describes. A dated commit in a public repository is a simple record of that.
- **Our own patent is possible\*:** in the US, an inventor has one year after their own public disclosure to file. Europe has no such grace period, so publishing first rules out a European patent.
- **What is already public:** stress-line infill itself was published in 2021, so on its own it most likely can't be patented. Only new, specific techniques that the project develops could be.
- **A patent to check:** IBM's US 12623410, granted in May 2026, covers changing infill at stress points in regions that an ML model predicts people will hold. GenesisSlicer doesn't use that step, but a patent attorney should review it before launch.

\* A possibility, not a promise. A filing needs a patent attorney and money that isn't in this budget, and a patent can conflict with an open license. The decision comes after Phase 2, once it's clear whether the project has produced anything new.

## Open by default

Once Phase 0 works, the whole project runs in public through the site, so anyone can follow every step.

- **Every result public:** the code, every test print with its G-code hash, force-displacement curve and fracture photo go to the public results table on the site, failed results included.
- **Every dollar public:** every expense is listed on the site with its date, what it bought and what it cost.
- **What Claude runs:** AI agents write the code, run the simulations, update the site after every round, draft a report after each check, and keep the public log.
- **What stays with people:** money, contracts, accounts, legal and patent decisions, and confirming physical test results stay with Wes and the project lead. Claude can't hold funds or sign anything.

### The first 30 days, in public

These are the targets for the first month:

1. **Day 1:** the public repository goes live with this plan as its first dated commit, and the site gets a progress page.
2. **Week 1:** the five benchmark parts are sliced in OrcaSlicer and PrusaSlicer, and the predicted mass and print time are posted.
3. **Week 2:** the first parts, printed at a print service in Fernley until our own printer arrives, weighed and photographed as the first rows of the public results table.
4. **From mid-March 2027:** the QIDI Q3D Combo arrives, a testing rig is built or a university lab arranged, and the first breaking-force numbers are posted.

## Tech stack

The proposal is a Rust core, with research and the AI layer in Python, joined by a thin binding layer.

| Layer | Option A | Option B | Proposal |
| --- | --- | --- | --- |
| Core: geometry, toolpaths, validator | Rust, with the Rust ports of Clipper2 and Manifold | C++, with the original Clipper2 and Manifold | Rust: the compiler catches more errors in code that agents write, and both key libraries exist for it |
| Research and learning | Python (NumPy, PyTorch) | Julia | Python, because the FEA and ML tools are there |
| FEA for the stress field | A Python FEA library (e.g. FEniCSx or scikit-fem) | An external solver (e.g. CalculiX) | Start with a Python library; check licenses before choosing |
| Input and output | 3MF and STL in, G-code out |  | The same, with load-case metadata in 3MF |
| Printer firmware | Klipper | Marlin or Prusa firmware | Klipper, because it gives the most data and control |
| Results database | SQLite to start | PostgreSQL once there are more printers | SQLite, then switch when needed |
| User interface | Command line and a web G-code viewer | A full desktop GUI | No GUI until Phase 4 |

License decision: the core is written without code from AGPL slicers, and PrusaSlicer, OrcaSlicer and CuraEngine serve only as reference and for comparison.

## Hardware and measuring equipment

For the first goal, one open printer and a testing rig are enough; the camera and sensors are needed only in Phase 4.

| Equipment | Purpose | From phase |
| --- | --- | --- |
| 3-axis printer with Klipper firmware, 0.4 mm nozzle | All test prints; open firmware gives access to data | 1 |
| A second printer (a Plus5 Combo or a second Q3D) | Checks that the result isn't tied to one machine, and doubles print capacity | 3 |
| Testing rig with a load cell up to about 5 kN and displacement measurement | Breaking force and stiffness; can be built, or a university lab can be used | 1 |
| Scale (0.01 g), micrometer, digital calipers | Mass and dimensions | 1 |
| Filament drying (the QIDI Box in the Q3D Combo) and a humidity meter | The same conditions for all prints | 1 |
| Camera above the bed | A shot of every layer for learning print quality | 4 |
| Accelerometer on the toolhead | Vibration; Klipper already supports it for tuning | 4 |
| Thermal camera | Cooling and layer temperature, for the physical model | 4, optional |

Everything uses one material (PLA from one maker) until the first goal is proven, then PETG and others are added.

## Where AI agents work

Agents work as a research team in simulation, while people and physical prints decide what is really better. Physical printing is the bottleneck, so the agents' main job is to reject weak ideas in simulation before they use up filament.

| Role | What the agent does | What stays with a person |
| --- | --- | --- |
| Algorithm researcher | Each agent implements one variant in its own branch (e.g. paths along stress lines, density by von Mises stress, oriented gyroid) | Choosing which directions to explore |
| Simulation judge | Slices all variants, scores them with the FEA model and ranks them | Deciding which 2 or 3 variants get printed |
| Code reviewer | Writes tests and checks that the validator lets through only allowed paths | Approving every change to the validator |
| Results analyst | Reads force-displacement curves and fracture photos, compares prediction with measurement, proposes the next round | Setting up, testing and confirming results |
| Report writer | Makes a table and a short conclusion after each round | The decision at the end of each phase |

Two rules for agents: none may declare an improvement without a physical measurement, and none changes the validator without human review.

## Main risks

The biggest risk isn't technical but scope: a project chasing five directions at once proves none of them. That's why each phase has one goal and one measured check.

| Risk | Why it matters | Mitigation |
| --- | --- | --- |
| Scope grows faster than proof | Five research directions without measurement give only a demo | One goal per phase, a criterion for dropping it |
| The user doesn't know the part's load | No load case means no stress field | A few typical cases at first, later suggestions from geometry (screw holes, supports) |
| Fracture runs between layers, not through infill | With force along Z, infill helps little | Measure orientation too; part orientation is a candidate for Phase 3 |
| The gain holds only for lab parts | A cantilever isn't a real part | L-bracket and hook in the benchmark from day one |
| Longer prints because of curved paths | Users won't accept +50% time | An upper limit of +15%, path-order optimization |
| Physical prints are slow | One round of tests takes days | Filtering in simulation, a second printer, an automated pipeline |
| AI generates unsafe G-code | Collisions, overheating, printer damage | A deterministic validator and a simulation before every print |
| AGPL license | Copied code forces its license on the whole project | A core without AGPL code; other slicers only for comparison |
| A change of lead | A new lead may be hard to find, and a paid contract across countries has tax and legal effects | The role is unpaid for now; any pay becomes a new budget line, and the contract is checked before signing |
| Existing patents | IBM's US 12623410 covers related stress-based infill changes | Patent attorney review before launch; no ML step that predicts where people hold a part |

## Sources

- [A Framework for Adaptive Width Control of Dense Contour-Parallel Toolpaths in FDM](https://research.tudelft.nl/en/publications/a-framework-for-adaptive-width-control-of-dense-contour-parallel-), Kuipers et al., CAD 2020
- [Arachne perimeter generator](https://help.prusa3d.com/article/arachne-perimeter-generator_352769?product=mini), Prusa Knowledge Base
- [Orca Slicer: adaptive and variable layer height](https://www.obico.io/blog/orca-slicer-adaptive-and-variable-layer-height-guide-smoother-3d-prints/), Obico
- [CurviSlicer: Slightly curved slicing for 3-axis printers](https://courant.nyu.edu/gcl/papers/2019-CurviSlicer.pdf), Etienne et al., ACM TOG 2019
- [S³-Slicer](https://guoxinfang.github.io/S3_Slicer), Zhang, Fang et al., SIGGRAPH Asia 2022
- [Function-aware slicing using principal stress line for toolpath planning](https://par.nsf.gov/servlets/purl/10281574), Sales, Kwok, Chen, Journal of Manufacturing Processes 2021
- [Generalisable 3D printing error detection and correction via multi-head neural networks](https://pmc.ncbi.nlm.nih.gov/articles/PMC9378646), Brion, Pattinson, Nature Communications 2022
- [FullControl](https://pypi.org/project/fullcontrol/), PyPI
- [Clipper2](https://angusj.com/clipper2/Docs/Overview.htm), documentation
- [Manifold](https://github.com/elalish/manifold), GitHub
- [PrusaSlicer](https://en.wikipedia.org/wiki/PrusaSlicer), Wikipedia
- [OrcaSlicer](https://www.linuxlinks.com/orcaslicer-g-code-generator-3d-printers/), LinuxLinks
- [Cura license update: from AGPL to LGPL](https://community.ultimaker.com/topic/18824-cura-license-update-%E2%80%93-from-agpl-to-lgpl/), UltiMaker Community
- [How Much Is Filament for a 3D Printer? (2026 Pricing & Waste Guide)](https://www.snapmaker.com/blog/how-much-is-filament-for-a-3d-printer/), Snapmaker
- [TestrBot: the $300 Universal Test Machine](https://instructables.com/TestrBot-The-300-Universal-Test-Machine), Instructables
- [USPS Ground Advantage vs Priority Mail 2026](https://www.ship.com/post/usps-ground-advantage-vs-priority-mail-2026), Ship.com
- [MPEP 2153: Prior art exceptions under AIA 35 U.S.C. 102(b)(1)](https://www.uspto.gov/web/offices/pac/mpep/s2153.html), USPTO
- [Guide for applicants: novelty and non-prejudicial disclosures](https://www.epo.org/en/legal/guide-epc/2023/ga_c3_3_1.html), European Patent Office
- [US 12623410 B2: Dynamic print infill adjustment for determined stress points](https://www.goveda.com/patent/US-12623410-B2), IBM
- [Defensive publication](https://en.wikipedia.org/wiki/Defensive_publication), Wikipedia
