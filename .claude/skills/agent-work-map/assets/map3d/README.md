# The 3D page

`scripts/draw3d.py` puts these files and the data into one HTML file.

- `index.html`, `style.css`: the frame and the look, light and dark.
- `ui.js`: words (Chinese and English), panels, list, timeline. Works without 3D too.
- `scene.js`: the 3D map. Balls and glass are quads shaded as spheres, so a thousand of them stay fast on a phone.
- `three.bundle.js`: three.js 0.180.0 with OrbitControls, only the parts used here. MIT licence, © 2010-2025 three.js authors, in `three-LICENSE.txt`.

The bundle was made from the npm package like this:

```bash
npm i three@0.180.0 esbuild
cat > entry.js <<'EOF'
export {BoxGeometry, BufferAttribute, BufferGeometry, Color, DoubleSide, DynamicDrawUsage, Float32BufferAttribute, InstancedBufferAttribute, InstancedBufferGeometry, LineBasicMaterial, LineSegments, Mesh, MeshBasicMaterial, PerspectiveCamera, Points, Ray, RingGeometry, Scene, ShaderMaterial, Vector3, WebGLRenderer} from 'three';
export {OrbitControls} from 'three/addons/controls/OrbitControls.js';
EOF
npx esbuild entry.js --bundle --minify --format=iife --global-name=THREE --target=es2020 --legal-comments=inline --outfile=three.bundle.js
```

The page has a content security policy that forbids it to load or send anything.
