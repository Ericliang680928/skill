---
name: agent-work-map
description: Turn everything the user handed to one coding agent (Claude Code, Codex, or another agent by its commit signatures) into three things - one square picture titled "我使用 Claude" / "我使用 Codex", ready-to-post text with the full numbers (projects, topics, topics done, models, subagents, sessions, commits, merged PRs), and an interactive 3D page to fly through the work, see what is unfinished, what blocks it and the next step, and open the matching repo, PR or branch. Use when the user wants to review, count, visualize or share their own year (or any period) of work with an AI coding agent - "make my Codex year in review", "map what I did with Claude Code", "AI 工作全景圖", "盤點我今年交給 AI 的工作", "我用 Codex 做了什麼", "做一張我使用 Claude 的圖", "用了幾個 session / 子代理", "3D 工作全景", "互動版的進度圖", "我還有哪些事沒收尾". Reads session records and git history on this computer and changes none of them. Not for charts of token cost or for reviewing other people's work.
---

# Agent work map

From the records already on the user's computer, produce three things. **The user gets all three in your last message, every time:**

| File | Content |
|---|---|
| `<agent>-work-map.png` | One 3000 × 3000 picture titled 「我使用 <agent>」: the agent's models on top, each project as a circle with its topics inside, subagents, sessions and links between projects. A row of number + item pairs and the cut-off date in small type at the bottom |
| `copy.txt` | The same numbers in full, one per line, as text to post, ending with the cut-off date. You paste it into the message; a file path is not enough |
| `<agent>-work-map-3d.html` | The same map as an interactive 3D page in one file, which opens in any browser without a network. Glass spheres are projects, the balls inside are topics. The user can turn it, play the period, filter what is open, blocked or untouched, click down to one topic with its next step and links, and copy a prompt that continues it |

They cover **one** agent. Work that another agent signed is never counted for it.

## Setup

Python 3.9+ and git. For the PNG, any one of Chrome, Edge, Chromium, `rsvg-convert`, `resvg` or Inkscape.

The scripts upload nothing and leave the user's records and repositories as they are. What you read while sorting topics (commit subjects, the first line of each session) and while reading unfinished work again (documents and code in the repositories) does enter this conversation. If the user calls a project confidential, skip it.

In the commands below, `<skill>` is the folder that holds this file and `DIR` is the output folder.

## Steps

### 1. Choose the agent, the period and the names

Take the agent the user named. If they named none, take the one that is running this skill. You know which one you are, and this confirms it:

```bash
python3 <skill>/scripts/collect.py --detect
```

If you still can't tell, ask, offering the agents that have session files. The period is this calendar year up to today unless the user says otherwise.

Then say in one line which agent and period you use, and ask two questions in the same message:

1. **Which names go on the circles?** The project or product names (「步道筆記」), or the project's code name, which is the repository's (`trail-notes`). Both together is possible too.
2. **May you read their pull requests and branches on GitHub or GitLab?** A project that was squashed into one commit, for example before it went public, can have its original commits only there, and links on the 3D page are checked there. The download goes into `DIR/refs/`, not into their clones.

Add that the 3D page takes the longest, because every unfinished topic is read again in its repository, and that they can leave it out.

If nobody answers or the run is unattended, use project or product names, leave GitHub alone, make all three, and say so at the end.

`claude` and `codex` are counted from their session records and from git. `cursor`, `copilot`, `gemini`, `opencode`, `amp` and `aider` are counted by commit signature only, so their picture has no sessions or subagents. Tell the user when that applies.

### 2. Collect

```bash
python3 <skill>/scripts/collect.py --agent codex --root ~/code --root ~/work      # and --fetch-refs if they said yes to GitHub
```

- `--root` is a folder that holds the user's repositories. Those where sessions ran are found anyway. Look for the others (`~/code`, `~/projects`, `~/dev`, `~/Documents/GitHub`) and pass the folders that exist.
- `--since 2026-03-01 --until 2026-06-30` sets another period, `--out` another output folder. The default is `agent-work-map-<agent>-<year>` in the current folder. Never commit it: it holds the user's own prompts.
- `--github` also counts pull requests that git history doesn't show, through `gh`. The text then says how many were opened as well as merged. `--fetch-refs` gives that number too.

Act on what it prints before going on:

| It prints | Do this |
|---|---|
| `Same name, other address` | Ask whether the address is the user's. Run again with `--email` for each one that is. |
| `repositories … are not on this computer` | Their commits are missing. Offer to clone them into a temporary folder (`git clone --filter=blob:none --no-checkout <url>`) and pass it as `--root`. |
| `deletes session records after N days` | Normal for Claude Code. Commits still cover the whole period, and the picture marks the affected numbers with `*`. |
| `restored` | Original commits found in an old pull request now count instead of the squash. Tell the user. |
| `look again` | The number may be too small. These projects go into the second count in step 5. |
| `user_commits_without_agent_evidence` | Nothing shows that the agent made them, so they stay out. If `look again` names the project for it, the second count checks whether that is right. |

`references/records.md` explains what each agent keeps and when a commit counts.

### 3. Name the projects and sort the work into topics

This is the part that needs judgment. Read `references/topics.md`, then every file in `DIR/work/`, and write `DIR/topics.json`. Each project gets its name and topics, or a reason to be skipped.

With more than about 15 projects, work in batches and write the file as you go.

### 4. Build and draw

```bash
python3 <skill>/scripts/build.py DIR          # --lang en for English
```

Correct `topics.json` until it prints no more `fix:` lines. When a tenth or more of a project's commits are in no topic, look at them again.

