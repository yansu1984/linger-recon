# Memory benchmark: locomo-amb120-sub12

- Checkout: `5d3a4d3367e1` + uncommitted `bbf89295c7ab`
- History prepared by: `5d3a4d3367e1`, stages room_raw, raw_index, session_facts
- 12 questions, 1 histories, answer model qwen3.8-27b, judge qwen3.8-27b (amb-8ea4c837+longmemeval-abstention-9e0b455f)
- Preparation: 0 nights (0 Wiki and 0 day-read failures skipped), 0 Wiki pages, 0 Dailies

| Arm    | Rounds                | Mean  | Min–max      | Errors | Tool calls / answer | Seconds / answer |
| ------ | --------------------- | ----- | ------------ | ------ | ------------------- | ---------------- |
| none   | 0.0%, 8.3%, 8.3%      | 5.6%  | 0.0%–8.3%    | 0      | 0.0                 | 8.3              |
| search | 100.0%, 100.0%, 91.7% | 97.2% | 91.7%–100.0% | 0      | 1.8                 | 33.5             |

## By question type (all rounds)

| Arm    | Type | Accuracy | Baseline |
| ------ | ---- | -------- | -------- |
| none   | 1    | 0.0%     | —        |
| none   | 2    | 11.1%    | —        |
| none   | 3    | 8.3%     | —        |
| none   | 4    | 0.0%     | —        |
| search | 1    | 91.7%    | —        |
| search | 2    | 100.0%   | —        |
| search | 3    | 100.0%   | —        |
| search | 4    | 100.0%   | —        |
