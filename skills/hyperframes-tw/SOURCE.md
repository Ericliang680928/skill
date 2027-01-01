# Source

Built for [heygen-com/hyperframes](https://github.com/heygen-com/hyperframes) (Apache License 2.0), reviewed at commit 95e633a and run with the npm release 0.10.85 on 2026-12-31.

- `SKILL.md`, the templates and `scripts/new_project.mjs` are original. The composition rules and the vertical safe area follow the upstream skills (`skills/hyperframes/SKILL.md`, `references/format.md`, `references/types/vertical.md`); no upstream file is copied.
- HyperFrames is not included; `npx` downloads it. The templates load [GSAP](https://gsap.com) 3.15.0 ([GSAP Standard License](https://gsap.com/standard-license)) by its CDN address, as the upstream starter project does.
- `new_project.mjs` downloads LXGW WenKai TC Bold and its OFL 1.1 licence from [google/fonts](https://github.com/google/fonts/tree/main/ofl/lxgwwenkaitc) into each project. HyperFrames fetches Noto Sans TC (OFL 1.1) from Google Fonts when it renders.
- Tested on Linux only: both templates, a variables file, a batch row and an added audio track. Not tested on Windows or macOS.
