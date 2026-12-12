# How the comparison works

## Start with the same patients

Each day starts empty at 08:00. For each hour, draw independent uniform values U and accumulate intervals of −60 log(1 − U) / λ minutes until the hour ends. Restart at the new rate. This gives 160 expected arrivals over ten hours. The service and routing draws use a separate random stream. Each schedule replays the entire patient list, so a faster queue cannot change who needs further assessment.

Registration and triage precede consultation. Nursing staff handle triage and further assessment in a shared first-come queue. Only the doctor queue uses priority. A randomly selected 10% have precedence over waiting routine patients. Nobody interrupts an ongoing visit. This is an illustrative queue rule with no clinical interpretation.

The first two columns of the route matrix in [clinic.yaml](../configs/clinic.yaml) form the transient matrix Q. Starting at consultation, the first row of (I − Q)⁻¹ gives 1.25 consultations and 0.3125 assessments per arrival. Multiplying by the admission column gives 0.15625 expected admission requests per arrival. Admission and discharge both end the simulation for that patient.

## Decide when cover is available

| Team | 08–10 | 10–12 | 12–14 | 14–16 | 16–18 | Hours |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Fixed doctors | 5 | 5 | 5 | 5 | 5 | 50 |
| Reallocated doctors | 4 | 7 | 4 | 5 | 5 | 50 |
| Fixed nurses | 3 | 3 | 3 | 3 | 3 | 30 |
| Reallocated nurses | 3 | 4 | 2 | 3 | 3 | 30 |

Two registration staff stay throughout. The simple peak rule moves one doctor from 12–14 to 10–12. All extra staff scenarios add cover for the full day.

For each role, expected work equals expected arrivals times mean service minutes per arrival. I shift 50% of doctor demand and 20% of nursing demand forward by an hour to allow for earlier stages. The last hour retains any overflow. These fractions are assumptions. Because each role has its own fixed hours, a constant multiplier on all its service times cancels when normalising block shares.

For baseline headcount n and block workload shares pᵢ, SciPy’s MILP solver chooses integer cover xᵢ to minimise Σ |xᵢ − 5n pᵢ| subject to Σ xᵢ = 5n and max(1, n − 2) ≤ xᵢ ≤ n + 2. Two inequalities per block bound the absolute deviation. The objective measures workload alignment. Waiting time is evaluated afterwards in SimPy.

At a reduction in cover, ongoing visits finish before slots are withdrawn. At 18:00 arrivals stop, and the final team clears the remaining queues. An overrun at a block boundary may require extra work. Equal scheduled hours therefore do not imply equal cost.

## Measure uncertainty

Seeds 0–99 identify independent days within each demand level. For each seed I subtract the fixed schedule’s daily mean wait from the alternative’s. The interval is the sample mean difference plus or minus the 97.5th percentile of Student’s t with 99 degrees of freedom times the standard error. These are individual intervals without a multiple-comparison adjustment. They exclude uncertainty in the input assumptions.

[Demand tests](../results/comparison.csv) multiply every rate by 1.1, 1.2 or 1.3. [Sensitivity tests](../results/sensitivity.csv) vary one parameter at a time using the original schedules. No extra replications were selected based on the observed effect.

## Forecast one day ahead

The separate calendar multiplies daily rates by a repeating sequence of 1.15, 1, 1, 0.95, 1, 0.85 and 0.75. Seeds 10000–10111 keep these days separate from the main experiment. The first seven days supply lagged features. Models refit at days 84, 91, 98 and 105 using all earlier eligible days. Each forecast uses hour, weekday, the count seven days earlier and the mean at that hour over the previous seven days.

| Forecast | Hourly MAE | Hourly RMSE | Mean queue minutes |
| --- | ---: | ---: | ---: |
| Same hour last week | 4.36 | 5.33 | 25.96 |
| Previous seven days | 3.44 | 4.35 | 25.62 |
| Poisson regression | 3.06 | 3.92 | 25.41 |
| Random forest | 3.18 | 3.99 | 25.60 |

The [daily results](../results/forecast_days.csv) use the same allocation rule for each model. The synthetic generator gives Poisson regression a favourable setting. Forecast rankings on these four weeks cannot establish which model would work best elsewhere.