**Show the user the list of names it prints before you draw**, and change what they correct. An invented name is hard to recognise, so ask about every one marked `your own description`. Point out names that look like a client, an employer, an unreleased product or a person: `"hide": true` takes a name off the picture. In an unattended run, go on and put the list in your last message.

```bash
python3 <skill>/scripts/draw.py DIR
```

If no PNG comes out, the sandbox probably blocked the browser: ask to run `draw.py` outside it. If the computer has no renderer at all, hand over the SVG and name the tools that would make a PNG.

### 5. Have it counted a second time

Start one fresh subagent that counts again from the source without knowing the first numbers. This step is part of the skill, so the user doesn't have to ask for it. `references/recount.md` says which projects, what to hand over, how to count, and what to do when you have no subagents.

Then run `build.py` again. It compares the two and prints `NOT FINAL` until there is a second count and nothing differs. For each `recount differs` line, find the cause, check whether it touches other projects, correct the input and run `collect.py` again. Then draw. If a difference stays, give the user both numbers and the reason.

### 6. Read the unfinished work again

Skip steps 6 and 7 only if the user said they don't want the 3D page.

```bash
python3 <skill>/scripts/unfinished.py DIR
```

It writes `DIR/unfinished/<project>.md`: every unfinished topic with its commits and the branches and pull requests that hold them. Read `references/progress.md`, then find out in the repositories where each one stands: open, blocked, not merged, replaced, done after all, or unclear, how far it got, what stops it, the next step, and whether that step is written down or your own conclusion. Write `DIR/progress.json`. With more than about 15 topics, share them among subagents.

A topic that turns out to be done is corrected in `topics.json`. Then run `build.py` and `draw.py` again, so that all three results say the same.

### 7. Make the 3D page

```bash
python3 <skill>/scripts/draw3d.py DIR         # and --online if they said yes to GitHub
```

Correct `progress.json` until no `fix:` line is left. The script looks up every link, leaves out those it can't confirm and prints them. Correct the ones that are your mistake.

### 8. Look at the results

Open the PNG at full size and at phone size (about 400 px wide). The title names the right agent, the date is right, no names collide and nothing runs over the edge.

- **Names.** Mid-size circles have small grey names. On a crowded map the smallest dots have none, and `draw.py` lists them. To switch between product names, repository names and both, for all projects or for one, change `names` in `topics.json`, then build and draw again. Nothing has to be collected or sorted again.
- **Layout.** Give related projects the same `group` in `topics.json`, then build and draw again.
- **Numbers.** Never edit one.

Open the 3D page in a browser at desktop size and at phone size (390 × 780), and click a project, then an unfinished topic. If the network is allowed, open one link too. If you have no browser tool but the computer has Node and Chrome or Edge, this does the clicking and saves pictures for you to look at. It opens no links:

```bash
cd "$(mktemp -d)" && npm i playwright-core && node <skill>/tests/test_page.mjs DIR/<agent>-work-map-3d.html DIR/pictures
```

If neither works, say that you haven't seen the page open.

### 9. Hand over all three: the picture, the text and the page

Your last message holds these first, in this order:

1. **The picture**, shown in the message. Where you can't show one, for example in a terminal, give the full path of the PNG and offer to open it.
2. **The whole of `copy.txt`, pasted in a code block**, so the user can copy it. `draw.py` and `draw3d.py` print it at the end, ready to paste. Don't summarize it, don't shorten it, and don't give only the file's path.
3. **The 3D page**, as a link or a full path, and that it opens by double-click. Say in one line how many topics are open, how many of them are blocked or one step from done, and how many were replaced. `draw3d.py` prints this line. The picture counts replaced topics as not done.

Like this:

````
/full/path/codex-work-map.png

```
2026 年，我使用 Codex

17 個專案
71 個主題，完成 57 個
…
截止 2026 年 12 月 28 日
```

/full/path/codex-work-map-3d.html
````

Below them, in a few lines:

- **The page is private.** The picture shows project names. The page also shows topic names, what blocks them, next steps, branch names and links to private repositories. Tell the user to look through it before sharing it. `"hide": true` empties a project on both.
- **What needs the user's word**: the topics whose state is `unknown`.
- **Names to check before posting**, if the user hasn't settled them in step 4. Say too that the picture can also show the other kind of name.
- **What the second count found**, that the numbers held, or that nobody counted again.
- **What is missing**: deleted session records, repositories that weren't there, commits signed by other agents, and each project whose earlier history is squashed and couldn't be found. Its circle is smaller than the work. Say so and don't estimate a number. For the page: links left out, and projects that couldn't be opened again.

Don't post, publish, upload or commit anything unless asked. If the user wants the page on the web, publish that one file where only they can open it.

## Done means

- The user has the picture, the whole text of `copy.txt` and the 3D page in your last message, with the same numbers and the same cut-off date.
- Every number comes from the scripts. One that the records can't support is absent.
- Every topic says what shows it is done or not done, and you read at least 10 of them (or all) against their commits.
- The second count was made without seeing the first, or you told the user why not.
- The user has seen the list of names that would become public.
- Every unfinished topic was read again in its repository, or the page says that it couldn't be. You read at least 10 records (or all) against their source.
- Every link on the page was confirmed by git or GitHub.

## Check the skill itself

Both tests use invented records and repositories and compare the results with what was put in: `python3 <skill>/tests/test_sample.py NEW_FOLDER --draw` for the whole flow, `python3 <skill>/tests/test_squashed.py NEW_FOLDER` for squashed history. `--busy` in the first makes the fuller year that the README shows. `node tests/test_page.mjs` clicks through a finished 3D page (step 8).
