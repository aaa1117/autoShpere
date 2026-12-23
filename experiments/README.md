# Experiments

Throwaway measurement tools, kept apart from production code.

- Nothing in `experiments/` is imported by `backend/` or `mobile/`.
- Each experiment ends with a written decision. Code worth keeping is rewritten
  properly into the product. It is never copied over as-is.

| Experiment | Question | Status |
|---|---|---|
| [`trip-logger/`](trip-logger/) | Can a phone detect driving and measure distance reliably enough for estimated mileage? | Ready to run |
