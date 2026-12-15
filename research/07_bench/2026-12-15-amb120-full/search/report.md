# Memory benchmark: locomo-amb120

- Checkout: `cf9ee3d123c5`
- History prepared by: `cf9ee3d123c5`, stages room_raw, raw_index, session_facts
- 120 questions, 10 histories, answer model qwen3.8-27b, judge qwen3.8-27b (amb-8ea4c837+longmemeval-abstention-9e0b455f)
- Preparation: 0 nights (0 Wiki and 0 day-read failures skipped), 0 Wiki pages, 0 Dailies

| Arm | Rounds | Mean | Min–max | Errors | Tool calls / answer | Seconds / answer |
| --- | --- | --- | --- | --- | --- | --- |
| search | 76.7%, 80.0%, 85.8% | 80.8% | 76.7%–85.8% | 0 | 2.2 | 35.9 |

## By question type (all rounds)

| Arm | Type | Accuracy | Baseline |
| --- | --- | --- | --- |
| search | 1 | 70.0% | — |
| search | 2 | 82.2% | — |
| search | 3 | 82.2% | — |
| search | 4 | 88.9% | — |
