# What would I need from a clinic?

A daily attendance total can help check demand. It cannot tell me whether someone spent 20 minutes waiting for a nurse or seeing one. For that distinction I would need the time a patient joined each queue as well as the start and end of care.

## Synthetic records

The dashboard event log uses minutes from 08:00. Each patient index restarts at zero every day. Visit order also starts at zero. The outcome is attached retrospectively and must stay out of forecasting features.

| Field | Meaning |
| --- | --- |
| patient, visit | Within-day patient and ordered service identifiers |
| stage, role | Task and shared staff pool |
| joined, start, end | Queue entry, service start and completion |
| priority | 0 for priority, 1 for routine |
| outcome | Admission request or discharge |

## Reading the outputs

- Each row in days.csv represents one demand multiplier, seed and policy. The comparison table averages days equally. Change, low and high are paired estimates in minutes relative to fixed cover.
- Mean, median and p90 refer to total queue time per patient within a day. Role waits include zero waits. Registration, nursing and doctor waits sum to the mean.
- Load divides busy minutes before 18:00 by scheduled minutes for the role. Minutes after close measure elapsed time until the final departure. After-hours work adds up service minutes after 18:00 across all staff. These can differ substantially.
- Forecast-day MAE and MSE average ten hourly errors each day. Take the square root after averaging MSE across days for overall RMSE.

## Before fitting real inputs

Use approved, de-identified records outside version control. Link events by encounter, preserve repeat visits and check timestamps for duplicates, missing stages, impossible ordering and overnight stays. Separate appointments, walk-ins, cancellations and patients who leave early. Match staffing intervals to available cover after breaks.

Estimate arrival patterns and service distributions on earlier dates. Check hourly dispersion, route probabilities and the right tail of service times. Compare simulated hourly queues, waits and closing times with later dates held out from fitting. Document missingness and discrepancies before testing new schedules.
