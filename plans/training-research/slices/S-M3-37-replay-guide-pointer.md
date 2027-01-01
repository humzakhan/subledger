# S-M3-37 Guide pointer for replay advice

- Milestone: M3
- Status: reviewed
- Sensitive: yes (replay advice)
- Independent review: [R-44](../../../reviews/R-44-s-m3-37.md)

## Builds

REQ-018-15. Also the paired replay exercise and the `subledger-improve` skill, which add no requirement. The coordinator
authorised the skill.

## Owns

- This slice, and the guide pointer text, REQ-018-15 and AC-018-15 in SPEC-018
- `src/subledger/improve/models.py`, `src/subledger/improve/replay.py`, `src/subledger/api/improving_replay.py`
- The REQ-018-15 test in `tests/improve/test_replay_advice.py`
- `docs/exercises/replay-advice.md`
- `.claude/skills/subledger-improve/SKILL.md`, its row in `AGENTS.md` section 14 and its line in `skills/README.md`
- One entry each in `README.md` and `CHANGELOG.md`

## Reads

[SPEC-018](../../../docs/spec/SPEC-018-improve-target-check.md) section 1.6 and
[SPEC-016](../../../docs/spec/SPEC-016-replay-and-label-review.md) sections 1.17 and 1.19.

## Depends

[S-M3-36](S-M3-36-replay-tier-export.md), merged.

## Size

Budget: 45 agent minutes.

## Team

One builder. The coordinator arranges independent review.

## Not in scope

Models, replay algorithms, new CLI commands, new counts and real data.

## Done when

- [x] The synthetic acceptance test passes offline.
- [x] The Windows offline locked all-extras sync and full check run with CUDA hidden.
