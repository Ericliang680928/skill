# Prompt recipes for architectural renders

A prompt is built from blocks, in this order:

`[render type] + [subject] + [style] + [materials] + [lighting / time] + [season / weather] + [camera] + [quality]`

Keep the subject description identical across variants of one project so the series looks consistent. Only change the block the variant is about.

## Shared blocks

- **Quality (photoreal):** `photorealistic architectural photography, highly detailed, sharp focus, realistic materials, global illumination, 8k`
- **Camera, exterior:** `eye-level street view, 24mm lens, two-point perspective, vertical lines straight`
- **Camera, interior:** `wide-angle interior photography, 16mm lens, camera at 1.2 m height, vertical lines straight`
- **Camera, aerial:** `bird's-eye aerial view, 45 degree angle, drone photography`
- **Negative (all):** `cartoon, sketch, painting, lowres, blurry, distorted perspective, warped walls, bent lines, extra windows, floating objects, deformed furniture, people with distorted faces, text, watermark, logo`

## Task types

| Type | Input | Goal | denoise | ControlNet | cn_strength |
|---|---|---|---|---|---|
| `sketch2render` | hand sketch, CAD/line export, massing model screenshot | photoreal render keeping the lines | 0.85–1.0 | canny or lineart | 0.75–0.95 |
| `photo_restyle` | real-time render (SketchUp/Enscape/Lumion) or plain photo | more realistic or different style | 0.45–0.65 | depth or canny | 0.5–0.7 |
| `exterior_renovation` | photo of existing building | new facade, colour, cladding, landscaping | 0.6–0.8 | canny + depth | 0.6–0.8 |
| `interior_renovation` | photo of existing room | new finishes, layout kept | 0.6–0.8 | depth | 0.6–0.8 |
| `virtual_staging` | photo of empty room | furnished room, architecture unchanged | 0.55–0.75 | depth (or inpaint floor area) | 0.6–0.8 |
| `time_season` | finished render or photo | same view at another time, season, weather | 0.4–0.6 | canny | 0.7–0.9 |
| `txt2img_exterior` | text brief only | concept exterior | 1.0 | none | – |
| `txt2img_interior` | text brief only | concept interior | 1.0 | none | – |
| `img2video` | one finished render | short walkthrough clip | – | – | – |

Rule of thumb: geometry drifts → lower denoise or raise cn_strength. Result still looks like the input (sketchy, flat, old finish) → raise denoise.

## Subject openers per type

- `sketch2render`: "photoreal render of the building in the drawing: …" Describe what the drawing shows (storeys, roof form, openings), not what you imagine.
- `photo_restyle`: "the same scene rendered as a real photograph: …"
- `exterior_renovation`: "renovated facade of the same building, same shape and window positions: …"
- `interior_renovation`: "the same room after renovation, same walls, windows and ceiling height: …"
- `virtual_staging`: "the same empty room, now furnished: …" Name the furniture set for the room type (living: sofa, rug, coffee table, floor lamp, plants; bedroom: bed, side tables, wardrobe; dining: table for six, pendant light).
- `time_season`: reuse the project's subject sentence unchanged.

## Variant blocks

**Time of day**
- morning: `soft morning sunlight, low warm sun from the east, long gentle shadows, fresh clear sky`
- noon: `bright midday sun, crisp shadows, clear blue sky`
- golden_hour: `golden hour, warm low sunlight, glowing facade, soft long shadows`
- dusk: `blue hour dusk, interior lights on and glowing warmly, deep blue sky`
- night: `night, warm interior lighting, exterior lights on, dark sky, reflections`

**Season**
- spring: `spring, cherry blossoms and fresh green leaves, soft daylight`
- summer: `summer, lush green trees, strong sunlight, vivid sky`
- autumn: `autumn, red and orange foliage, fallen leaves on the ground, warm light`
- winter: `winter, snow on roofs and ground, bare trees, cool overcast light`

**Weather**
- clear: `clear sky, sharp sunlight`
- overcast: `overcast sky, soft diffuse light, no hard shadows`
- rain: `light rain, wet reflective pavement, moody grey sky`
- fog: `morning fog, atmospheric haze, soft silhouettes`
- snow: `snowfall, snow-covered surfaces, quiet winter atmosphere`

**Interior style** (for renovation, staging or txt2img_interior)
- modern: `modern minimalist interior, clean lines, neutral palette`
- japandi: `japandi interior, light oak, linen, muted earth tones, low furniture`
- scandinavian: `scandinavian interior, white walls, light wood, cozy textiles`
- industrial: `industrial loft interior, exposed concrete, black steel, leather`
- luxury: `luxury interior, marble, brass accents, velvet upholstery`
- wabi_sabi: `wabi-sabi interior, plaster walls, raw wood, handmade ceramics`

**Exterior style**
- contemporary: `contemporary architecture, large glazing, flat roof, clean volumes`
- timber: `timber-clad facade, natural wood, warm and soft character`
- brick: `red brick facade, steel window frames`
- concrete: `exposed fair-faced concrete, minimalist`
- white_render: `white rendered walls, simple pitched roof`

## Video prompts (`img2video`)

One slow camera move per clip, and say the building stays still:
- `slow dolly-in towards the entrance, steady camera, building does not move`
- `slow orbit around the house, 20 degrees, steady, architecture stays rigid`
- `slow pan from left to right across the living room, steady, no distortion`
Add the time-of-day block of the source image so the light does not change mid-clip.
