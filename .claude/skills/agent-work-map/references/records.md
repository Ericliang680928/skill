# What each agent keeps, and how it is counted

Checked against Claude Code 2.1.358 and Codex CLI 0.180.0 in December 2026. Formats change without notice. If a count looks wrong, open one record file and compare it with this page.

## Claude Code

| What | Where |
|---|---|
| Sessions | `~/.claude/projects/<folder>/<session-id>.jsonl` (`CLAUDE_CONFIG_DIR` moves `~/.claude`) |
| Subagents | `…/<session-id>/subagents/**/agent-*.jsonl`, with a `.meta.json` naming the tool call; older versions kept them in the session file as `isSidechain` lines |
| Typed prompts | `~/.claude/history.jsonl` |

- Session files are deleted after `cleanupPeriodDays`, **30 days** unless the user changed it. `history.jsonl` stays, so it fills in the older sessions the user typed in. Subagents before that can't be recovered.
- A subagent run is one `Agent` or `Task` call, or one subagent file whose call isn't recorded. Built-in helpers (compaction, prompt suggestions, side questions) are not counted.
- Commits usually carry `Co-Authored-By: Claude <model> <noreply@anthropic.com>`, which also gives the model. Cloud sessions can add `Claude-Session:`, which adds sessions that never ran on this computer.

## Codex

| What | Where |
|---|---|
| Sessions | `~/.codex/sessions/YYYY/MM/DD/rollout-*.jsonl` and `~/.codex/archived_sessions/` (`CODEX_HOME` moves `~/.codex`); `.jsonl.zst` needs `zstd` |
| Subagents | rollout files whose `session_meta.source` is `subagent.thread_spawn`, and `spawn_agent` calls |
| Model | `turn_context.model`, per turn |

- Codex doesn't delete old rollouts by itself, so they usually cover the whole period.
- Review, compaction and other built-in helper threads are not counted as subagents.
- Commits often have no signature, so a commit also counts when the session shows Codex running `git commit` and the result is in the repository. This also gives the model.
- Codex cloud tasks leave no session record here. Their commits count when they are signed.

## Commits

A commit counts for the chosen agent when:

1. its signature names that agent (co-author line, "Generated with", or the agent as author), or
2. it has no agent signature, and a session of that agent shows it being made: the `[branch sha] subject` line git printed, or a quiet `git commit` at the same moment in the same repository. A repository that has moved since is found by its name or its remote.

Only commits by the user's own addresses are read: `git config user.email`, globally and in each repository, plus `--email`. Commits authored by the agent itself count too, except in repositories where other people commit, because they may be someone else's. The same commit in several clones, and rebased copies with the same author date and subject, count once.

**Squashed history.** When a project was squashed into one commit, for example before it went public, `--fetch-refs` looks for the originals in pull request refs (`refs/pull/*/head`, GitLab `refs/merge-requests/*/head`). They count, in place of the squash, when a commit there has the same tree as the squash and no common ancestor with it. Pull requests whose commits no merge mentions are listed, not counted. A squash whose originals can't be found stays one commit, and the output says so.

A commit that the agent made through a script, in an app without a record, or on another computer is missed unless it is signed. The total is a floor.

## Pull requests

From local history: merge commits ("Merge pull request #12", GitLab "See merge request") that bring in counted commits, and squash commits ending in "(#12)" that are counted themselves. Rebase merges leave no trace, so `--github` can find more: it reads the user's own pull requests and keeps those with the agent's merge commit, footer or branch prefix. How many were opened, merged or not, is known only from there or from `--fetch-refs` (the last commit of the pull request is the agent's), and only given when every project with a remote could be asked.

## Links on the picture

- **Same session**: one session worked in both projects.
- **Mention**: a commit message, `*.md`, `package.json` or `.gitmodules` in one project names the other as `owner/name`.

## Adding an agent

Add an entry to `assets/agents.json`: the name on the picture and the patterns of its signature. That gives commits, projects, topics, pull requests, and models if the signature names one. Sessions and subagents need a reader in `scripts/collect.py`, like `read_codex`.
