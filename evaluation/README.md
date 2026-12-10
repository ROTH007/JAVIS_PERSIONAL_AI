# Evaluation harness

From Phase 2 onward, every claim ARCHON makes about itself is backed by a repeatable test here:
fixed datasets, pinned model digests, and a JSON + Markdown report per run.

- `datasets/`: task sets, labelled retrieval questions, adversarial cases
- `runs/`: run definitions (added in Phase 2)
- `reports/`: generated results, tagged with git commit, model digests and hardware (gitignored)

Research questions (see the architecture plan, section 12): local vs cloud quality, provider
fallback, retrieval accuracy, knowledge validation, hybrid reasoning, unauthorized-execution
prevention, and execution-verification accuracy.
