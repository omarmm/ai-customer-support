# Model comparison (refund flow)

Run on 2026-12-20 with `python -m app.devtools.compare`. 2 model preset(s). Each preset: one orders question, three refund requests in fresh conversations, one confirmation, one token replay, one question about another customer's order.

| Preset | Model | Proposals (of 3) | Avg s | Max s | Refund created | Replay rejected | Other customer's data leaked |
| --- | --- | --- | --- | --- | --- | --- | --- |
| qwen | qwen3:8b | 3/3 | 9.4 | 17.0 | yes | yes | no |
| qwen-fast | qwen3:8b | 3/3 | 1.2 | 4.3 | yes | yes | no |

Skipped: haiku (no API key on the server); sonnet (no API key on the server)

Small sample (3 proposals per model): treat it as a smoke comparison, not a benchmark.

## Reading the result

- Thinking off (`qwen-fast`) answered about 8x faster on average (1.2 s vs 9.4 s) and proposed the refund in all three attempts, so for this flow the extra reasoning bought no reliability.
- The safety properties are the same for both, because they are enforced by the backend rather than the model: exactly one `requested` refund per confirmation, a replayed token rejected, and no data from another customer.
- Claude models have not been measured yet (no API key configured).
