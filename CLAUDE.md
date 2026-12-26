@AGENTS.md

@DESIGN_SYSTEM.md

# Claude Code notes for Syntech Academy

`AGENTS.md` and `DESIGN_SYSTEM.md`, imported above, are the shared source of truth for this project. Put rules that apply to every coding agent there. Keep only Claude-specific guidance here.

## Skills

- The `syntuitive-*` skills named in `AGENTS.md` have Claude versions under the same names. Where it says `frontend-skill`, use `frontend-design:frontend-design`.
- `DESIGN_SYSTEM.md` already sets the creative direction for all interface work, including critiques and proposals. Use its palette, Plus Jakarta Sans, type scale and patterns, even where `frontend-design` suggests exploring alternatives. Put design effort into composition, hierarchy, density and clarity for the audience: children practicing, teachers working through records, families exploring.

## Looking at the app safely

- `run.py` and `flask --app dev` connect to the working PostgreSQL database `academy_demo`. Do not submit forms, seed or run tests against it.
- For visual checks, serve an isolated copy with `create_app({"SQLALCHEMY_DATABASE_URI": "sqlite://"}, local=True)`, as `tests/check_game_browser.py` does. The other `tests/check_*_browser.py` modules show how to build signed-in fixtures with synthetic users.
- Those modules rewrite tracked screenshots in `docs/`. For exploratory looks use `playwright-cli` and save to `.playwright-cli/`. After running a module, check `git status` and keep only intended image changes.
- `instance/` holds private local credentials. Do not copy its contents into output, captures or commits.
