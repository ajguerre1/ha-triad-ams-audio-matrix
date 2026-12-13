# AGENTS.md: ha-triad-ams-audio-matrix

This project follows agentic SDLC v3.0 (`ajguerre1/agentic-sdlc`, `AGENTIC_SDLC.md`). That guide decides anything this file doesn't cover. Where this file is more specific, this file wins.

## Project

- **What it is:** a Home Assistant custom integration for the Triad TS-AMS8 and TS-AMS24 audio matrices over TCP (port 52000), installed through HACS. Domain `triad_ams`, package `custom_components/triad_ams/`, with the protocol client in its `ams/`. What users see is in `README.md`; the protocol reference is `docs/triad-ams-protocol.md`.
- **Stack:** Python 3.14, as Home Assistant needs; Home Assistant 2026.8.0 or later; ruff, targeting `py313`; pytest with `pytest-homeassistant-custom-component`; hassfest and the HACS action in CI.
- **Modules:** E (releases, `docs/agentic-sdlc/RELEASES.md`) and P (public repo).
- **Live systems:** the Triad audio matrices on Alvaro's LAN, reached over TCP on port 52000; once installed, the integration routes sources and sets volume, tone and EQ on them. They have no credentials. Agents may query a matrix freely: a query changes nothing, and the other controllers connected to it stay connected. A write (source, volume, zone power, tone, triggers) is heard in a room at once, so it waits for Alvaro's yes to that write in the session, and afterwards you restore what you found. Tests use `tests/simulator.py`, which speaks the protocol.

## Checks (run before every PR; CI's `gate` runs the same)

```text
pip install -U ruff pytest pytest-asyncio
ruff check .
ruff format --check .
python -P -m pytest -c pyproject.toml --import-mode=importlib -p no:cacheprovider tests/test_no_site_data.py -v
pytest tests/ --ignore=tests/ha
```

The guards run first, each alone, in a process of its own (guide §3): every file that process loads is critical. `-P` and `--import-mode=importlib` keep the checkout's root and the test folders off the front of `sys.path`, and `tests/conftest.py` appends the folders it adds (the component folder, and the root for `custom_components` and `tests`) instead of putting them first, so a new file in one of them, such as a `pdb.py`, can't load itself into a guard's process in place of the real module. `-c pyproject.toml` keeps a config file elsewhere, such as `tests/pytest.ini`, from replacing the project's. CI also runs `tests/ha/test_diagnostics.py`, the diagnostics redaction guard, that way, after the site-data guard and before the full suite; it needs Home Assistant, so it doesn't run on Windows.

`tests/ha/` imports Home Assistant, which can't be imported on Windows, so it runs in CI only (`pip install -r requirements-test.txt`, then `pytest tests/`). CI also checks that `strings.json` and `translations/en.json` are identical, and runs hassfest and HACS validation.

## Lanes

- **Critical** paths are the ones in `.github/CODEOWNERS`: GitHub waits for Alvaro's approval before merging.
- **Routine** is everything else: it merges when CI passes.
- **The agent rule.** Code that acts on a live system, moves money, handles credentials, deletes data or deploys goes under a critical path. Otherwise, add its path to CODEOWNERS in the same PR.

This project's critical paths:
- `ams/`, `coordinator.py`, `media_player.py`, `number.py`, `select.py`, `switch.py`, `repairs.py`, `services.py` and `services.yaml`: they send the commands that change a matrix (source, volume, mute, tone, EQ, triggers, audio sense, raw commands). New code that writes to a matrix goes there too.
- `config_flow.py`, `const.py`, `__init__.py` and `entity.py`: they write each zone's max volume, set the volume cap and the port, hand the client the model its commands are built for, and set the zone and input index behind every write.
- `diagnostics.py`, `tests/ha/test_diagnostics.py`, `tests/test_no_site_data.py` and `.gitignore`: the guards that keep site data out of this repo. Diagnostics redact the host and MAC from what users post publicly, and `tests/ha/test_diagnostics.py` keeps that redaction honest. What the guards' processes load is critical too: `tests/__init__.py` and `tests/conftest.py` (both guards), and, because the diagnostics test sets the whole integration up against the simulator, `tests/ha/__init__.py`, `tests/ha/conftest.py`, `tests/simulator.py`, `sensor.py` and `binary_sensor.py`, with the rest of the integration above.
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
- Act on a live system (guide §7), except a matrix as `Live systems:` above allows: query it freely; write to it only after Alvaro's yes to that write in the session, then restore what you found.
- Read, print or commit credentials.
- Get around a refusal. Say what was refused, and ask.

## Project notes

- **Public repo, no site data.** Input and output labels are source and room names, and replies carry LAN and MAC addresses, so a captured transcript is site data even without credentials. No real addresses or labels in code, tests, docs, commit messages or issues. Tests use documentation addresses (`192.0.2.x`). Raw output goes in the gitignored `scripts/output/`, `captures/` or `local/`. `tests/test_no_site_data.py` checks every committed file, with a denylist, `local/site-terms.txt`, that exists only in Alvaro's main checkout. From a worktree it reads the main checkout's; with no list it skips, saying the named-terms layer is off. Diagnostics strip the network address and hardware identifiers; keep it that way.
- **The matrices are live and audible.** A write (source, volume, zone power, tone, triggers) is heard in a room at once. Ask before each one, and restore what you found.
- **Turning a zone on can be loud.** A zone powers up at its own stored start-up volume, often the maximum on a new or reset unit, not at the level it was left at.
- **Other controllers stay connected.** The matrix takes several clients at once (three were verified), which is how Home Assistant coexists with an existing control system. Do nothing that would disconnect or confuse another client.
- **`send_raw` reads by default.** It refuses a command without the F5 query marker unless `allow_write` is set. Keep that default.
- **Protocol traps.** Index bytes are 0-based on the wire but printed 1-based in replies, except audio sense, which prints 0-based; getting it wrong is an off-by-one on one entity type only. Some firmware pads error replies to a 150-byte frame of NULs, so detect framing per response: reading to the first NUL desyncs every later exchange. An empty reply on a healthy connection is normal; don't disconnect on it. Enabling audio sense answers with a burst of frames, about one per input, so it goes through `send_bursty`, which reads until the socket goes quiet. Where a live capture and the vendor driver disagree, the capture wins.
- **What the matrix can't say.** It doesn't announce changes, so a change made elsewhere arrives on the next poll. It doesn't report its model, so the user chooses it at setup.
- **CI runs Python 3.14, as Home Assistant does.** Home Assistant 2026.3 and later need 3.14.2; on 3.13, pip quietly resolved Home Assistant 2026.2.3, older than `hacs.json`'s minimum. `pytest-homeassistant-custom-component` is a floor (0.13.363, Home Assistant 2026.9.0) so the weekly run meets new releases. Ruff's `target-version = "py313"` is a floor too, a conservative lint target. `ams/` imports nothing from Home Assistant, which keeps its tests runnable on Windows.
- **The weekly run can stop.** GitHub turns off a public repo's scheduled workflows after 60 days without activity, as it did to the old `validate.yml` in November 2026. When `weekly.yml` shows as disabled, turn it back on with `gh workflow enable weekly.yml`.
- **Home Assistant access**, when a task needs it, goes through the machine-wide store, as Alvaro's global `CLAUDE.md` says: load it, never read it.
