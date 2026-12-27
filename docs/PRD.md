# PRD: LaunchGate

## Problem

A/B test dashboards update all day and turn green long before a result is solid. Teams under pressure ship at that moment. The launch gets reported with its early number, and nobody goes back to check that the lift lasted.

## Users

| User | What they need |
|---|---|
| **Product manager** | A clear answer each week, with a reason they can repeat in a review |
| **Data scientist** | Fewer debates about whether an early result counts |
| **Product lead** | Launch claims that still hold a quarter later |

*These are starting assumptions. The first step for a real version is to review the team's last 20 launches and re-measure their lift.*

## Requirements

| # | Requirement | Priority |
|---|---|---|
| 1 | Give one answer: ship, stop, keep running, don't ship or fix the test | Must |
| 2 | Always say why, in one sentence | Must |
| 3 | Check the split before showing any lift as trustworthy | Must |
| 4 | Ask for stronger proof at earlier looks | Must |
| 5 | Never ship while a guardrail could be more than 10% worse | Must |
| 6 | Only look at whole weeks | Must |
| 7 | Keep a small group on the old version after launch, to measure what lasts | Next |
| 8 | Let teams set the guardrail limit for each metric | Next |

## Metrics

- **North star:** share of launches whose lift is still there 90 days later.
- **Input:** share of tests read on the weekly schedule; share of overrides with a written reason.
- **Guardrails:** average test length; real wins missed.

## Launch plan

1. **Replay the past.** Run finished tests through it and compare with what the team decided.
2. **Advise only.** Show the verdict beside the dashboard for eight weeks. Log every disagreement.
3. **Require a reason to override.** Never block a launch. A written reason is enough.
4. **Stop rule:** if teams override more than half of its "keep running" answers and those launches hold up, the limits are too strict.
