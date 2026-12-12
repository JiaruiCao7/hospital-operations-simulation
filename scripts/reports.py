"""Build both reports from the saved simulation summaries."""

from pathlib import Path
from textwrap import wrap
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import pandas as pd

out = Path("reports")
out.mkdir(exist_ok=True)
data = pd.read_csv("results/comparison.csv")
base = data[data.demand == 1].set_index("policy")
fixed = base.loc["Fixed"]
joint = base.loc["Move both"]
doc = base.loc["Move doctors"]
extra = base.loc["Extra nurse"]
ink = "#163047"
teal = "#00756e"
rust = "#ac4e2a"
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "text.color": ink,
        "svg.fonttype": "none",
        "svg.hashsalt": "clinic",
    }
)


def chart(ax):
    subset = base.loc[["Peak rule", "Move doctors", "Move both"]]
    for i, (name, row) in enumerate(subset.iterrows()):
        colour = teal if row.change < 0 else rust
        ax.plot([row.low, row.high], [i, i], lw=3, color=colour)
        ax.scatter(row.change, i, s=55, color=colour, zorder=3)
        ax.text(3, i, f"{row.change:+.2f}", va="center", weight="bold", color=colour)
    ax.axvline(0, color="#98a6ae", lw=1)
    ax.set(
        yticks=range(3),
        yticklabels=["Simple peak rule", "Move doctors only", "Move both teams"],
        xlim=(-9, 5),
        ylim=(-0.55, 2.55),
        xticks=range(-8, 4, 2),
    )
    ax.set_xlabel("Change in mean waiting time from fixed cover (minutes)", color=ink)
    ax.tick_params(length=0, pad=7, colors=ink)
    ax.spines[:].set_visible(False)
    ax.grid(axis="x", color="#e5ebee")
    ax.set_axisbelow(True)


def page(tag, title, number):
    fig = plt.figure(figsize=(8.27, 11.69))
    fig.text(
        0.08,
        0.938,
        "OUTPATIENT CARE     /     " + tag,
        size=10,
        color=teal,
        weight="bold",
    )
    fig.text(0.08, 0.88, title, size=21, weight="bold")
    fig.text(
        0.08, 0.045, "HOSPITAL OPERATIONS     /     SYNTHETIC DATA", size=9, color=teal
    )
    fig.text(0.88, 0.045, number, size=9)
    return fig


def section(fig, y, title, body):
    fig.text(0.08, y, title, size=13, weight="bold", color=teal)
    lines = wrap(body, 84)
    fig.text(0.08, y - 0.016, "\n".join(lines), va="top", size=10.8, linespacing=1.45)
    return y - 0.058 - len(lines) * 0.022


fig, ax = plt.subplots(figsize=(8, 2.5), layout="constrained")
chart(ax)
fig.savefig("results/wait_change.svg", metadata={"Date": None})
plt.close(fig)


def first(tag):
    fig = page(tag, "Can the same hours shorten the queue?", "01")
    section(
        fig,
        0.824,
        "What changed when both teams moved",
        f"I kept the same 50 doctor hours, 30 nursing hours and 20 registration hours. Across 100 simulated days, moving both clinical teams towards the morning peak cut the mean wait from {fixed.mean_wait:.2f} to {joint.mean_wait:.2f} minutes. Moving doctors alone added {doc.change:.2f} minutes.",
    )
    chart(fig.add_axes([0.30, 0.505, 0.61, 0.156]))
    fig.text(
        0.08,
        0.43,
        "Dots show paired mean changes. Lines give 95% confidence intervals.",
        size=9,
    )
    section(
        fig,
        0.38,
        "Where did the time go?",
        f"With an extra nurse all day, time waiting for nursing care fell from {fixed.nurse_wait:.2f} to {extra.nurse_wait:.2f} minutes. The same patients then waited {extra.doctor_wait:.2f} minutes for doctors, up from {fixed.doctor_wait:.2f}. Looking at the nursing queue alone would overstate what patients gained.",
    )
    section(
        fig,
        0.21,
        "What I would check before changing a rota",
        f"At 30% higher demand, patients still waited {data.iloc[-1].mean_wait:.1f} minutes on average with both teams moved. I would check actual arrival times, breaks and handovers before trying these hours in a clinic. The model counts scheduled cover separately from work after closing.",
    )
    return fig


