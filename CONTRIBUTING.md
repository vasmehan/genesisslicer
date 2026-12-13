# Contributing to GenesisSlicer

Thank you for helping.

1. **Bring your own AI.** Use your own Claude or other AI account, on your own computer, to try new infill ideas in this code. Send code and results as a pull request with the tokens used. Results count only if they reproduce here.
2. **Print and test.** Testers print both versions of a test part with the same filament and report weight, time, photos and, if they can, breaking force. Filament is reimbursed.
3. **Review.** Read the code and results and open an issue when something looks wrong. Pointing out a mistake is as valuable as new code.

## Rules that keep results honest

- A strength claim needs a physical test. Simulation numbers are always labelled as simulation.
- Failed results are published too.
- A result counts only if it can be run again and comes out the same.
- **Never share an API key or any other secret** in a pull request, issue or message. Nobody from the project will ever ask for one.

## Pull requests

- Keep each pull request to one thing: one batch of pool results, one infill idea, one fix.
- Say what you ran, on what kind of computer, and how many AI tokens it used, if any.
- The automatic check must pass before anything is merged. For pool pull requests that only add result files, the results that reproduce are published by themselves and the few that come out different are left out; anything else waits for a person.
