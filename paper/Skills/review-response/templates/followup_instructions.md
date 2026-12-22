# Follow-up instructions (second pass, separate from the fresh review)

You check whether the concerns of the previous round are answered. You do not write a new review.

Read `<previous_run>/triage/issues.csv`, the original wording in `<previous_run>/reports/`, the response letter if there is one,
and the revised manuscript. Do not read the reports of the new round. Fill one row per issue in `<new_run>/triage/followup.csv`:

| `status` | Use when |
|---|---|
| `resolved` | the manuscript now answers the concern, also in title, abstract and conclusion where they are affected |
| `partly` | a part is answered; say what is missing |
| `not_resolved` | no sufficient change, or the response announces a change that is not in the manuscript |
| `rebuttal_accepted` | the authors disagreed or declined, and their evidence holds |
| `rebuttal_rejected` | the authors disagreed or declined, and their evidence does not hold; say why |
| `not_assessable` | it needs material that is not supplied; say which |

- `location`: section, table, figure or equation where you verified it. A statement in the response letter alone is not enough
  for `resolved`.
- `comment`: what is still missing, in one or two sentences.
- Leave `raised_again_by` empty; it is filled after both passes are finished.
- Judge the concern as it was raised. Do not raise the bar, and do not add new demands here.
