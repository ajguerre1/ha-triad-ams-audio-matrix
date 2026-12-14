---
allowed-tools: Bash(gh issue view:*), Bash(gh search:*), Bash(gh issue list:*), Bash(gh pr comment:*), Bash(gh pr diff:*), Bash(gh pr view:*), Bash(gh pr list:*), mcp__github_inline_comment__create_inline_comment, Agent
description: Review one push to a pull request, and post a summary that names the commit reviewed
disable-model-invocation: false
---
<!-- Adapted from Anthropic's code-review plugin (anthropics/claude-plugins-official, plugins/code-review,
     commit c905cd8), under the Apache License 2.0: https://www.apache.org/licenses/LICENSE-2.0
     Changed for agentic SDLC 3.0.9: it reviews every push, reads AGENTS.md as well as CLAUDE.md, and
     always posts a summary whose first line names the head it reviewed, which claude-code-review.yml
     requires before claude-review passes. It starts its reviewers with the Agent tool, and it describes
     each fix in words, never as a one-click suggestion. 3.0.12: each agent's prompt begins with what it
     may do, and a comment's line number comes from the head side of the diff. -->

Review one push to a pull request. The arguments are the pull request (`owner/repo/pull/number`) and the full SHA of its head: $ARGUMENTS

**Agent assumptions (apply to every agent and subagent):** all tools work; don't test them or make exploratory calls. Call a tool only when the task needs it.

**Steps 2 to 5 run as agents.** Start each with the Agent tool, on the model it names and with `run_in_background: false`, and wait for every report before the next step. Don't do their work yourself instead, however small the change. An agent sees only the prompt you give it, so begin every agent's prompt with this paragraph, word for word: "You only read, and you post nothing. The working directory is the pull request merged into its base: read it with Read, Grep and Glob, and nothing outside it. For GitHub use only `gh pr view`, `gh pr diff`, `gh pr list`, `gh issue view`, `gh issue list` and `gh search`. Every other call is refused, so don't try `gh api`, WebFetch, `git fetch`, `gh pr checkout`, or running code, tests, builds or package managers. The tools you're given work: don't test them."

1. If the pull request is closed, stop. Otherwise review it, even when it is a draft, when Claude reviewed an earlier push, or when the change looks trivial: every push is reviewed.
2. Launch a haiku agent to list the paths (not the contents) of the instruction files that apply: the root `AGENTS.md` and `CLAUDE.md`, and any `AGENTS.md` or `CLAUDE.md` in a directory that holds a changed file or one of its parents.
3. Launch a sonnet agent to view the pull request and summarize the changes.
4. Launch 4 agents in parallel to review the changes independently. Give each the PR's title and description. Each returns a list of issues, each with a description and why it was flagged ("AGENTS.md adherence", "bug").
   - Agents 1 and 2 (sonnet): audit the changes against the instruction files from step 2. For a file, consider only the instruction files on its path.
   - Agent 3 (opus): scan the diff for obvious bugs. Use only the diff; flag only significant bugs; skip what you can't validate without context outside it.
   - Agent 4 (opus): look for problems in the introduced code: security issues, incorrect logic. Only within the changed code.

   **Only high-signal issues.** Flag code that will fail to compile or parse (syntax or type errors, missing imports, unresolved references), code that is wrong whatever its inputs, and clear violations of an instruction file where you can quote the rule. Don't flag style or quality concerns, issues that depend on particular inputs or state, or suggestions. If you aren't certain an issue is real, don't flag it.
5. For each issue from step 4, launch a parallel subagent with the PR's title and description and the issue, to confirm with high confidence that it is real: that the variable really is undefined, or that the rule applies to that file and is broken. Use opus for bugs and logic, sonnet for instruction-file issues.
6. Drop every issue step 5 didn't confirm.
7. Post each confirmed issue as one inline comment with `mcp__github_inline_comment__create_inline_comment` and `confirmed: true`: a short description and the fix, in words. Never a `suggestion` block. Put it on the line the issue is on: before posting, check that line number against the head side of `gh pr diff`, not the working directory, which is the merge with the base. One comment per issue.
8. **Always**, last, and before you end your turn, post one summary comment with `gh pr comment <number> --repo <owner/repo> --body "<text>"`. Its first line is exactly `## Code review of <head SHA>`, with the full SHA from the arguments. Then a blank line, and either `No issues found. Checked for bugs and AGENTS.md and CLAUDE.md compliance.` or the number of issues posted inline, with one line each. Post nothing else at the top level.

Not issues (false positives): pre-existing issues; something that looks like a bug but is correct; nitpicks a senior engineer wouldn't flag; what a linter catches (don't run one); general quality concerns, such as test coverage, unless an instruction file requires them; and what an instruction file asks for but the code explicitly silences, such as a lint-ignore comment.

Notes:
- Use the gh CLI for GitHub, never web fetch. Make a todo list before starting.
- Cite and link each issue in its inline comment. When linking code, use the full SHA, the repo under review, `#` after the file name and `L<start>-L<end>`, with at least one line of context on each side: `https://github.com/<owner>/<repo>/blob/<full sha>/path/file.py#L4-L7`.
