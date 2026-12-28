"""Render analysis 07's note from its outputs."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
TAB, FIG = HERE / "out/tab", "out/fig"


def main() -> None:
    s = json.loads((TAB / "summary.json").read_text())
    t = pd.read_csv(TAB / "by_state.csv")
    dec = pd.read_csv(TAB / "decisive_names.csv")
    lo, hi = s["coverage_share_range"]
    best, worst = s["best"], s["worst"]
    # By coverage, not by result: the two orderings are different, and using
    # the result's endpoints here produced "Haryana at 4% against Assam at 4%".
    thinnest = t.loc[t["covered_share"].idxmin()]
    thickest = t.loc[t["covered_share"].idxmax()]
    by_state = t.set_index("state")
    punjab, assam, kerala = (by_state.loc[k] for k in ("punjab", "assam", "kerala"))

    rows = "\n".join(
        f"| {r.state} | {r.removed:.0f} | {r.ranks_dalit_higher:.2f} | "
        f"{r.removed_top25:.0f} | {r.covered_share:.0f}% | {r.names:,} |"
        for r in t.itertuples()
    )
    by_rank = t.set_index("state")["ranks_dalit_higher"]
    rolls = s.get("roll_concentration", {})
    compared = s.get("instate_comparison", {})
    pun = rolls.get("punjab")
    pun_top = (
        ", ".join(
            f"`{c['surname']}` {100 * c['share']:.0f}%" for c in pun["commonest"][:3]
        )
        if pun
        else ""
    )
    pun_two = (
        f"{100 * sum(c['share'] for c in pun['commonest'][:2]):.0f}" if pun else "0"
    )
    splits = s.get("dominant_names", {})
    singh = pd.DataFrame(s.get("singh_across_states", []))
    singh_rows = "\n".join(
        f"| {r.state} | {100 * r.share_of_state:.0f}% | {r.p_sc:.2f} | "
        f"{r.state_base:.2f} | {r.distance_from_base:+.2f} |"
        for r in singh.sort_values("share_of_state").itertuples()
    )
    delta_rows = "\n".join(
        f"| {k} | {', '.join(v['dominant'][:3])} | "
        f"{100 * v['pairs_touching_a_dominant_name']:.0f}% | "
        f"{v['ranks_all_names']:.2f} | {v['ranks_without_dominant']:.2f} | "
        f"{v['delta']:+.2f} |"
        for k, v in sorted(splits.items(), key=lambda kv: -kv[1]["delta"])
    )
    cross = "\n".join(
        f"| {k} | {v['names_for_half_instate']} | {v['names_for_half_roll']} | "
        f"{100 * v['top10_share_instate']:.0f}% | {100 * v['top10_share_roll']:.0f}% |"
        for k, v in compared.items()
    )
    kerala_rank = f"{by_rank.get('kerala', float('nan')):.2f}"
    maharashtra_rank = f"{by_rank.get('maharashtra', float('nan')):.2f}"
    punjab_rank = f"{by_rank.get('punjab', float('nan')):.2f}"
    haryana_rank = f"{by_rank.get('haryana', float('nan')):.2f}"
    kerala_share = f"{t.set_index('state').loc['kerala', 'sc_share_of_extract']:.0f}"

    def names_for(state: str) -> str:
        d = dec[dec.state == state]
        if d.empty:
            return "none"
        return ", ".join(
            f"`{r.last_name}` ({r.share_of_extract:.1f}% of them, {r.p_sc:.0%} Dalit)"
            for r in d.itertuples()
        )

    md = f"""# Where a surname works, and where it does not

Analyses 01 and 05 give one national number and split it by caste. Neither says
*where* in India a name works, and the spread across states is much wider than
the national figure suggests. The same guess closes **{best['removed']:.0f}% of
the gap in {best['state'].title()}** and **{worst['removed']:.0f}% in
{worst['state'].title()}**.

This is a description, not an explanation. An earlier version of this analysis
tried to explain the spread by how concentrated a state's names are. That does
not hold: concentration measured on the electoral roll correlates with the
result at +0.02, and measured inside the extract itself at -0.27. The spread is
real and worth showing; the reason for it is not established here.

## Read the coverage column first

