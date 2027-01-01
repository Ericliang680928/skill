# The second count

Someone who doesn't know the first numbers counts a few projects again from the source. The aim is to find work the first count missed, not to confirm it. `DIR` is the output folder of `collect.py`.

## Who counts

- **With subagents**: start one fresh subagent. Give it `DIR/recount-brief.md`, this page, `records.md` and the names of the projects to count. Don't tell it the numbers, which projects look small, or what you expect. It only reads.
- **Without subagents**: start a separate session of the same agent with the same brief (`codex exec`, `claude -p`), if the user agrees.
- **Neither**: do it yourself with other commands than `collect.py` uses, and write them down before you start. You have seen the first numbers, so tell the user that the second count wasn't independent.

## Which projects

Every project that `collect.py` printed under `look again`, any the user calls too small, the largest one, and three at random. With fewer than eight projects, all of them.

## How to count one project

Use git directly, not the skill's scripts. Stay with the folders in the brief: they include every copy the first count knew. Use no network. The remote's branches and pull request refs are in `DIR/refs/` if they were fetched, and the brief lists them. If a project shows signs of squashed history and they aren't there, report that its pull requests still have to be searched.

1. **Every place the work can be.** `git for-each-ref` in each folder the brief lists: branches, tags, worktrees, and `refs/pull/*` in the folder with the remote's refs. Note commits that only pull request refs hold; step 5 says when they count.
2. **All commits in the period**, by author date, on all branches, by every author: `git log --exclude='refs/pull/*' --all --format='%h %aI %ae %an %s'`. Count each hash once, also when two folders hold it. Group them by author before judging anybody.
3. **Other identities of the user**: another address, a machine's local address (`name@computer.local`), a GitHub `noreply` address, the agent as author. Count these when the author name is the user's, and say so in `why`. The user confirms the address later.
4. **The agent's part**: signatures in the full message (`%B`), then unsigned commits that a session of the agent shows it making (`records.md` says where sessions are and what counts as proof). The session may name a folder that has since moved. A commit signed only by another agent is not part of it. Empty and delete-only commits count.
5. **History that was squashed, renamed or moved.** Sweep every project in the brief for this, the ones without agent work too: one squashed commit can be all that is left of months.
   - Signs: one of the first commits, or the only one, has thousands of lines or dozens of files; a README or changelog is older than the first commit; numbered releases come before the history starts.
   - The originals may sit in an old pull request. They count, and the squash doesn't, when a commit there has the same tree as the squash (`git log --format='%h %T'`) and shares no ancestor with it.
   - An ordinary merged pull request, whose squash is already counted, is not added again. One that was never merged is mentioned in `why`, not counted.
   - They may also sit in an older repository in the brief, with the same file names or topic names.
6. **What was left out**: upstream commits in a fork, automated data commits, build output, copies. Check that each rule took only what it should.
7. **Topics**: read the changelog, README and folder names, then list the pieces of work you find.

## What to report

The counter writes `DIR/recount.json` and stops there, without opening the first numbers:

```json
{"trail-notes": {"commits": 61, "user_commits": 90, "why": "18 of the 61 are by sam@laptop.local", "topics_found": ["GPX import", "offline map"]}}
```

`commits` is the agent's part, and `user_commits` is everything by the user, signed or not, without a squash whose originals are counted. `topics_found` lists the pieces of work the counter would name.

The one who started the count compares: `build.py` prints each commit difference, and `topics_found` is read against `topics.json` for work that is missing.

## What to do with a difference

- Find the cause before changing anything, then check whether the same cause touches other projects.
- Fix the input and run `collect.py` again: a missing address (`--email`), a missing repository (`--root`), the pull request refs (`--fetch-refs`), a longer period, a pattern in `assets/agents.json`. Never type a number into `facts.json`.
- If no input corrects it, the script is at fault. Leave its number, tell the user which project is off, by how much and why.
- When history was squashed and the originals are nowhere, say so. Never estimate how many there were.
- If the first count holds, say why the project looks small. Circle size follows commits, not effort: squashed history, large commits or work without commits all make small circles.
