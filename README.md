# Linger Due-Diligence Research Workspace

Independent research workspace for studying the open-source Linger repository
and for developing `oss-recon-kit`, a reusable evidence-first workflow for OSS
due diligence.

This repository is not affiliated with or endorsed by Linger or Simplex AI.
Technical claims are anchored to source paths and commit SHAs; benchmark results
are reported with their model, judge, sample size, and NOT_RUN limits.

## Layout

- `research/evidence/EVIDENCE_LOG.md` — numbered evidence entries with claims,
  source references, commands, counter-evidence, confidence, and implications.
- `research/` — sensing reports, hypotheses, challenge log, traces, and benchmark
  artifacts under `research/07_bench/`.
- `oss-recon-kit/` — the distributable kit (rules, skills, agents, workflows,
  templates, scripts).
- `scripts/`, `workflows/`, `templates/`, `.trae/` — installed workspace copies
  used by this research workspace.
- `.workbuddy/memory/` — dated working notes and execution context.

## Verify the evidence

The source repository under study is expected at `../linger`; override it with
`--repo /path/to/linger` or set `source_repo:` in `research/00_meta.md`.

```bash
python3 scripts/verify_evidence.py
python3 scripts/verify_evidence.py --require-commit  # new logs
```

The validator supports both `path:L1-L2@abc1234` and `path@abc1234:L1-L2`,
including extensionless files such as `Makefile` and `Dockerfile`.

## Benchmark artifacts

The `2026-12-15-amb120-full` archive contains:

- search: 120 questions × 3 rounds, mean 80.8% under local Qwen answering/judging;
- product: partial nightly-preparation evidence only, with no answer score or
  `summary.json`; see E-073 for the exact failure counts and limits.

Raw run manifests preserve original local absolute paths as execution metadata.
Organization names, reporting lines, internal project labels, and private proxy
addresses have been generalized for publication. No credentials are intentionally
included; local dummy API keys refer to a loopback model server.

## License

`oss-recon-kit/` is MIT licensed (see `oss-recon-kit/LICENSE`, version in
`oss-recon-kit/VERSION`). The research text is shared for reading without a
license declaration; third-party benchmark data and source excerpts remain
subject to their original terms.
