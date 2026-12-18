<!-- HOSPITAL OPERATIONS    ·    OUTPATIENT CARE / JiaruiCao7/hospital-operations-simulation / 1b3a78170d60f6994686a0c8066b791f42929378 -->

<!-- TECHNICAL REPORT    /    SYNTHETIC CLINIC -->

# Can the same staff hours shorten the queue?

*Jiarui Cao · 18 December 2026 · [Analysis version 1b3a781](https://github.com/JiaruiCao7/hospital-operations-simulation/tree/1b3a78170d60f6994686a0c8066b791f42929378)*

> The clinic expects its busiest hour at 10 am. I moved two doctors into that slot. Across the day, patients waited 1.31 minutes longer on average.

Where did the extra time go? I checked the queues separately. Both the wait for a nurse and the wait for a doctor went up. When I moved nursing hours as well, both came down. All three schedules had 50 doctor hours, 30 nursing hours and 20 hours at registration.

| Daily cover | Hours | Nurse wait | Doctor wait | Total wait | Daily P90 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fixed cover | 100 | 14.42 | 13.30 | 29.18 | 61.05 |
| Move doctors | 100 | 15.21 | 13.82 | 30.49 | 64.03 |
| **Move both teams** | 100 | 11.56 | 9.46 | 22.47 | 48.18 |
| Add a nurse all day | 110 | 2.03 | 20.94 | 24.43 | 55.00 |

*Minutes per patient, averaged over 100 simulated days. Total wait includes registration. P90 is the mean of the daily 90th percentiles. Each schedule sees the same patients within a day.*

### What changed for patients?

Moving both teams saved 6.71 minutes per visit on average, about 23% of the original wait. The 95% interval for the mean saving ran from 5.57 to 7.85 minutes. I’d also want to know how often a clinic had a worse day. On 11 of the 100 days, moving both teams increased the mean wait.

Adding a nurse for the whole day was a separate experiment. The wait for nursing care fell by 12.39 minutes. Those same patients spent another 7.64 minutes waiting for doctors. They saved 4.75 minutes across the visit.

### What I’d check before trying those hours

At 30% higher arrival rates, patients still waited nearly 86 minutes under the joint plan. Moving hours can change when people get seen. It leaves the amount of scheduled cover unchanged.

I’d start with a week of actual rotas and ask who can change shifts, when staff take breaks and what happens to patients still waiting at closing. My clinic uses synthetic inputs and keeps the last team on duty until the queues clear. A rota that works on paper could still need overtime.

[Clinic assumptions](../configs/clinic.yaml) · [All schedules](../results/comparison.csv) · [Daily pairs](../results/days.csv) · [Data to check](../docs/data.md)

---

<!-- PATIENT FLOW    /    ONE VISIT -->

## When did this patient actually wait?

> Patient 19 saw the doctor twice. The second consultation took over 17 minutes. The wait for it was zero.

I used day seed 12 with fixed cover. This patient arrived just after 09:00. The clock in the event log starts at 08:00, so 60.62 means 60.62 minutes after opening. Each row below is one request for a member of staff.

| Stage | Joined | Care began | Care ended | Wait |
| --- | ---: | ---: | ---: | ---: |
| Registration | 60.62 | 62.53 | 66.98 | 1.91 |
| Triage | 66.98 | 74.44 | 76.64 | 7.47 |
| Consultation | 76.64 | 81.23 | 109.51 | 4.59 |
| **Further assessment** | 109.51 | 120.36 | 132.64 | 10.85 |
| Return to doctor | 132.64 | 132.64 | 149.82 | 0.00 |

*Times in minutes. I subtracted unrounded timestamps before rounding the waits. The identifier is local to this simulated day.*

### Where did the 89 minutes go?

The visit lasted 149.82 − 60.62, or about 89.20 minutes. The five waits add up to roughly 24.82 minutes. Staff spent the remaining 64.37 minutes with this patient. The longest wait was for further assessment, which shares the nursing queue with triage.

```python
trace = sorted((e for e in events if e["patient"] == 19),
               key=lambda e: e["visit"])
wait = sum(e["start"] - e["joined"] for e in trace)
```

In SimPy the patient joins the next queue as soon as the previous service ends. A nurse becoming free can therefore change when a patient reaches the doctor. The model draws the care path before any schedule runs, so that change in timing leaves the patient’s care needs alone.

### What would an actual clinic record?

I’d ask the nurse what the timestamp at the end of triage means. Was the patient ready to see a doctor then, or was that when somebody updated the record? If the only times I have are registration and departure, I can measure the whole visit. I can’t tell how much of it was spent waiting.

[Event log fields](../docs/data.md) · [Simulation code](../src/hospital_sim/model.py) · [One-day notebook](../notebooks/one_clinic_day.ipynb) · [Dashboard](../dashboard/app.py)

---

<!-- INPUTS    /    ARRIVALS AND ROUTES -->

## How many consultations do 160 arrivals need?

> The five doctors have 50 scheduled hours between them. I get very different estimates of how busy they’ll be depending on whether I count return visits.

The clinic opens empty. Within each hour I generate a Poisson arrival process. At 10:00, for instance, the rate is 24 per hour. The mean gap is 60/24, or 2.5 minutes. I draw each gap as −60 log(1 − U) / 24 with U uniform on [0, 1). At the hour boundary I restart with the new rate.

| Time of day | 08–10 | 10–12 | 12–14 | 14–16 | 16–18 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Expected per hour | 18 | 24 | 10 | 16 | 12 |
| Over both hours | 36 | 48 | 20 | 32 | 24 |

### Which patients come back?

After a consultation, 65% leave, 10% request admission and 25% need assessment. After assessment, 80% return to the doctor, 10% request admission and 10% leave. An admission request ends the outpatient path. There’s no ward or bed queue here.

A patient starting a consultation has a 0.25 × 0.80 = 0.20 chance of returning for another one. Summing 1 + 0.20 + 0.20² and so on gives 1.25 consultations per arrival. The same calculation in matrix form gives the expected assessments too.

```text
Q = [[0, 0.25], [0.80, 0]]       # consultation, assessment
first row of inverse(I - Q)      = [1.25, 0.3125]
admission probability            = 0.10 * (1.25 + 0.3125) = 0.15625
```

### Turning visits into staff time

For 160 expected arrivals, that’s 200 consultations and 50 assessments. At 14 minutes per consultation, doctors face 2,800 minutes of work, about 93% of their scheduled capacity. Counting only the first visit would give 2,240 minutes, or 75%.

Nurses spend an expected 160 × 7 + 50 × 9 = 1,570 minutes on triage and assessment. Registration takes four minutes on average. I draw service times from gamma distributions with shape 4 and scale equal to the stage mean divided by four. Those inputs are assumptions. The model measures actual use during opening hours separately.

[Arrival rates and routes](../configs/clinic.yaml) · [Expected visits](../src/hospital_sim/model.py) · [Queue tests](../tests/test_clinic.py)

---

<!-- SCHEDULING    /    FIVE BLOCKS -->

## Which hours did I move?

> At 10:00 I can put seven doctors on duty. With a fixed budget of 50 hours, I have to say where those extra four doctor hours come from.

| Staff on duty | 08–10 | 10–12 | 12–14 | 14–16 | 16–18 | Hours |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Fixed doctors | 5 | 5 | 5 | 5 | 5 | 50 |
| Doctor target | 4.22 | 7.03 | 4.22 | 4.53 | 5.00 | 50 |
| **Planned doctors** | 4 | 7 | 4 | 5 | 5 | 50 |
| Fixed nurses | 3 | 3 | 3 | 3 | 3 | 30 |
| Nurse target | 3.04 | 4.39 | 2.14 | 2.89 | 2.55 | 30 |
| **Planned nurses** | 3 | 4 | 2 | 3 | 3 | 30 |

*The target rows show fractional cover before integer allocation. Two registration staff stay throughout. Moving doctors alone keeps the fixed nurse row.*

### Why the targets differ

The arrival peak comes before some of the work it creates. I move 50% of the expected doctor workload and 20% of the nursing workload one hour later, retaining any overflow in the last hour. These fractions approximate the delay through earlier stages.

For doctors, the first two hours now carry 9 + 18 = 27 arrival equivalents. Their share of the day is 27/160. Allocating that share of 25 two-hour doctor blocks gives 4.21875. Multiplying every hour by the same expected minutes per patient cancels when I take shares.

### What the integer programme solves

For each role, n is the original headcount, p is the vector of workload shares and x is integer cover in each two-hour block. I use an auxiliary variable for each absolute gap.

```text
Minimise  sum(abs(x[i] - 5*n*p[i]))   over the five blocks
Keep      sum(x) = 5*n    and    max(1, n-2) <= x[i] <= n+2
```

SciPy fits cover to expected work. I then pass those headcounts to SimPy to measure waiting. A small scheduling error can still leave a long queue, and the solver has no information about individual contracts or breaks. I’d treat the result as a plan to test.

[Allocation code](../src/hospital_sim/staffing.py) · [Model notes](../docs/model.md) · [Staff-hour tests](../tests/test_clinic.py)

---

<!-- RESULTS    /    THE WHOLE VISIT -->

## Where did the twelve minutes go?

> An extra nurse brought the wait for nursing care down to about two minutes. Patients then spent nearly 21 minutes waiting for doctors.

![Minutes waiting for registration, nursing care and doctors under six schedules.](figures/queue_minutes.png)

*Minutes per patient. The label at the end of each bar includes registration and every return to a queue. The chart groups the two reallocations and the three additions around the same reference.*

### What I’d miss by looking at one queue

For the extra nurse, the change in nursing wait was 2.03 − 14.42 = −12.39 minutes. Doctor wait moved from 13.30 to 20.94. Adding those two changes gives the overall reduction of about 4.75 minutes. It’s possible to clear one queue faster and deliver patients to a busy queue sooner.

The doctor-only reallocation had a different pattern. The nursing wait rose by 0.79 minutes and the doctor wait rose by 0.52. Both changes are visible in the data. Pinning down why would take queue lengths and available cover by time of day.

| Schedule | Hours | Mean wait | Change | Daily P90 |
| --- | ---: | ---: | ---: | ---: |
| Fixed | 100 | 29.18 | 0.00 | 61.05 |
| One doctor moved from noon | 100 | 30.34 | +1.16 | 64.84 |
| Move doctors | 100 | 30.49 | +1.31 | 64.03 |
| **Move both teams** | 100 | 22.47 | −6.71 | 48.18 |
| Extra nurse | 110 | 24.43 | −4.75 | 55.00 |
| Extra doctor | 110 | 19.11 | −10.07 | 43.00 |
| Both extra | 120 | 9.27 | −19.91 | 25.26 |

*The simple rule moves one doctor from 12:00–14:00 to 10:00–12:00. The last three rows add cover for ten hours per person. Changes use unrounded means.*

[Schedule definitions](../src/hospital_sim/staffing.py) · [Role waits and P90](../results/comparison.csv) · [Measurement code](../src/hospital_sim/model.py)

---

<!-- UNCERTAINTY    /    100 PAIRED DAYS -->

## Would I see the saving on any given day?

> Seed 17 and seed 96 brought in almost the same number of people. Moving both teams saved nearly 18 minutes on one day and cost almost ten on the other.

| Day seed | Arrivals | Fixed wait | Joint plan | Difference |
| --- | ---: | ---: | ---: | ---: |
| 17 | 154 | 39.46 | 21.48 | −17.98 |
| 12 | 167 | 33.82 | 23.06 | −10.76 |
| 96 | 156 | 8.14 | 17.68 | +9.55 |

![One bar per day, sorted from the largest reduction to the largest increase in waiting.](figures/paired_days.png)

*Joint plan minus fixed cover, in minutes. Horizontal positions rank the differences. Seeds 17 and 96 mark the two ends. Sorting here discards calendar order.*

### Why the comparison is paired

The 100 baseline days contained 15,801 arrivals. I generate each day once, with separate random streams for the clock and care. The seven schedules replay the same paths, service times and priorities. Ten per cent of patients get priority in the doctor queue at random. They can move ahead of waiting patients without interrupting ongoing care.

I average each patient’s total wait within a day. Then I subtract that same day’s fixed mean from its joint mean. Each of the 100 differences has equal weight, so a busy day contributes as much as a quiet one.

```text
Mean difference = -6.7077 min       SD of differences = 5.7579
Standard error  = 5.7579 / sqrt(100)                  = 0.5758
95% t interval  = -6.7077 +/- 1.9842 * 0.5758         = [-7.85, -5.57]
```

This interval describes the mean difference over simulated days with these inputs. A new day can easily fall outside it. I haven’t adjusted the intervals for comparing several schedules or included uncertainty about the arrival rates.

[Daily records](../results/days.csv) · [Pairing and intervals](../src/hospital_sim/experiment.py) · [Input assumptions](../docs/model.md)

---

<!-- SENSITIVITY    /    DEMAND AND SERVICE TIME -->

## What happens after 18:00?

> At 30% higher demand, the joint plan saves more minutes per patient than it did at baseline. Its last patient still leaves nearly three hours after closing.

| Arrival rate | Fixed wait | Joint wait | Saving | Last exit after 18:00 |
| --- | ---: | ---: | ---: | ---: |
| Baseline | 29.18 | 22.47 | 6.71 | 55 min |
| +10% | 47.76 | 39.19 | 8.57 | 78 min |
| +20% | 71.28 | 61.03 | 10.25 | 116 min |
| **+30%** | 96.63 | 85.98 | 10.65 | 165 min |

*The last column is elapsed time under the joint plan. Each row averages 100 days. I multiplied every hourly rate by the same factor and held the two schedules fixed.*

### What counts as an hour of work?

At the end of a block, staff finish care already in progress before capacity falls. At 18:00 new arrivals stop and the final team clears the queues. Several staff can work at once, so 165 elapsed minutes after closing can contain far more than 165 minutes of labour.

In the highest-demand row I recorded about 992 staff minutes after closing under the joint plan, roughly 16.5 hours of service. At baseline the same measure was 194 minutes. I can compare scheduled hours across rotas. Estimating wage costs would also require the actual shift rules.

### Which assumptions change the size of the saving?

| One input changed | Fixed | Joint | Saving | 95% interval for saving |
| --- | ---: | ---: | ---: | ---: |
| Consultation 12 min | 20.01 | 16.15 | 3.86 | 2.89 to 4.83 |
| Consultation 16 min | 52.75 | 42.76 | 10.00 | 8.98 to 11.01 |
| Assessment chance 15% | 17.66 | 12.88 | 4.78 | 3.94 to 5.63 |
| Assessment chance 35% | 51.91 | 44.07 | 7.84 | 6.75 to 8.93 |

I changed one input at a time, starting each comparison from the original schedules. The direction held across these checks. If I could measure one more thing, I’d start with consultation times by visit type. Moving their mean from 12 to 16 minutes changed the fixed wait by over half an hour.

[Demand results](../results/comparison.csv) · [Input checks](../results/sensitivity.csv) · [Sensitivity code](../src/hospital_sim/sensitivity.py) · [Closing rules](../docs/data.md)

---

<!-- FORECASTS    /    A SEPARATE CALENDAR -->

## Did a better forecast shorten the wait?

> On day 84 the Poisson model missed by 2.60 arrivals per hour on average. Using last week missed by 5.70. Patients waited nearly 16 minutes longer with the more accurate forecast.

I generated another 112 days with a repeating weekly demand pattern. I scored days 84 to 111, refitting every seven days. Predictions use the hour, weekday, count seven days ago and recent seven-day hourly mean. Every forecast passes through the same allocation rule.

| Forecast | MAE | RMSE | Mean wait | Work after close |
| --- | ---: | ---: | ---: | ---: |
| Same hour last week | 4.36 | 5.33 | 25.96 | 286 min |
| Last seven days | 3.44 | 4.35 | 25.62 | 274 min |
| Random forest | 3.18 | 3.99 | 25.60 | 282 min |
| **Poisson regression** | 3.06 | 3.92 | 25.41 | 255 min |

*MAE and RMSE summarise hourly count errors over 280 hours. Waiting and after-hours work are daily averages. The synthetic Poisson arrivals favour the regression’s assumptions.*

![Changes from last week to Poisson regression on each test day.](figures/forecast_wait.png)

*Poisson minus last week. Left of zero means smaller forecast errors. Above zero means more waiting. Five days met both conditions, shown in orange.*

### Where the forecast meets the rota

Poisson had lower hourly mean absolute error on 24 of 28 days. It gave a shorter wait on 19 days, with three ties at the saved precision. Across the four weeks, the mean wait fell by 0.55 minutes. I’d want more weeks before choosing a method on that difference.

If every hourly count doubled, the shares would stay the same. Rounding to whole staff can also turn different forecasts into identical rotas. I’d score both the arrivals and the resulting queues.

[Forecast code](../src/hospital_sim/forecast.py) · [Four weeks of results](../results/forecast_days.csv) · [Allocation rule](../src/hospital_sim/staffing.py)

---

<!-- REPRODUCTION    /    TWO TIED ROTAS -->

## Can I get the same answer twice?

> Two plans for day 90 put exactly the same number of doctors on duty before noon. Swapping the cover in the next two blocks changed the mean wait by 2.76 minutes.

Using the seven-day mean forecast, the targets at 12:00 and 14:00 were both 4.501 doctors. With nine places to split, either block could take the fifth doctor. The absolute gaps summed to 1.6915 for both choices.

| SciPy in the rerun | Doctor cover, 08:00 to 18:00 | Hourly MAE | Mean wait |
| --- | ---: | ---: | ---: |
| 1.17.0 | 4, 7, 5, 4, 5 | 2.31 | 9.54 |
| **1.18.1** | 4, 7, 4, 5, 5 | 2.31 | 6.77 |

*Each number in the rota covers two hours. Both runs used 3, 4, 2, 3, 3 nurses. The published table matches the second run. Ties can resolve differently across environments.*

The other changed row was day 103 using last week’s counts. The tied allocations moved one doctor between the first and last blocks. Across 28 days, the two affected methods’ average waits changed by at most 0.10 minutes. The main 100-day schedules and comparisons reproduced in both environments.

### How to check the saved results

Run from a fresh checkout with Python 3.12. The experiment commands replace local result files. I’d keep the committed tables for comparison. For the single-day example select seed 12 and 100% demand in the dashboard.

```bash
python -m pip install -e ".[dev,app]" scipy==1.18.1
python -m pytest -q
python -m hospital_sim.validation
python -m hospital_sim.experiment
python -m hospital_sim.sensitivity
python -m hospital_sim.forecast
python -m streamlit run dashboard/app.py
```

### One queue with a known answer

With one server, exponential gaps averaging two minutes and exponential service averaging one minute, the theoretical queue wait is one minute. After discarding the first 4,000 of 40,000 visits, I got 1.0074. For an actual clinic I’d fit the inputs on earlier weeks and compare hourly queues and closing times on later weeks before testing a rota.

[Validation code](../src/hospital_sim/validation.py) · [Tests](../tests/test_clinic.py) · [Forecast days](../results/forecast_days.csv) · [Clinic data checks](../docs/data.md)
