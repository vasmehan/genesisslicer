/* ==========================================================================
   GenesisSlicer progress site: THE ONLY FILE YOU NEED TO EDIT
   --------------------------------------------------------------------------
   Everything that changes over time lives here: phase status, progress,
   costs, links and the updates log. Edit the values, save, and
   re-upload this one file. The page redraws itself from this data.

   Phase status must be one of:
     "planned"      not started yet
     "next"         the phase that starts next
     "in-progress"  being worked on now
     "passed"       its check was met by measurement
     "failed"       its check was not met (say what happened in "note")

   Anything written in [square brackets] is a placeholder for you to fill in.
   ========================================================================== */

window.GENESIS = {
  lastUpdated: "2026-12-14",
  startDate: "2026-12-12",   // day 1 of the project; the site counts days from here

  links: {
    // Code repository, if you make one public. Leave "" to hide.
    repository: "https://github.com/vasmehan/genesisslicer",
    // Contact email or page. Leave "" to hide.
    contact: ""
  },

  funding: {
    currency: "USD"
  },

  // Cost estimate (USD, US prices, December 2026), rounded to thousands.
  // Equipment and filament include Washoe County, Nevada sales tax (8.265%).
  // The detailed estimate is in the project plan (Financial plan).
  estimate: {
    note: "Estimates in US dollars at US prices, December 2026, rounded to thousands, with Washoe County, Nevada sales tax on equipment and filament. The detailed estimate is in the project plan. Both printers, the QIDI Q2 and the QIDI Q3D Combo, are already paid; how the later phases are paid for is still open. They will be corrected after the first prints.",
    ownFunds: "$799, paid from our own funds",
    firstGoal: "$486.08, paid from our own funds",
    toGate2: "About $3,000, of which $1,285 is already paid",
    projectTotal: "About $8,000 to $9,000",
    server: "About $280 a month",
    work: "No AI token or salary costs: the team writes the code, runs the research and builds the testing rig itself. If we need more computing than our own computer gives, a Hetzner AX102 server (16 cores, 128 GB RAM) can be rented month by month for about $280, plus about $140 once; it is not in the totals."
  },

  // Cost per funding phase, rounded to thousands. Funding phase 1, the
  // simulations, costs nothing and has no row. Columns: phase, items, total.
  budget: [
    { phase: "2 · First printer, paid", items: "QIDI Q2, $486.08, bought December 14, 2026 from our own funds; arrives December 23 to 28, 2026", total: "$486.08, paid" },
    { phase: "3 · Second printer, paid", items: "QIDI Q3D Combo, $799, bought December 14, 2026 from our own funds; expected in May 2027", total: "$799, paid" },
    { phase: "4 · Measuring tools and filament", items: "Scale, micrometer, calipers, humidity meter and 10 kg of PLA", total: "Under $1,000" },
    { phase: "5 · Testing rig", items: "Self-built testing rig and 10 kg of PLA, to check that repeat prints break at about the same force", total: "About $1,000" },
    { phase: "6 · First 5 testers", items: "Spools and shipping for the first 5 testers", total: "About $1,000" },
    { phase: "7 · Next 5 testers", items: "Spools and shipping for 5 more testers, to check that the gain holds on other printers", total: "About $1,000" },
    { phase: "8 · Learning from prints, part 1", items: "Camera, accelerometer, filament and shipping for testers", total: "About $1,000" },
    { phase: "9 · Learning from prints, part 2", items: "Optional thermal camera, filament and shipping for testers", total: "About $1,000" },
    { phase: "10 · Learning from prints, part 3", items: "Filament and shipping for testers, to check that predicted strength matches what is measured", total: "About $1,000" },
    { phase: "11 · New directions, part 1", items: "Hosting, filament and shipping for testers", total: "About $1,000" },
    { phase: "12 · New directions, part 2", items: "Hosting, filament and shipping for testers", total: "About $1,000" }
  ],
  budgetTotal: { phase: "All paid phases", items: "Eleven funding phases, each started only when the one before it is done; both printers are already paid", total: "About $8,000 to $9,000" },

  // People. Replace the [placeholders] with real names and details.
  team: [
    { role: "Author and founder", name: "Vasilije Mehandzic", text: "Wrote the plan and runs the project. [One or two sentences on your background.]" },
    { role: "Project lead (CEO)", name: "Vasilije Mehandzic*", text: "Runs the day-to-day research: test rounds, the testing rig, contact with a university lab and, later, the community testers. The role is unpaid for now; the budget goes only to equipment, filament and shipping.", note: "* For now. The project lead may change, for example to an expert in mechanical engineering or 3D printing." },
    { role: "AI agents", name: "Research team in simulation", text: "Write the code and test infill variants in simulation. No agent may claim an improvement without a physical measurement." }
  ],

  // Community testers program. Update the numbers as people join.
  community: {
    open: false,          // true once you accept applications
    testers: 0,           // testers who have joined
    targetTesters: null,  // e.g. 10 (null hides the target)
    signup: ""            // sign-up form link; "" hides the button
  },

  phases: [
    {
      id: 0,
      name: "Measurement loop",
      status: "next",
      progress: 0,
      summary: "Testing rig, five benchmark parts, baselines from OrcaSlicer and PrusaSlicer, and an automated pipeline from G-code to results table.",
      gate: "Printing the same G-code repeatedly gives a breaking-force spread under 10%.",
      note: ""
    },
    {
      id: 1,
      name: "Slicer core",
      status: "planned",
      progress: 0,
      summary: "Layers, perimeters, standard infill, the validator and G-code output. Rust core with no AGPL code; Python layer for research.",
      gate: "Within ±10% of OrcaSlicer on breaking force, mass and print time.",
      note: ""
    },
    {
      id: 2,
      name: "Stress-following infill (first goal)",
      status: "planned",
      progress: 0,
      summary: "FEA stress field drives infill paths and density. AI agents test variants in parallel in simulation; only the best are printed.",
      gate: "At least 20% higher breaking force than OrcaSlicer at equal mass, with at most 15% longer print time.",
      note: "",
      milestone: true
    },
    {
      id: 3,
      name: "Expansion",
      status: "planned",
      progress: 0,
      summary: "Part orientation, stress-aware perimeters, a second printer, PETG alongside PLA.",
      gate: "The gain holds on 2 printers and 2 materials.",
      note: ""
    },
    {
      id: 4,
      name: "Learning from prints",
      status: "planned",
      progress: 0,
      summary: "Camera, accelerometer and a results database for every print; the learning engine calibrates the model per printer and filament.",
      gate: "Predicted breaking force within ±10% of the measured value.",
      note: ""
    },
    {
      id: 5,
      name: "New directions",
      status: "planned",
      progress: 0,
      summary: "Continuous toolpaths, slightly curved layers, a user interface, and opening the project to others.",
      gate: "",
      note: ""
    }
  ],

  // The first 30 days, in public. status: "done", "now" or "next".
  nextSteps: [
    { when: "Before day 1", title: "Plan, budget and site drafted", cost: "$0", status: "done" },
    { when: "Day 1", title: "Public repository goes live with the plan as its first dated commit; this site gets its progress page", cost: "$0", status: "now" },
    { when: "Week 1", title: "The five benchmark parts sliced in OrcaSlicer and PrusaSlicer; predicted mass and print time posted", cost: "$0", status: "next" },
    { when: "December 14", title: "Two printers bought: a QIDI Q2, arriving December 23 to 28, and a QIDI Q3D Combo, expected in May 2027", cost: "$1,285.08, paid", status: "done" },
    { when: "Late December", title: "The QIDI Q2 arrives; the first benchmark parts are printed on it, timed, weighed and photographed; measuring tools and filament bought", cost: "Under $1,000", status: "next" },
    { when: "After that", title: "Testing rig built, or a university lab arranged; first breaking-force numbers", cost: "About $1,000", status: "next" },
    { when: "May 2027", title: "The QIDI Q3D Combo arrives as the second printer", cost: "$799, paid", status: "next" }
  ],

  // Public spending ledger. Add one line per expense, newest first.
  // e.g. { date: "2027-01-05", item: "Digital scale 0.01 g", amount: 32, category: "Equipment" }
  ledger: [
    { date: "2026-12-14", item: "QIDI Q2 printer (first printer)", amount: 486.08, category: "Equipment" },
    { date: "2026-12-14", item: "QIDI Q3D Combo printer (second printer)", amount: 799, category: "Equipment" }
  ],

  // Newest first. Add a new entry at the top for each update.
  updates: [
    {
      date: "2026-12-14",
      title: "Plan change: a QIDI Q2 arrives this month, the Q3D Combo in May",
      text: "We also bought a QIDI Q2 for $486.08 from our own funds, and it arrives December 23 to 28, 2026. The QIDI Q3D Combo is now expected only in May 2027, so the Q2 becomes our first printer and the Q3D our second. Our own printing starts in late December, so a print service is no longer needed, and no other second printer has to be bought. The whole plan now comes to about $8,000 to $9,000; how the later phases are paid for is still open."
    },
    {
      date: "2026-12-14",
      title: "A printer bought: a QIDI Q3D Combo",
      text: "We bought a QIDI Q3D Combo for $799 from our own funds. It arrives about mid-March 2027, and the plan was reordered around it. Until it arrives, simulations keep running on our own computer, and a print service in Fernley, Nevada prints the first test parts, for about $40 to $240. Once the Q3D is here, the measuring tools and the testing rig come next, and a second printer later. The whole plan now comes to about $8,000 to $10,000; how the later phases are paid for is still open."
    },
    {
      date: "2026-12-13",
      title: "Simulations now run on our own computer",
      text: "All simulations now run on our own Ryzen 9 computer and are checked again on GitHub before they count. This page shows the rough results, the pictures and what each phase of the project costs."
    },
    {
      date: "2026-12-13",
      title: "Budget split into small funding phases",
      text: "The budget is now ten small funding phases of about $1,000 each, about $8,000 to $10,000 in all, with Washoe County, Nevada sales tax. The first is the QIDI Plus5 Combo and 10 kg of PLA, then the testing rig, and the rest follow in order. There are no AI token or salary costs: the team does the work and builds the rig itself. Nothing has been bought yet."
    },
    {
      date: "2026-12-12",
      title: "First simulation round published",
      text: "Five test parts, their stress fields, and stress-line infill compared with a normal grid at the same amount of plastic. In the model, about 21 points more of the infill runs along the load on average. Simulation only, nothing printed yet; see Results in the menu. The project now lives on GitHub, with code and every result in the open."
    },
    {
      date: "2026-12-12",
      title: "Author and project lead named",
      text: "Vasilije Mehandzic is the author and, for now, the project lead. The lead may change later; the role's budget stays at $5,000, paid per finished phase."
    },
    {
      date: "2026-12-12",
      title: "Budget and project lead defined",
      text: "Costs estimated per phase. An expert lead from Serbia is budgeted at $5,000, paid $1,000 after each of Phases 0 to 4."
    },
    {
      date: "2026-12-12",
      title: "Project plan written",
      text: "One measurable goal, six phases, and a measured check before each next step."
    }
  ]
};
