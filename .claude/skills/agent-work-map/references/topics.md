# Naming projects and sorting work into topics

## What to call a project

Every project gets a `name`: what the user calls the project or product, not the repository's code name. Give it even when the picture shows repository names, so the user can switch later.

1. Take the name the project gives itself. The work file lists the titles in its README, site and package files under "What it calls itself". If there is nothing there, look at the page title and the app's display name in the code. When there are several languages, take the user's. Leave out slogans. A real product name stays as it is, also when it is in another language.
2. A title that only repeats the repository's name (`price-watch`, "Price Watch") or is left over from a template doesn't count. Look on.
3. If nothing else names it, say what it is in a few plain words in the user's language (「價格追蹤工具」) and write `"name_from": "description"`. Don't invent a brand.

`name_from` says where the name stands, such as "README title". Names the user gave ("the user") come before all of these. Keep a name under about 12 Chinese characters or 25 letters. A `|` sets where a long one breaks.

## What a topic is

One piece of work the user would name when asked "what did you make?": a feature, a launch, a video, an article, a course unit, a study, a migration. It has its own commits or its own session.

- Bug fixes, tests, refactors, daily data updates and version bumps belong to the topic they serve.
- The same feature in a website and in an app is two topics, one in each project.
- Upkeep that serves nothing in particular (dependency bumps, typo fixes, merge commits) stays out of every topic. `build.py` reports how many commits that is.
- Judge the size by the work, not by the wording. Forty commits on one editor are one topic, or several if the editor has parts a user would name. Three one-line commits are usually part of something bigger.
- Name the topic the way the user would, in a few words, in their language: 「離線地圖」, not "feat/map-cache-v2".

Default to fine topics. If the user wants fewer, merge neighbours.

## Done or not done

`done` is true only when the records show an end state:

- on the main branch, and nothing in the records says that it is unfinished, switched off or taken out again
- released, deployed, published or delivered
- a final version of a document, video or study

It is false for a plan only, unmerged work, a prototype that was dropped, a retired feature, and anything you can't tell. Look at the last commits of the topic, release tags, the changelog, the README and whether the code is still on the main branch. Write what you saw in `evidence`, in one short line in the user's language, because the 3D page shows it. "Looks finished" is not evidence.

## Which projects to leave out

Put a project under `skip`, with the reason, when it is a fork the user only synced, a clone they only asked a question about, a throwaway test, or automated data commits nobody would call work. Tell the user what was skipped. Its commits and circle leave the picture, but its sessions still count in the total, as grey dots.

A project of kind `folder` is a folder without git where sessions ran. List it only when real work was done there (a document, an analysis), with topics that point at sessions.

## Format of topics.json

```json
{
  "names": "product",
  "projects": {
    "trail-notes": {
      "name": "步道筆記",
      "name_from": "README title",
      "group": "app",
      "topics": [
        {"name": "離線地圖", "done": true, "evidence": "v1.2 changelog, tile cache on main", "match": ["offline", "tile"], "paths": ["src/map/cache/*"]},
        {"name": "海拔圖", "done": false, "evidence": "branch never merged", "shas": ["1a2b3c4d", "5e6f7a8b"]},
        {"name": "路線研究", "done": true, "evidence": "report written in the session", "sessions": ["0199c0de-…"]}
      ]
    },
    "acme-portal": {"name": "客戶入口", "name_from": "page title", "hide": true, "alias": "客戶專案", "topics": [{"name": "登入", "done": true, "evidence": "deployed 05-02", "match": ["login|auth"]}]}
  },
  "skip": {"some-fork": "only synced with upstream"}
}
```

- `names` sets what the circles show: `product` for `name`, `repo` for the repository's own name, `both` for the repository's name with `name` under it. Inside a project it applies to that project only.
- The keys under `projects` are the file names in `work/`, without `.md`.
- Topics are tried in order, and each commit goes to the first one that takes it. Put narrow topics before broad ones, and anchor a pattern that could also match inside another word (`^map:`).
- `match` holds case-insensitive regular expressions for the commit subject. `paths` holds globs for changed files. `shas` holds commits by the first 8 or more characters. `sessions` holds session ids from the work file.
- `group` puts related projects near each other: one product, one client or one kind of work. Three to eight groups look best.
- `"hide": true` keeps both names off the picture. On the 3D page the project then has no topic names, no details and no links either. `alias` is what stands there instead (without one, 「未公開專案」).

## Check

Pick 10 topics at random (all of them if there are fewer), read their commits in the work file and ask whether the name and the done mark hold. If more than one in ten is wrong, go through the rest.
