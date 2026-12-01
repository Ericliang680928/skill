#!/usr/bin/env python3
"""Write renders.json: one entry per variant with prompt, negative, denoise, cn_strength, seed.

Example:
  plan_renders.py --task time_season --subject "two-storey timber house with a gabled roof" \
      --variants time --count 4 -o renders.json
"""
import argparse
import json
import sys

QUALITY = ("photorealistic architectural photography, highly detailed, sharp focus, "
           "realistic materials, global illumination, 8k")
NEGATIVE = ("cartoon, sketch, painting, lowres, blurry, distorted perspective, warped walls, "
            "bent lines, extra windows, floating objects, deformed furniture, "
            "people with distorted faces, text, watermark, logo")
CAMERA = {
    "exterior": "eye-level street view, 24mm lens, two-point perspective, vertical lines straight",
    "interior": "wide-angle interior photography, 16mm lens, camera at 1.2 m height, vertical lines straight",
    "aerial": "bird's-eye aerial view, 45 degree angle, drone photography",
}

# task: (opener, default camera, denoise, cn_strength)
TASKS = {
    "sketch2render": ("photoreal render of the building in the drawing", "exterior", 0.9, 0.85),
    "photo_restyle": ("the same scene rendered as a real photograph", "exterior", 0.55, 0.6),
    "exterior_renovation": ("renovated facade of the same building, same shape and window positions",
                            "exterior", 0.7, 0.7),
    "interior_renovation": ("the same room after renovation, same walls, windows and ceiling height",
                            "interior", 0.7, 0.7),
    "virtual_staging": ("the same empty room, now furnished", "interior", 0.65, 0.7),
    "time_season": ("", "exterior", 0.5, 0.8),
    "txt2img_exterior": ("", "exterior", 1.0, 0.0),
    "txt2img_interior": ("", "interior", 1.0, 0.0),
}

VARIANTS = {
    "time": {
        "morning": "soft morning sunlight, low warm sun from the east, long gentle shadows, fresh clear sky",
        "noon": "bright midday sun, crisp shadows, clear blue sky",
        "golden_hour": "golden hour, warm low sunlight, glowing facade, soft long shadows",
        "dusk": "blue hour dusk, interior lights on and glowing warmly, deep blue sky",
        "night": "night, warm interior lighting, exterior lights on, dark sky, reflections",
    },
    "season": {
        "spring": "spring, cherry blossoms and fresh green leaves, soft daylight",
        "summer": "summer, lush green trees, strong sunlight, vivid sky",
        "autumn": "autumn, red and orange foliage, fallen leaves on the ground, warm light",
        "winter": "winter, snow on roofs and ground, bare trees, cool overcast light",
    },
    "weather": {
        "clear": "clear sky, sharp sunlight",
        "overcast": "overcast sky, soft diffuse light, no hard shadows",
        "rain": "light rain, wet reflective pavement, moody grey sky",
        "fog": "morning fog, atmospheric haze, soft silhouettes",
        "snow": "snowfall, snow-covered surfaces, quiet winter atmosphere",
    },
    "interior_style": {
        "modern": "modern minimalist interior, clean lines, neutral palette",
        "japandi": "japandi interior, light oak, linen, muted earth tones, low furniture",
        "scandinavian": "scandinavian interior, white walls, light wood, cozy textiles",
        "industrial": "industrial loft interior, exposed concrete, black steel, leather",
        "luxury": "luxury interior, marble, brass accents, velvet upholstery",
        "wabi_sabi": "wabi-sabi interior, plaster walls, raw wood, handmade ceramics",
    },
    "exterior_style": {
        "contemporary": "contemporary architecture, large glazing, flat roof, clean volumes",
        "timber": "timber-clad facade, natural wood, warm and soft character",
        "brick": "red brick facade, steel window frames",
        "concrete": "exposed fair-faced concrete, minimalist",
        "white_render": "white rendered walls, simple pitched roof",
    },
    "furnishing": {
        "living": "sofa, rug, coffee table, floor lamp, indoor plants",
        "bedroom": "double bed with linen bedding, side tables, wardrobe, reading lamp",
        "dining": "dining table for six, upholstered chairs, pendant light",
        "office": "desk, ergonomic chair, bookshelf, task lamp",
    },
}


def build(args):
    opener, cam, denoise, cn = TASKS[args.task]
    camera = CAMERA[args.camera or cam]
    head = ", ".join(x for x in (opener and f"{opener}: {args.subject}" or args.subject,
                                 args.style, args.materials) if x)
    if args.variants:
        table = VARIANTS[args.variants]
        names = args.pick.split(",") if args.pick else list(table)
        bad = [n for n in names if n not in table]
        if bad:
            sys.exit(f"Unknown {args.variants} variant(s): {bad}. Choose from {list(table)}")
        names = names[: args.count] if args.count else names
        items = [(n, table[n]) for n in names]
    else:
        items = [(f"v{i + 1}", "") for i in range(args.count or 1)]
    renders = []
    for i, (name, block) in enumerate(items, 1):
        prompt = ", ".join(x for x in (head, block, args.extra, camera, QUALITY) if x)
        renders.append({
            "index": i, "name": name, "prompt": prompt, "negative": NEGATIVE,
            "denoise": args.denoise if args.denoise is not None else denoise,
            "cn_strength": args.cn_strength if args.cn_strength is not None else cn,
            "seed": args.seed + i,
            "width": args.width, "height": args.height,
            "prefix": f"arch_{args.task}_{i:02d}_{name}",
        })
    return {"task": args.task, "subject": args.subject, "renders": renders}


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--task", required=True, choices=sorted(TASKS))
    p.add_argument("--subject", required=True, help="what the building/room is, kept identical across variants")
    p.add_argument("--style", default="")
    p.add_argument("--materials", default="")
    p.add_argument("--extra", default="", help="any extra prompt text added to every variant")
    p.add_argument("--camera", choices=sorted(CAMERA))
    p.add_argument("--variants", choices=sorted(VARIANTS))
    p.add_argument("--pick", help="comma list of variant names, e.g. morning,dusk")
    p.add_argument("--count", type=int, help="max variants (or number of seeds without --variants)")
    p.add_argument("--denoise", type=float)
    p.add_argument("--cn-strength", type=float)
    p.add_argument("--seed", type=int, default=1000)
    p.add_argument("--width", type=int, default=1344)
    p.add_argument("--height", type=int, default=768)
    p.add_argument("-o", "--out", default="renders.json")
    args = p.parse_args()
    plan = build(args)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(plan, fh, indent=2, ensure_ascii=False)
    for r in plan["renders"]:
        print(f"{r['index']:>2} {r['name']:<14} denoise={r['denoise']} cn={r['cn_strength']}")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
