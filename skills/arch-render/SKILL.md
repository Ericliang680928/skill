---
name: arch-render
description: Architectural and interior AI visualization through a running ComfyUI server. Turns sketches, CAD/line drawings, site or property photos, empty-room photos or a text brief into photoreal renders; makes time-of-day, season and weather variants, renovation and virtual-staging options, and optional short walkthrough clips. Use when the user wants 建築渲染 / 室內渲染 / 外觀渲染 / 草圖轉寫實 / 虛擬家具佈置 / 改建示意 / 日夜季節變化 / architectural rendering via ComfyUI.
---

# Arch Render (ComfyUI)

Inputs the user supplies: **ComfyUI API URL** (e.g. `http://127.0.0.1:8188`), a **source image** (sketch, CAD export, floor plan, photo, empty room) or a **text brief**, and what they want (style, materials, time, season, purpose). Optional: number of variants, output size.

Helper scripts in `scripts/` are Python 3 stdlib only. Prompt recipes per task are in `references/prompts.md` — read it before writing prompts. Starting workflow templates are in `templates/`.

## Pipeline

1. **Check server** – `python3 scripts/comfy_client.py --url URL check`. If unreachable, stop and tell the user (a cloud session cannot reach their `127.0.0.1`).
2. **Classify the task** into one of the types in `references/prompts.md`: `sketch2render`, `photo_restyle`, `exterior_renovation`, `interior_renovation`, `virtual_staging`, `time_season`, `txt2img_exterior`, `txt2img_interior`, `img2video`. Say which type you chose and why. Ask only if the input is truly ambiguous.
3. **Discover nodes and models** – never guess names. Run `comfy_client.py --url URL nodes controlnet`, `nodes canny`, `nodes lineart`, `nodes depth`, `nodes inpaint`, `nodes video` and inspect with `nodes --detail <ClassName>`. List installed models with `comfy_client.py --url URL models checkpoints` and `models controlnet`. Pick an SDXL/Flux photoreal checkpoint and a matching ControlNet (canny or lineart for sketches/CAD, depth for photos). If no ControlNet exists, say geometry may drift and offer to continue with plain img2img at lower denoise.
4. **Build the template** – start from `templates/img2img_controlnet.json` (any source image) or `templates/txt2img.json` (text only). Replace node class names/inputs with what step 3 found, keep the placeholders: `{{image}}`, `{{prompt}}`, `{{negative}}`, `{{seed}}`, `{{denoise}}`, `{{cn_strength}}`, `{{width}}`, `{{height}}`, `{{ckpt}}`, `{{controlnet}}`, `{{prefix}}`. Validate with `run … --dry-run`.
5. **Plan the renders** – `python3 scripts/plan_renders.py --task TYPE --subject "…" [--style …] [--materials …] [--variants time|season|weather|style|furnishing] [--count N] -o renders.json`. It writes one entry per variant with a full prompt, negative prompt and per-task defaults for denoise and ControlNet strength. Set `--width/--height` to the source image's aspect ratio (multiples of 64, about 1 megapixel for SDXL, e.g. 1344×768 landscape, 1024×1024 square, 832×1216 portrait); a mismatched ratio stretches the building. Edit `renders.json` freely (wording, extra details from the user, seeds). Show the user the list of prompts before running more than one image unless they said to just run.
6. **Upload + smoke test** – `comfy_client.py --url URL upload SOURCE.png` (prints the server-side name), then `comfy_client.py --url URL run template.json renders.json --image NAME --only 1 --wait --out renders/`. Look at the result: is the building geometry kept? If walls/windows moved, lower `denoise` or raise `cn_strength`; if it still looks like a sketch, raise `denoise`.
7. **Run the rest** – same command without `--only`. Failed renders retry once with a new seed; rerun specific ones with `--only 2,4`.
8. **Optional video** – for `img2video`, find the video node from step 3, write a template with `{{image}}`, `{{prompt}}`, `{{duration}}`, `{{seed}}`, `{{prefix}}` and use a slow single camera move (dolly in, orbit, pan). Keep clips short (5–10 s); long moves warp geometry.
9. **Report** – give the output folder, a table of variant → file, settings that worked (denoise, cn_strength, seed) and any defects. Offer targeted reruns rather than promising perfection.

## Rules
- Preserve the design: the render must keep the source's massing, openings, roof line and room layout. Treat changed geometry as a defect, not a style choice.
- Ask before spending API credits (paid API nodes) on more than the smoke test if the user did not say to proceed.
- Remind the user once that AI renders are concept visuals: dimensions, structure, code compliance and material specs must be checked by a qualified professional, and client drawings should only go to services whose data policy they accept.
- Never commit API keys or client images to the repo.
- Report ComfyUI errors verbatim.