Every number below describes the surnames that cleared outkast's 100-record
disclosure floor in that state, not the state. Those surnames cover between
**{lo:.0f}% and {hi:.0f}%** of a state's Census 2011 population, a factor of
six: {thinnest['state'].title()} at {thinnest['covered_share']:.0f}% against
{thickest['state'].title()} at {thickest['covered_share']:.0f}%. Coverage does
not track the result -- Assam closes the largest gap on 4% of its people and
Odisha closes half of one on 19% -- so it is a caution about reading levels,
not a correction to apply.

| state | gap closed (%) | ranks Dalit higher | top 25 names only | covers | names |
|---|---|---|---|---|---|
{rows}

![How much of the gap a surname closes, by state]({FIG}/where_it_works.png)

## Two measures, and where they disagree

The gap-closed column is accuracy against the largest category, so a state's
composition moves it as much as its surnames do. The next column is not: take
one Dalit and one non-Dalit from the state at random, rank the pair by what
their surnames say, and it is how often the Dalit ranks higher. A surname
carrying nothing gives 0.50.

The two agree on the ordering broadly and part company at the bottom, which is
where the conclusion lived. Kerala closes under 1% of the gap and ranks at
{kerala_rank}, about level with Maharashtra at {maharashtra_rank}. Kerala's
surnames separate Dalit from non-Dalit perfectly respectably; they seldom change
the answer because only {kerala_share}% of its extract is Scheduled Caste, so
raising the odds still rarely crosses a half.

Punjab and Haryana are different. At {punjab_rank} and {haryana_rank} against a
floor of 0.50, those are states whose surnames genuinely carry little about
caste. Grouping them with
Kerala, as the gap-closed column alone does, puts two unlike things together.

![Deciding badly is not the same as carrying nothing]({FIG}/discriminates.png)

## Why Punjab's surnames carry so little

Punjab ranks {by_rank.get('punjab', float('nan')):.2f}, the lowest of the
fifteen and barely above the 0.50 a surname carrying nothing would give. Its
three commonest surnames on the electoral roll are

{pun_top}

and the first two cover **{pun_two}% of the state**, nearer 71% once `kanr`,
which is `kaur` misspelled, is counted with `kaur`.

The obvious reading is that concentration is the cause, and it is not, or not on
its own. Bihar's three commonest names touch 78% of its pairs and Bihar ranks
0.96. Assam is more concentrated than Punjab by that measure and ranks 0.96. A
state can have very few names and very informative ones.

What separates them is whether the dominant names sit where the state sits.

| state | its dominant names | pairs touching one | all names | without them | change |
|---|---|---|---|---|---|
{delta_rows}

A positive change means the dominant names were dead weight and the guess
improves once they are gone. A negative one means they were carrying the signal.
Kerala's `nair` and `pillai` are 0.00 and 0.00 Dalit against a state base of
0.08, so they identify a great deal and removing them makes the guess worse.
Punjab's `singh` does not.

## One name, doing opposite work

The mechanism is clearest in a single surname, and needs no index at all.

| state | singh's share of the state | singh's Dalit share | the state's | difference |
|---|---|---|---|---|
{singh_rows}

In Bihar, `singh` is carried by 9% of the extract and almost none of them are
Dalit, against a state that is 18% Dalit. Knowing someone there is called Singh
tells you a great deal. In Punjab it is carried by 73% and its Dalit share is
0.38 against a state of 0.38. Knowing someone there is called Singh tells you
what you already knew.

Across these states the correlation between how much of a state a name covers
and how far its composition sits from the state's is
{s.get('singh_share_vs_distance', float('nan')):.2f}. **A name that spreads to
everyone stops distinguishing anyone**, and that is a process rather than a
measurement problem: Singh and Kaur were adopted across castes, and the caste
information a surname once carried went with the adoption. Haryana, at 47% and
a difference of -0.03, sits where that account predicts.

The correlation is moderate and the table shows why: Uttarakhand carries `singh`
on 41% of its extract and it still sits 0.13 from the state, which the account
does not explain. Ten states is also few enough that one such case moves the
number appreciably. The two ends are the solid part of this, and the middle is
not.

