# Source

Vendored from https://github.com/virgiliojr94/book-to-skill (official repository, MIT license)
at commit 9b81bceb3ea9637e1aaadc600957753a462c0054.

Only the runtime files are included (SKILL.md, GENERATION.md, references/, scripts/, book_to_skill/,
tools/*.py, LICENSE.md, pyproject.toml). Docs, tests, evals and CI were left out.

Do NOT use the re-upload at Leutenegger/book-to-skill: upstream's SECURITY-NOTICE.md documents it as malicious.

## Install (on your own computer)

Copy this folder to `~/.claude/skills/book-to-skill` (Windows: `$HOME\.claude\skills\book-to-skill`), then check with
`python3 ~/.claude/skills/book-to-skill/scripts/extract.py --check`. Use it with `/book-to-skill ./book.pdf`.

If `npx skills add virgiliojr94/book-to-skill` fails with `EPERM ... C:\Windows\System32\.agents`, the terminal was opened as
administrator in System32: open a normal PowerShell and `cd $HOME` first.
