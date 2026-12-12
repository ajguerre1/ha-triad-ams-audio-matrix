# AGENTS.md: ha-triad-ams-audio-matrix

This project follows agentic SDLC v3.0 (`ajguerre1/agentic-sdlc`, `AGENTIC_SDLC.md`). That guide decides anything this file doesn't cover. Where this file is more specific, this file wins.

## Project

- **What it is:** a Home Assistant custom integration for the Triad TS-AMS8 and TS-AMS24 audio matrices over TCP (port 52000), installed through HACS. Domain `triad_ams`, package `custom_components/triad_ams/`, with the protocol client in its `ams/`. What users see is in `README.md`; the protocol reference is `docs/triad-ams-protocol.md`.
- **Stack:** Python 3.13; Home Assistant 2026.8.0 or later; ruff; pytest with `pytest-homeassistant-custom-component`; hassfest and the HACS action in CI.
- **Modules:** E (releases, `docs/agentic-sdlc/RELEASES.md`) and P (public repo).
- **Live systems:** none from this repo. Once installed, the integration routes sources and sets volume, tone and EQ on the audio matrices. Tests use `tests/simulator.py`, which speaks the protocol.

## Checks (run before every PR; CI's `gate` runs the same)

```text
pip install ruff pytest pytest-asyncio
ruff check .
ruff format --check .
pytest tests/ --ignore=tests/ha
```

`tests/ha/` imports Home Assistant, which can't be imported on Windows, so it runs in CI only (`pip install -r requirements-test.txt`, then `pytest tests/`). CI also checks that `strings.json` and `translations/en.json` are identical, and runs hassfest and HACS validation.

## Lanes

- **Critical** paths are the ones in `.github/CODEOWNERS`: GitHub waits for Alvaro's approval before merging.
- **Routine** is everything else: it merges when CI passes.
- **The agent rule.** Code that acts on a live system, moves money, handles credentials, deletes data or deploys goes under a critical path. Otherwise, add its path to CODEOWNERS in the same PR.

This project's critical paths:
- `ams/`, `coordinator.py`, `media_player.py`, `number.py`, `select.py`, `switch.py`, `repairs.py`, `services.py` and `services.yaml`: they send the commands that change a matrix (source, volume, mute, tone, EQ, triggers, audio sense, raw commands). New code that writes to a matrix goes there too.
- `config_flow.py`, `const.py` and `__init__.py`: they write each zone's max volume, set the volume cap and the port, and hand the client the model its commands are built for.
- `manifest.json` and `hacs.json`: they set the integration's dependencies, its version, and the Home Assistant version it needs.

## Workflow (guide §4)

1. Use one branch and one Orca worktree per task.
2. Write the code and its tests, then run the checks above.
3. Open the PR, using Conventional Commits, with `Closes #n`, the lane and the check output.
4. Run one fix round: fix or answer every review thread, and resolve it. Anything for later becomes an issue labelled `follow-up`.
5. Run `gh pr merge --auto --squash`. If `main` moves on, run `gh pr update-branch`.
6. Clean up once the PR is merged or closed: the branch, the worktree and the scratch (guide §5).

## Never

- Merge by hand, approve a PR, or use admin bypass.
- Force-push, rewrite published history, or delete `main`, `state` or a tag.
- Create a release tag or deploy, except through the release gate with a code Alvaro has just given.
- Act on a live system (guide §7). Write to a matrix only with Alvaro's go for that write in that session, and restore what you found; queries are passive.
- Read, print or commit credentials.
- Get around a refusal. Say what was refused, and ask.

## Project notes

- **Public repo, no site data.** Input and output labels are source and room names, and replies carry LAN and MAC addresses, so a captured transcript is site data even without credentials. No real addresses or labels in code, tests, docs, commit messages or issues. Tests use documentation addresses (`192.0.2.x`). Raw output goes in the gitignored `scripts/output/`, `captures/` or `local/`. `tests/test_no_site_data.py` checks every committed file, with a denylist, `local/site-terms.txt`, that exists only on Alvaro's machine. Diagnostics strip the network address and hardware identifiers; keep it that way.
- **The matrices are live and audible.** A write (source, volume, zone power, tone, triggers) is heard in a room at once. Ask before each one, and restore what you found.
- **Turning a zone on can be loud.** A zone powers up at its own stored start-up volume, often the maximum on a new or reset unit, not at the level it was left at.
- **Other controllers stay connected.** The matrix takes several clients at once (three were verified), which is how Home Assistant coexists with an existing control system. Do nothing that would disconnect or confuse another client.
- **`send_raw` reads by default.** It refuses a command without the F5 query marker unless `allow_write` is set. Keep that default.
- **Protocol traps.** Index bytes are 0-based on the wire but printed 1-based in replies, except audio sense, which prints 0-based; getting it wrong is an off-by-one on one entity type only. Some firmware pads error replies to a 150-byte frame of NULs, so detect framing per response: reading to the first NUL desyncs every later exchange. An empty reply on a healthy connection is normal; don't disconnect on it. Where a live capture and the vendor driver disagree, the capture wins.
- **What the matrix can't say.** It doesn't announce changes, so a change made elsewhere arrives on the next poll. It doesn't report its model, so the user chooses it at setup.
- **Python 3.13 is the target.** Home Assistant 2026.8 runs on 3.13 and this machine has 3.14, so `pyproject.toml` pins ruff's `target-version = "py313"`; don't change it. `ams/` imports nothing from Home Assistant, which keeps its tests runnable on Windows.
- **The weekly run can stop.** GitHub turns off a public repo's scheduled workflows after 60 days without activity, as it did to the old `validate.yml` in November 2026. When `weekly.yml` shows as disabled, turn it back on with `gh workflow enable weekly.yml`.
- **Home Assistant access**, when a task needs it, goes through the machine-wide store, as Alvaro's global `CLAUDE.md` says: load it, never read it.