with PdfPages(out / "operational_brief.pdf") as pdf:
    pdf.savefig(first("OPERATIONS BRIEF"))
with PdfPages(out / "technical_report.pdf") as pdf:
    pdf.savefig(first("TECHNICAL REPORT"))
    fig = page("METHODS", "How I compared the schedules", "02")
    y = section(
        fig,
        0.82,
        "One set of patients per day",
        "Each day starts empty at 08:00. Hourly Poisson rates range from 10 to 24. I drew service times from gamma distributions with shape 4 and means of 4, 7, 14 and 9 minutes for registration, triage, consultation and assessment. Each schedule gets the same arrivals, priorities, service durations and routes within a day.",
    )
    y = section(
        fig,
        y,
        "How repeat visits enter the queue",
        "After a consultation, 25% go for assessment, 10% request admission and 65% leave. After assessment, 80% return to a doctor and the rest split equally between the two exits. This gives 1.25 consultations per arrival on average. One in ten arrivals has priority in the doctor queue. Care already under way continues.",
    )
    y = section(
        fig,
        y,
        "What the solver minimises",
        "For each clinical team, I split the day into five two-hour blocks. The integer programme minimises the sum of absolute gaps between planned cover and each block’s share of expected work. Each block may move by up to two staff per role. I then measured the queues those decisions produced.",
    )
    y = section(
        fig,
        y,
        "What counts as waiting",
        f"I added every queue interval for each patient, including repeat visits, and averaged within each day. Each day has equal weight. The mean paired difference was {joint.change:.2f} minutes with a 95% t interval of {joint.low:.2f} to {joint.high:.2f}. It describes sampling variation across simulated days under these assumptions.",
    )
    print("Methods remaining", y)
    pdf.savefig(fig)
    fig = page("CHECKS", "How much depends on the inputs?", "03")
    sensitivity = pd.read_csv("results/sensitivity.csv")
    forecast = pd.read_csv("results/forecast_days.csv").groupby("model").mean()
    y = section(
        fig,
        0.82,
        "A queue with a known answer",
        "For a single server with exponential interarrival and service times averaging two minutes and one minute respectively, the theoretical queue wait is one minute. A run with 40,000 arrivals gave 1.0074 minutes after discarding the first 4,000. This checks the queue in a simple setting. Calibration still needs clinic records.",
    )
    y = section(
        fig,
        y,
        "Changing one assumption at a time",
        f"With consultation means of 12 and 16 minutes, the joint plan saved {-sensitivity.change.iloc[0]:.2f} and {-sensitivity.change.iloc[1]:.2f} minutes respectively. With assessment probabilities of 15% and 35%, the savings were {-sensitivity.change.iloc[2]:.2f} and {-sensitivity.change.iloc[3]:.2f} minutes. I held the schedules fixed in all four comparisons.",
    )
    a, b = forecast.loc["Last week"], forecast.loc["Poisson"]
    y = section(
        fig,
        y,
        "Does a better forecast give a shorter queue?",
        f"On a separate 112-day synthetic calendar, I scored the final 28 days with weekly refits. Poisson regression reduced hourly mean absolute error from {a.mae:.2f} to {b.mae:.2f} arrivals compared with using the same hour last week. The resulting schedules differed by only {a.wait - b.wait:.2f} minutes in average wait. Four weeks give limited evidence for choosing a forecasting method.",
    )
    y = section(
        fig,
        y,
        "Where this model stops",
        "Every arrival stays until the pathway ends. The final team clears the remaining queue after 18:00. An admission request ends the outpatient visit, so the model cannot estimate bed availability. Scheduled hours also leave out breaks, individual contracts and the cost of extending a shift.",
    )
    print("Checks remaining", y)
    pdf.savefig(fig)
