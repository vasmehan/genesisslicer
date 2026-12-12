# GenesisSlicer crowdfunding campaign (draft)

Dec 12, 2026 · @Wes

Draft text for a crowdfunding page, in English. Everything in \[square brackets\] is for you to fill in; nothing here claims results that don't exist yet.

## Title and short pitch

**Title options** (most platforms allow 60 to 80 characters):

1. GenesisSlicer: a slicer that prints stronger parts
2. Help build a 3D printing slicer that follows stress lines
3. Stronger 3D prints from the same plastic: GenesisSlicer

**Short pitch** (the line under the title, about 135 characters):

> An open research project to build a slicer that lays infill along a part's stress lines, aiming for 20% stronger prints at the same weight.

**Tagline for sharing:**

> Same plastic, stronger part. Every claim measured, not guessed.

## Story

### The problem

Every 3D printing slicer fills the inside of a part the same way, whatever it will be used for. A shelf bracket, a drone arm and a decorative vase all get the same grid or gyroid pattern. The plastic doesn't go where the force goes.

Researchers have already shown that this can change. In a [2021 study](https://par.nsf.gov/servlets/purl/10281574), printing paths that follow a part's principal stress lines gave **54.6% higher breaking force than standard Triangle infill at the same weight** on a test cantilever. But that was a research prototype. You still can't get it in the slicer you use every day.

### What GenesisSlicer will do

GenesisSlicer is a new slicer built around one question: where will this part be loaded, and where will it break?

You give it your model, the material, where the part is held and where the force pushes. It computes the stress field inside the part, then lays the infill along it: denser and aligned where the load runs, lighter where it doesn't. Perimeters and everything else come from proven methods.

The first goal is concrete and measurable. On an ordinary 3-axis printer, at the same part mass as OrcaSlicer, a GenesisSlicer part should carry **at least 20% more force before breaking**, with **at most 15% longer print time**.

### AI proposes, a deterministic engine decides

AI agents do much of the work: they write and test competing infill strategies, rank them in simulation and report on every round. But no AI output goes straight to your printer. A deterministic validator checks every toolpath against the machine's limits, flow and collisions, and only paths that pass become G-code.

### Measured, not claimed

This project makes no promises it can't measure. Every result compares GenesisSlicer with OrcaSlicer and PrusaSlicer on the same printer, the same spool and the same number of perimeters, with mass matched within 2%. Five copies of every part, a 48-hour rest, then a mechanical test. A gain only counts if it is statistically significant.

And if the idea doesn't work, you'll hear that too. If the gain is under 10% on two of three benchmark parts after Phase 2, this goal is dropped, and backers get a full report on what was learned.

### Why your support matters now

The plan is written; no parts have been printed or tested yet. Your support pays for the AI compute that writes and tests the code, the measuring rig that turns ideas into numbers, the filament for hundreds of test prints, and a project lead. Progress is public on the project site: \[project site URL\].

## Built in the open\*

You won't donate and wait in the dark. Once Phase 0 works, the whole project runs in public through the project site, and backers can follow every step and help choose what comes next.

- **Every result public.** The code on [GitHub](https://github.com/vasmehan/genesisslicer), and every test print with its G-code hash, force-displacement curve and fracture photo, go into a public results table, failed results included.
- **Every dollar public.** Donations and expenses run through a platform with a public ledger, such as Open Collective, and every expense is listed on the site with its date, amount and purpose.
- **Backers vote on direction.** Before each gate, backers get a short report and vote on the next choice, such as which variant gets printed or which material comes next. Whether a gate passes is decided by measurement, not by vote.
- **What the AI agents run.** Claude agents write the code, run the simulations, update the site after every round, draft gate reports and voting proposals, and keep the public work log.
- **What stays with people.** Money, contracts, accounts, legal and patent decisions, and confirming physical test results stay with Vasilije Mehandzic as author and project lead.

Backing the project means donating and helping steer it, not buying a share. If backers were offered a share of the project or its profits, that would be an investment under US securities rules and would need a lawyer first.

### The first 30 days, in public

So you can see work from day one, these are the targets for the first month:

1. **Day 1:** the public repository goes live with the plan as its first dated commit, and the site gets its progress page.
2. **Week 1:** the five benchmark parts are sliced in OrcaSlicer and PrusaSlicer, and the predicted mass and print time are posted.
3. **Week 2:** first prints, weighed and timed, with photos, as the first rows of the public results table.
4. **Weeks 3 and 4:** a testing rig is built or a university lab arranged, the first breaking-force numbers are posted, and backers get the first update and vote.

&#91;Change "targets" to what actually happened once each step is done, with dates.\]

### \*A note on patents

The project is open, with one honest asterisk. New, specific techniques it develops might be patentable. In the US an inventor has one year after their own public disclosure to file; Europe has no such grace period. A filing would need a patent attorney and money that isn't in this budget, and it can conflict with an open license, so the decision comes after Gate 2, once it's clear whether anything new has been produced. This is a possibility, not a promise.

Infill that follows stress lines was published in 2021, so on its own it most likely can't be patented, and publishing this plan with a date makes it prior art that no one else can patent. One existing patent, [US 12,623,410](https://patents.google.com/patent/US12623410B2/en) (IBM, granted May 2026), covers changing infill at stress points in regions that an ML model predicts people will hold. GenesisSlicer doesn't use that step, but a patent attorney will review it before launch. Nothing here is legal advice.

## What the money buys

The whole project, all six phases plus the project lead, comes to roughly **$11,450 to $18,740**, or $6,450 to $13,740 without the lead. Reaching the first real proof (Gate 2) costs about **$4,400 to $7,800** with the lead, and Phase 0 about $1,230 to $2,710. The lead's $5,000 is paid as $1,000 at each of Gates 0 to 4, so the money follows measured results. These are rough estimates in US dollars at US prices, December 2026, to be corrected after Phase 0.

The low end assumes a printer already owned, a university testing rig and a cheaper AI model for routine work. The high end buys everything and uses the strongest model throughout. AI compute to Gate 2 is about 490 agent sessions, roughly 1.5 billion tokens.

| Phase | AI compute | Filament | Shipping | Equipment | Lead | Total (USD) |
| --- | --- | --- | --- | --- | --- | --- |
| 0 · Measurement loop | 80–240 | 40–50 | 0 | 110–1,420 | 1,000 | 1,230–2,710 |
| 1 · Slicer core | 400–1,200 | 80–100 | 0 | 0 | 1,000 | 1,480–2,300 |
| 2 · Stress-following infill | 500–1,500 | 200–300 | 0 | 0 | 1,000 | 1,700–2,800 |
| 3 · Expansion, 10 testers | 300–900 | 700–875 | 200–300 | 300–600 | 1,000 | 2,500–3,675 |
| 4 · Learning from prints, 20 testers | 300–900 | 1,100–1,375 | 400–600 | 40–530 | 1,000 | 2,840–4,405 |
| 5 · New directions, 20 testers | 300–900 | 1,000–1,250 | 400–600 | 0–100 | 0 | 1,700–2,850 |
| **All phases** | **1,880–5,640** | **3,120–3,950** | **1,000–1,500** | **450–2,650** | **5,000** | **11,450–18,740** |

Equipment by phase: in Phase 0 a Klipper printer ($0–600, $0 if already owned), a testing rig ($0–600: free at a university lab, about $300 to build one), a scale, micrometer and caliper ($60–120), and a filament dryer with humidity meter ($50–100). Phase 3 adds a second printer ($300–600); Phase 4 a camera ($30–100), an accelerometer ($10–30) and an optional thermal camera ($0–400). Platform and payment fees come on top: \[percent, from the platform's fee page\].

Suggested wording for the page:

> Every dollar goes to AI compute, measuring equipment, filament and shipping for test prints, and a project lead who is paid only as each measured gate is reached. We start small: our first goal of about $2,000 covers Phase 0 and the lead's first payment. If the campaign raises more than the goal, the extra goes to \[your choice, e.g. more community testers or a second material\].

## Community testers: print with us

A gain that holds on one printer proves little. From Phase 3, people with their own printers can join as testers and print the test sets, so the result is checked across many different machines. Testers are paid in filament, not money.

**The offer: 2 spools per tester per round.** One spool covers the test prints, the other is a thank-you. A test set is about 40 parts, roughly 0.5 to 1 kg of filament.

How it works:

1. **Apply.** Tell us your printer, firmware and nozzle. Testers are chosen so the group covers different machines.
2. **Receive the kit.** Two spools from the same production batch, the G-code files (each with a hash so nothing gets changed by accident) and a short print protocol.
3. **Print and record.** Print the set in the given order and record each part's mass, real print time and dimensions, plus a photo of the first layer.
4. **Mail the parts back.** All parts are broken on one testing rig, so every force number is measured the same way.

Why two spools and not three: one spool covers the tests with room for a failed print or two, and the second is a real thank-you. At three, more of the budget would go to free filament than to data.

How data quality is kept: everyone prints from the same filament batch, so differences come from printers rather than plastic. Each G-code file is checked by its hash, parts whose mass is off by more than 2% are flagged, and each tester's first set serves as a calibration check before their results count.

Suggested wording for the page:

> Have a 3D printer? From Phase 3 we're looking for community testers. You print our test parts on your machine and mail them back; we send you two spools per round, one for the tests and one to keep. Sign-ups open here: \[sign-up link\].

## Milestones

The project runs in six phases. Each ends with a gate that must be met by physical measurement before the next phase starts. Phase 2 is the first real test of the idea; Phases 0 and 1 exist so its result can be trusted. The rough estimate is 6 to 9 months to Gate 2, and it depends most on how fast physical tests go.

1. **Phase 0: Measurement loop.** Testing rig, five benchmark parts, OrcaSlicer and PrusaSlicer baselines, an automated pipeline from G-code to results table. *Gate 0:* the same G-code printed repeatedly gives a breaking-force spread under 10%.
2. **Phase 1: Slicer core.** Layers, perimeters, standard infill, the validator and G-code output; a Rust core with no AGPL code. *Gate 1:* within 10% of OrcaSlicer on force, mass and time.
3. **Phase 2: Stress-following infill (the first goal).** The stress field drives infill paths and density; AI agents test variants in simulation and the best are printed. *Gate 2:* at least 20% more breaking force at equal mass, at most 15% longer print time.
4. **Phase 3: Expansion.** Part orientation, stress-aware perimeters, a second printer, PETG next to PLA, community testers. *Gate 3:* the gain holds on 2 printers and 2 materials.
5. **Phase 4: Learning from prints.** Camera, accelerometer and a results database; the model calibrates itself per printer and filament. *Gate 4:* predicted breaking force within 10% of measured.
6. **Phase 5: New directions.** Continuous toolpaths, slightly curved layers, a user interface, opening the project to others.

A first raise of about $2,000 covers Phase 0 and the lead's first payment; a bigger goal of about $3,200 to $5,100 for Phases 1 and 2 follows after Gate 0. \[Adjust if you'd rather raise for more at once.\]

## Risks and challenges

This is research, and research can fail. Here is what could go wrong and what the plan does about it.

- **The gain may be too small.** The published 54.6% came from a lab prototype on one part. If the gain is under 10% on two of three benchmark parts after Phase 2, this goal is dropped.
- **The biggest risk is scope.** A project chasing five directions at once proves none of them, so each phase has one goal and one gate.
- **Users may not know the load on their part.** Without a load case there's no stress field. The first version offers a few typical load cases; later versions suggest them from geometry such as screw holes and supports.
- **Parts can break between layers.** When force runs along Z, infill helps little. Orientation is measured too, and part orientation is planned for Phase 3.
- **Gains may only hold for lab parts.** A cantilever isn't a real part, so an L-bracket and a hook are in the benchmark from day one.
- **Curved paths can slow printing.** Print time is capped at 15% longer than OrcaSlicer.
- **Physical testing is slow.** One round takes days. Simulation filters out weak ideas first, and a second printer and community testers add capacity.
- **AI could produce unsafe G-code.** A deterministic validator and a simulation check every toolpath before it reaches a printer.
- **Licensing.** Copying code from AGPL slicers would force that license on the whole project, so the core is written without it; other slicers are used only for comparison.
- **Timeline.** The 6 to 9 month estimate to Gate 2 is rough and will be corrected after Phase 0. The compute estimate is also rough, and AI prices can change.

## The team

Only you can write this part. Backers fund people as much as ideas, so keep it short and concrete.

**Founder**

> Hi, I'm Vasilije Mehandzic, based in \[city\], USA. I \[one or two sentences on your background: what you do, how long you've been 3D printing, relevant engineering or software experience\]. I started GenesisSlicer because \[your reason, in your own words\].

**Project lead (CEO): Vasilije Mehandzic\***

> For now I also lead the project and run the day-to-day research: test rounds, the testing rig, contact with a university lab and, later, the community testers. The budget sets aside $5,000 for this role over the whole project, paid as $1,000 at each of Gates 0 to 4, so the money follows measured results.

*\* For now. The project lead may change, for example to an expert in mechanical engineering or 3D printing; the role's budget stays the same.*

**AI agents**

> AI agents write the code and test infill variants in simulation. No agent may claim an improvement without a physical measurement, and none may change the validator without human review.

Updates: I'll post one \[how often, e.g. every two weeks\] on \[where: the project site, the campaign page, a newsletter\]. You can reach me at \[contact\].

Also useful to add: photos of the team or the printer setup, and a link to the code repository: [github.com/vasmehan/genesisslicer](https://github.com/vasmehan/genesisslicer).

## Where to run the campaign

Running it from the US opens the big platforms. Accounts are reviewed before money arrives, which takes from a few days to a few weeks. Checked December 12, 2026.

| Platform | Best for | Before launch |
| --- | --- | --- |
| [GitHub Sponsors](https://docs.github.com/en/sponsors/getting-started-with-github-sponsors/about-github-sponsors) | Monthly or one-time support for open-source work | Two-factor sign-in, a Stripe account and a tax form; GitHub reviews the application in a few days |
| [Open Source Collective](https://opencollective.com/opensource/updates/updating-open-source-collectives-eligability-criteria) | A public budget and expenses, donations from anyone | The repository must sit under a GitHub organization, not a personal account |
| [Kickstarter](https://help.kickstarter.com/en-us/articles/16236650-who-can-use-kickstarter) | Hardware and software projects with rewards; all-or-nothing | Kickstarter [reviews the project before launch](https://help.kickstarter.com/en-us/articles/16236411-how-long-does-it-take-to-build-and-launch-a-project) |
| [GoFundMe](https://support.gofundme.com/hc/articles/360001972748) | One-time donations; built mainly for personal causes, but a research project can run there | Organizer in one of 20 supported countries, the US included |

Suggested slow start: a GitHub organization and public repository with the site today; this week, apply to GitHub Sponsors and open a GoFundMe or send a Kickstarter campaign for review. First goal: about $2,000.

If the project lead later changes to someone abroad, for example in Serbia, paying them from US funds is a contractor payment with tax and legal effects on both sides, so check them with an accountant before signing.

The \[project site URL\] links to whichever platform you pick; set the link in the site's data file.