What this is not is an identified mediation. Nothing here is randomised and no
counterfactual is estimated. It describes where the pairs sit, and the residual
is real: Punjab's other names reach only
{splits.get('punjab', {}).get('ranks_without_dominant', float('nan')):.2f}
against Bihar's
{splits.get('bihar', {}).get('ranks_without_dominant', float('nan')):.2f}, and
Punjab retains 28 non-dominant names against Bihar's 547 because the disclosure
floor keeps 29 Punjabi surnames covering 9% of the state.

![What removing a state's commonest names does]({FIG}/dominant_names.png)

## Two sources, and where they stop agreeing

Every concentration figure in analysis 03 comes from instate. These come from
upnaam's resolved rolls, a different collection through a different pipeline, so
for the first time a number here can be checked against a second source.

| state | names for half, instate | roll | top ten, instate | roll |
|---|---|---|---|---|
{cross}

Bihar and Punjab agree closely. Rajasthan does not, and the reason is known: the
resolver abstains on two thirds of that state, so the roll's distribution
describes a selected third rather than Rajasthan. The disagreement is the check
working. Maharashtra cannot be compared at all, because analysis 04 found it
writes the surname first and analysis 03 withdrew it.

## The obvious objection, tested

The floor keeps a state's *commonest* names, and this repo's own finding is that
common names are the uninformative ones. So a state that retains few names might
look uninformative purely by construction, and Punjab retains 29 against Tamil
Nadu's 715.

Cutting every state to its 25 commonest names holds that constant. The ordering
survives (rank correlation
{s['top25_control']['spearman_with_full']:.2f}): Assam and Bihar stay near the
top, Punjab, Haryana, Kerala and Uttar Pradesh at the bottom. That is the second
column above, and the open circles in the figure.

## What carries a state is one or two big names

Not a count of them. Punjab has five majority-Dalit surnames among its 25
commonest and closes {punjab['removed']:.0f}% of the gap; Assam has two and
closes {assam['removed']:.0f}%.
The difference is that one of Assam's is `das`.

| state | its decisive surnames |
|---|---|
| Assam | {names_for('assam')} |
| Bihar | {names_for('bihar')} |
| Punjab | {names_for('punjab')} |
| Haryana | {names_for('haryana')} |

![The surnames that carry a state]({FIG}/decisive_names.png)

Punjab's two largest majority-Dalit names are `ram` at 62% and `lal` at 52%,
barely over the line and covering 6% of its retained surnames between them.
Bihar's are `paswan` and `manjhi` at 89%. Haryana has none at all: not one of
its 36 retained surnames is majority Dalit.

## What the extract will not tell you

**A state's Scheduled Caste share.** The extract is not a census. It puts Punjab
at {punjab['sc_share_of_extract']:.0f}% Scheduled Caste,
which is higher than the Census figure for Punjab. Read the `covers` column
before reading anything into a base rate here.

**A comparison of gap-closed between states with different base rates.** A
surname "points Dalit" when over half its bearers are, and that bar sits at
{kerala['sc_share_of_extract']:.1f}% of the extract in Kerala against
{punjab['sc_share_of_extract']:.1f}% in Punjab, so the test is far more lenient
there. Compare the ranking column across states instead, which is what it is
for; the gap-closed column is comparable only among states of similar
composition.

**Kerala's figure, without a caveat.** It ranks
{by_rank.get('kerala', float('nan')):.2f} here, on instate's last names:
`nair`, `joseph`, `pillai`, 21.2M tokens against a state of 33.4M. Analysis 10
finds that in Kerala PSC lists 78% of last tokens are a single letter and only
27% of people have a written surname. This figure therefore describes Keralans
who have a surname, which is not most of them.

**Any claim about people whose surnames were suppressed.** The composition
of missing cells is unknown. The results describe the retained records.

## What the scores measure

Each observation contributes to the category counts used to score it.
Even a cell of 100 can have a tie for first place, so leaving out one
observation could change the guess.

---

*Caste composition from [outkast](https://github.com/appeler/outkast)'s SECC
2011 extract, the same source as analyses 01 and 05. State populations from
Census 2011.*
"""
    out = HERE / "note.md"
    out.write_text(md)
    print(f"wrote {out} ({len(md.splitlines())} lines)")


if __name__ == "__main__":
    main()
