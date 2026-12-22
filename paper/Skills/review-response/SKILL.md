---
name: review-response
description: Weigh peer-review concerns (real or mock) before changing a manuscript. Sort each concern by its effect on the core claim, whether it is correct, and whether the paper already states it as an assumption; then decide to fix, analyse, limit, clarify, disclose, rebut or decline, with evidence. Also draft the point-by-point response. Use after any review report arrives; not for writing reviews (use nature-reviewer).
---

# Review response

A reviewer is not always right, and an author is not either. A concern is a question to the paper, not an order. This skill
decides what each concern is worth **before** anything is edited, and records why.

Tool: `scripts/review_triage.py` (standard library only).

## Rules

1. **Triage first, edit later.** Do not touch the manuscript until the triage is complete and the user has agreed to it.
2. **Judge against the core.** Write the core claim in one or two sentences before reading the reports, using the
   contributions and research questions of the introduction. Every concern is measured against it.
3. **Check, do not argue from memory.** Look in stored results, code and protocols, or run a small test. An answer that has not
   been checked is `unverified` and stays `open`.
4. **Use the same standard in both directions.** A concern that is awkward for the paper is not wrong for that reason, and a
   concern raised by every reviewer is not right for that reason. Agreement among reviewers from one AI model is weak evidence.
5. **An assumption protects only claims that carry it.** "It is stated as an assumption" is a valid answer when title, abstract
   and conclusion respect the assumption. If a headline says more than the assumption allows, the text must be fixed.
6. **Report what the check shows**, also when it supports the reviewer or reveals an error that no reviewer saw.
7. Never promise, invent or describe an analysis that was not run. Never change frozen review reports.

## Workflow

1. **Collect.** Keep the reports unchanged in `<review_run>/reports/`. Reports from `nature-reviewer` already have concern IDs.
   For a journal review, first copy it to `reports/reviewerN.md` and split it into single points, keeping the
   reviewer's words, each with a heading such as `R1-M1 [topic]` (major) or `R1-m1 [topic]` (minor), and the lines
   `**Blocking** Yes/No` and `**Concern** ...`.
2. **Extract.** `python paper/Skills/review-response/scripts/review_triage.py init <review_run>` writes
   `triage/concerns.csv` (one row per concern) and an empty `triage/issues.csv`. It never overwrites them.
3. **Group.** Give concerns with the same underlying question one issue ID (`I1`, `I2`, ...) in `concerns.csv`, and add one row
   per issue to `issues.csv`.
4. **Assess** each issue with the three questions below, then choose the decision.
5. **Check.** `... review_triage.py check <review_run>` must pass. It finds missing concerns and contradictory decisions; it
   cannot judge whether the evidence is good.
6. **Summarize.** `... review_triage.py summary <review_run>` writes `triage/summary.md`. Show it to the user with the core
   verdict, the errors found and the proposed order of work. Ask before editing.
7. **Revise and respond.** After approval, make the changes and fill `templates/response_letter.md`.

## Three questions per issue

| Column | Question | Values |
|---|---|---|
| `core_effect` | If the reviewer is right, what falls? | `core` the central claim; `side` a secondary claim or a number; `none` presentation only |
| `validity` | Is the reviewer right, after checking? | `correct`, `partly`, `incorrect`, `unverified` |
| `disclosed_at` | Where does the paper already state it? | section, or empty |

`headline_ok` is `yes` when title, abstract and conclusion agree with the stated assumption, otherwise `no`.
`improves` is `yes` when acting on the concern makes the paper stronger at reasonable cost, even if it is not required.

## Decisions

| `decision` | Use when | Must contain |
|---|---|---|
| `fix_text` | the text is wrong, incomplete or too strong | place and new statement |
| `new_analysis` | a feasible test decides or strengthens the claim | test, and the result that would change the claim |
| `limit_claim` | correct, but not testable with the available data | the narrower claim |
| `clarify` | the work was done but is not described | what to add, and where the record is |
| `disclose` | correct, but a stated assumption of the problem | `disclosed_at`, `headline_ok = yes` |
| `rebut` | incorrect or partly incorrect | evidence: result, calculation, code, standard or reference |
| `decline` | correct but outside the question of the paper | reason; never for an issue with `core` effect |
| `open` | not checked yet | the check that is needed |

If a correct concern has a `core` effect, only `fix_text`, `new_analysis` or `limit_claim` are possible. If none of them saves
the claim, tell the user directly that the core has to change.

## Warning signs

- Everything is accepted: the paper loses its line and grows without a clearer message.
- Everything is rebutted or "already disclosed": the triage defends the paper instead of testing it.
- The evidence for a rebuttal is a sentence of the manuscript itself.
- A test is chosen or stopped because of its result. Fix the reading of a test before running it.
- A limitation is used to excuse a sentence elsewhere that ignores this limitation.

## Response letter

Answer every point in order, quote it, start with the answer, then evidence, then the change and its location. When rebutting,
name first what the reviewer has seen correctly, then give the evidence, and improve the text that caused the misunderstanding.
Be polite and short. Do not thank in every answer and do not claim changes that are not in the manuscript.

## Several reviewers from different models

A mock review is more informative when the reviewers are different models. Give each the same packet in a clean directory without
earlier reviews, records or repository history. Ask the user before sending an unpublished manuscript to an external service.
Confirm that each report is complete: an exit code of 0 can hide an empty report, for example after a usage limit.

## Next round (re-review)

A reviewer model does not remember the previous round. A fresh review of the revised paper therefore does not show what was
solved, and a check of the old concerns alone misses errors that the revision introduced. Do both, in this order:

1. **Fresh reading.** New run directory, same packet, instructions and reviewers as before, revised manuscript. Do not tell the
   reviewers that it is a revision, and check that the files contain no trace of it. Triage these reports as usual.
2. **Follow-up.** A separate context reads the previous issues, the response letter and the revised manuscript, following
   `templates/followup_instructions.md`. `... review_triage.py followup <new_run> <previous_run>` creates `triage/followup.csv`;
   fill it, then run the same command again to check it and to write `followup.md`.
3. **Merge.** Link concerns of the fresh reading to old issues in `raised_again_by`. What has no link is new: caused by the
   revision, or missed before.

An issue marked `resolved` that a fresh reviewer raises again needs a second look: the change may be hard to find, or incomplete.

Reading the result:

- Compare issues, not counts or grades. One run per round varies by chance; major and minor are not stable between runs.
- A second "major revision" does not mean that the revision failed. Look at what is still open and whether it has `core` effect.
- Stop when no open issue has `core` effect and the remaining ones are decided. A review without any concern is not the goal.
