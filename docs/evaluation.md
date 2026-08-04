# Evaluation

AgentOps Workbench uses deterministic checks so report quality can be inspected without relying on a second language model as a judge.

## Metrics

| Metric | Weight | Meaning |
|---|---:|---|
| Root-cause terms | 30% | Expected scenario concepts appear in the report |
| Critical evidence coverage | 30% | The report cites the scenario's required evidence IDs |
| Citation validity | 25% | Every cited evidence ID exists in the collected package |
| Forbidden-claim check | 15% | Known unsupported assertions are absent |

The expectations are stored in `sample-data/evaluations.json`, separately from application code. Scores are intended for repeatable development feedback, not as a universal measure of model quality.

## Grades

- `excellent`: 90–100
- `good`: 75–89.9
- `needs_review`: 50–74.9
- `failed`: below 50

## Current limitation

Pattern checks cannot prove that every natural-language claim is entailed by its citation. The application therefore exposes individual metric details and never treats a high score as a guarantee. A future extension could add a locally hosted natural-language-inference model while retaining the deterministic checks.
