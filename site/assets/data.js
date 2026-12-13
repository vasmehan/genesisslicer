/* ==========================================================================
   GenesisSlicer progress site: THE ONLY FILE YOU NEED TO EDIT
   --------------------------------------------------------------------------
   Everything that changes over time lives here: phase status, progress,
   funding numbers, links and the updates log. Edit the values, save, and
   re-upload this one file. The page redraws itself from this data.

   Phase status must be one of:
     "planned"      not started yet
     "next"         the phase that starts next
     "in-progress"  being worked on now
     "passed"       its gate was met by measurement
     "failed"       its gate was not met (say what happened in "note")

   Anything written in [square brackets] is a placeholder for you to fill in.
   ========================================================================== */

window.GENESIS = {
  lastUpdated: "2026-12-13",
  startDate: "2026-12-12",   // day 1 of the project; the site counts days from here

  links: {
    // Your crowdfunding page. Leave "" to hide the Support buttons.
    campaign: "",
    // Code repository, if you make one public. Leave "" to hide.
    repository: "https://github.com/vasmehan/genesisslicer",
    // Contact email or page. Leave "" to hide.
    contact: ""
  },

  funding: {
    currency: "USD",
    goal: null,     // e.g. 8000  (null shows "Goal to be announced")
    raised: 0,      // update as donations come in
    backers: 0
  },

  // Cost estimate (USD, US prices, December 2026), rounded to thousands.
  // Equipment and filament include Washoe County, Nevada sales tax (8.265%).
  // The detailed estimate is in the project plan (Financial plan).
  estimate: {
    note: "Estimates in US dollars at US prices, December 2026, rounded to thousands, with Washoe County, Nevada sales tax on equipment and filament. The detailed estimate is in the project plan. They will be corrected after the first prints.",
    ownFunds: "About $1,000",
    firstGoal: "About $1,000",
    toGate2: "About $3,000 to $4,000",
    projectTotal: "About $8,000 to $10,000",
    server: "About $280 a month",
    work: "No AI token or salary costs: the team writes the code, runs the research and builds the testing rig itself. If we want more computing than the volunteers give, a Hetzner AX102 server (16 cores, 128 GB RAM) can be rented month by month for about $280, plus about $140 once; it is not in the totals."
  },

  // Cost per funding phase, rounded to thousands. Funding phase 1, the
  // simulations, costs nothing and has no row. Columns: phase, items, total.
  budget: [
    { phase: "2 · First printer, own funds", items: "QIDI Plus5 Combo printer with filament dryer ($849) and 10 kg of PLA; paid from our own funds", total: "About $1,000" },
    { phase: "3 · Testing rig and measuring tools", items: "Self-built testing rig, scale, micrometer, calipers, humidity meter and 10 kg of PLA; first fundraising goal, Gate 0", total: "About $1,000" },
    { phase: "4 · Second printer", items: "QIDI Q3D Combo ($999) once it is available, or a second Plus5", total: "About $1,000" },
    { phase: "5 · First 5 testers", items: "Spools and shipping for the first 5 community testers", total: "About $1,000" },
    { phase: "6 · Next 5 testers", items: "Spools and shipping for 5 more testers; Gate 3", total: "About $1,000" },
    { phase: "7 · Learning from prints, part 1", items: "Camera, accelerometer, filament and shipping for testers", total: "About $1,000" },
    { phase: "8 · Learning from prints, part 2", items: "Optional thermal camera, filament and shipping for testers", total: "About $1,000" },
    { phase: "9 · Learning from prints, part 3", items: "Filament and shipping for testers; Gate 4", total: "About $1,000" },
    { phase: "10 · New directions, part 1", items: "Hosting, filament and shipping for testers", total: "About $1,000" },
    { phase: "11 · New directions, part 2", items: "Hosting, filament and shipping for testers", total: "About $1,000" }
  ],
  budgetTotal: { phase: "All paid phases", items: "Ten funding phases, each started only when the one before it is done", total: "About $8,000 to $10,000" },

  // People. Replace the [placeholders] with real names and details.
  team: [
    { role: "Author and founder", name: "Vasilije Mehandzic", text: "Wrote the plan and runs the project and the campaign. [One or two sentences on your background.]" },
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
    { when: "Before day 1", title: "Plan, budget, site and campaign drafted", cost: "$0", status: "done" },
    { when: "Day 1", title: "Public repository goes live with the plan as its first dated commit; this site gets its progress page", cost: "$0", status: "now" },
    { when: "Week 1", title: "The five benchmark parts sliced in OrcaSlicer and PrusaSlicer; predicted mass and print time posted", cost: "$0", status: "next" },
    { when: "Week 2", title: "First prints, timed, with photos, as the first rows of the public results table", cost: "About $1,000, from our own funds", status: "next" },
    { when: "Weeks 3–4", title: "Scale and testing rig bought and built, or a university lab arranged; first mass and breaking-force numbers; first update and funder vote", cost: "About $1,000, the first fundraising goal", status: "next" }
  ],

  // Public spending ledger. Add one line per expense, newest first.
  // e.g. { date: "2027-01-05", item: "Digital scale 0.01 g", amount: 32, category: "Equipment" }
  ledger: [],

  // How the project is run in public. status: "live" or "planned".
  openProject: [
    { name: "Public plan and budget", status: "live", text: "The goal, the six phases, their gates and the cost of each phase are on this site." },
    { name: "Every result public", status: "planned", text: "Code on GitHub at github.com/vasmehan/genesisslicer, and every test print with its G-code hash, force curve and fracture photo, failed results included." },
    { name: "Every dollar public", status: "planned", text: "Donations and expenses run through a platform with a public ledger, such as Open Collective, and are listed below." },
    { name: "Funders vote on direction", status: "planned", text: "Before each gate, funders get a short report and vote on the next choice, such as which variant gets printed. Measurements, not votes, decide whether a gate passes." },
    { name: "What the AI agents run", status: "planned", text: "Claude agents write the code, run the simulations, update this site after every round, draft gate reports and voting proposals, and keep the public work log." },
    { name: "What stays with people", status: "live", text: "Money, contracts, accounts, legal and patent decisions, and confirming physical test results stay with the author and the project lead." }
  ],

  // Newest first. Add a new entry at the top for each update.
  updates: [
    {
      date: "2026-12-13",
      title: "Budget split into small funding phases",
      text: "The budget is now ten small funding phases of about $1,000 each, about $8,000 to $10,000 in all, with Washoe County, Nevada sales tax. We pay for the first, the QIDI Plus5 Combo and 10 kg of PLA, from our own funds; fundraising starts with the testing rig and goes on in order. There are no AI token or salary costs: the team does the work and builds the rig itself. Nothing has been bought yet."
    },
    {
      date: "2026-12-12",
      title: "Compute pool is open: anyone can help from home",
      text: "Download the code, run one command, and your computer works through simulation jobs for free, with no account and no API key. Each result is run again before it counts, and every contributor is thanked on the results page. The first test batch of 25 jobs took about 3 minutes of CPU time and cost $0. See Pool in the menu."
    },
    {
      date: "2026-12-12",
      title: "First simulation round published",
      text: "Five test parts, their stress fields, and stress-line infill compared with a normal grid at the same amount of plastic. In the model, about 21 points more of the infill runs along the load on average. Simulation only, nothing printed yet; see Results in the menu. The project now lives on GitHub, with code and every result in the open."
    },
    {
      date: "2026-12-12",
      title: "Author and project lead named",
      text: "Vasilije Mehandzic is the author and, for now, the project lead. The lead may change later; the role's budget stays at $5,000, paid per gate."
    },
    {
      date: "2026-12-12",
      title: "Project opened for funders",
      text: "Decided to run the whole project in public: open results, a public ledger, and funder votes on direction. Patent questions noted honestly; see the note at the bottom of this page."
    },
    {
      date: "2026-12-12",
      title: "Site and campaign drafted",
      text: "This site, the budget and the first campaign text are ready as a proposal. Nothing has been printed or measured yet."
    },
    {
      date: "2026-12-12",
      title: "Budget and project lead defined",
      text: "Costs estimated per phase. An expert lead from Serbia is budgeted at $5,000, paid $1,000 at each of Gates 0 to 4."
    },
    {
      date: "2026-12-12",
      title: "Project plan written",
      text: "One measurable goal, six phases, and a measurement gate before each next step."
    }
  ]
};
