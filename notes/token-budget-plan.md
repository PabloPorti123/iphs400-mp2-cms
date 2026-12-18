# Token budget plan

These are first estimates, to be corrected with data after T01 and T03.
Models available on my account (Claude Pro): Opus 5.5, Sonnet 5.5, Haiku 5.5. There is no opusplan option, so I switch with /model between stages. I am not using Fable because it requires usage credits.

| Stage | Model | Effort | Estimate (% of a 5-hour window) |
|---|---|---|---|
| Quick lookups | Haiku 5.5 | low | 2% |
| /grill-with-docs, /to-spec, /to-tickets | Opus 5.5 | high | 25% |
| /implement + /tdd (per ticket) | Sonnet 5.5 | medium | 8% |
| /code-review (per ticket) | Sonnet 5.5 | high | 4% |

## How many 5-hour windows will the 9 tickets take?
I estimate that completing nine tickets and the planning stage will take about two 5-hour usage windows.

## How much of one week is that?
Unknown. I'll measure my weekly usage after T01.

## Which stage will I cut first if I am wrong?
If usage is higher than expected, I'll switch to Sonnet for ticket preparation and reserve Opus for the grill.
