# Can a clinic shorten the queue with the same staff hours?

What happens if two more doctors start seeing patients at 10 am, but the number of nurses stays the same?

In this synthetic clinic, moving doctor hours towards the morning peak **added 1.31 minutes** to the average wait. Moving nursing hours as well **saved 6.71 minutes** against the same fixed schedule. I kept the patients and their care needs identical within each comparison.

[One-page brief](reports/operational_brief.pdf) · [Nine-page report](reports/technical_report.pdf) · [Read on GitHub](reports/technical_report.md) · [Model and assumptions](docs/model.md) · [Reproduce one day](notebooks/one_clinic_day.ipynb)

![Mean changes in waiting time for three schedules with equal hours. Only moving both teams reduced the wait.](results/wait_change.svg)

Each line shows a 95% confidence interval across 100 paired simulated days. Negative values mean less time in queues. The comparison holds scheduled hours fixed. Actual work can extend past closing.

## Where did the waiting time go?

I added up every queue a patient joined, including any return to the doctor. An extra nurse cut the nursing wait by about 12 minutes. Patients then spent nearly eight minutes longer waiting for doctors. Counting just the first improvement would miss most of that trade-off.

| Schedule | Scheduled hours | Nursing wait | Doctor wait | Total wait | Daily P90 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fixed cover | 100 | 14.42 | 13.30 | 29.18 | 61.05 |
| Simple peak rule | 100 | 14.75 | 14.13 | 30.34 | 64.84 |
| Move doctors only | 100 | 15.21 | 13.82 | 30.49 | 64.03 |
| Move both teams | 100 | 11.56 | 9.46 | 22.47 | 48.18 |
| Add a nurse | 110 | 2.03 | 20.94 | 24.43 | 55.00 |
| Add a doctor | 110 | 15.76 | 1.90 | 19.11 | 43.00 |
| Add one of each | 120 | 2.38 | 5.43 | 9.27 | 25.26 |

Times are in minutes. The total includes registration. P90 is the average of the daily 90th percentiles. [See all comparisons](results/comparison.csv), including higher arrival rates.

## Check the comparison

Use Python 3.12 in a fresh environment. Run these commands from the repository root.

```bash
python -m pip install -e ".[dev,app]"
python -m pytest -q
python -m hospital_sim.validation
streamlit run dashboard/app.py
```

Try changing the day seed before adjusting demand. A single day can give a different answer from the average. The dashboard keeps the saved study separate from the day you select.

To regenerate the tables, chart and reports, run the following in order with the original [clinic settings](configs/clinic.yaml).

```bash
python -m hospital_sim.experiment
python -m hospital_sim.sensitivity
python -m hospital_sim.forecast
python scripts/reports.py
```

The last command redraws the SVG and typesets the [manuscript](reports/technical_report.md) and its [saved figures](reports/figures) using Matplotlib’s bundled fonts by default. The first page doubles as the brief. If you change the inputs, check the text and figures against the new tables.

If the forecast waits differ, check the schedules as well. On days 90 and 103 I found different schedules with the same objective value across two software environments. The report works through day 90.

For a quick code walkthrough, follow [patient generation and queues](src/hospital_sim/model.py), [staff allocation](src/hospital_sim/staffing.py) and [paired comparisons](src/hospital_sim/experiment.py).

## What is still open?

All inputs are illustrative. No hospital records were used. The model stops at discharge or an admission request. It allocates cover in two-hour blocks and does not assign named staff to shifts. Before drawing conclusions about a clinic, I would check its appointment patterns, staffing records and queue timestamps against the [data requirements](docs/data.md).
