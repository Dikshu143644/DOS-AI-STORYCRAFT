"""Studio Image Generation Engine: WebGL PBR / Atmospheric Shader + Procedural Matte Painting."""

from __future__ import annotations

import hashlib
import json
import math
import threading
import time
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional

import cv2
import numpy as np

from dos_storycraft.integrations.prompt_scene_engine import build_dynamic_threejs_html, parse_prompt_to_scene_spec
from dos_storycraft.integrations.web_motion_adapter import _has_three_runtime, find_chromium_exe


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return


STYLE_PRESETS: Dict[str, Dict[str, Any]] = {
    "editorial_glass": {
        "label": "Architectural Glass Atelier",
        "bg": "#1d1a16",
        "sky_top": "#e8dfd2",
        "sky_bot": "#8d745a",
        "accent": "#d97736",
        "gold": "#eab308",
    },
    "cinematic_film": {
        "label": "Cinematic 3D Stone & Sunbeams",
        "bg": "#0f1419",
        "sky_top": "#1c2838",
        "sky_bot": "#524136",
        "accent": "#f59e0b",
        "gold": "#fbbf24",
    },
    "storybook_2d": {
        "label": "Painted Storybook Twilight",
        "bg": "#151c24",
        "sky_top": "#23384d",
        "sky_bot": "#d98245",
        "accent": "#e06d3b",
        "gold": "#f6c453",
    },
    "hybrid_reality": {
        "label": "Hybrid Reality Spatial Temple",
        "bg": "#10161c",
        "sky_top": "#25303d",
        "sky_bot": "#6e5642",
        "accent": "#38bdf8",
        "gold": "#f59e0b",
    },
    "atelier_daylight": {
        "label": "Warm Travertine Daylight",
        "bg": "#eae3d7",
        "sky_top": "#f6f1e8",
        "sky_bot": "#cbb89d",
        "accent": "#b84a27",
        "gold": "#c9963f",
    },
}


def _aspect_dims(aspect_ratio: str) -> tuple[int, int]:
    mapping = {
        "16:9": (1280, 720),
        "4:3": (1024, 768),
        "1:1": (896, 896),
        "9:16": (720, 1280),
    }
    return mapping.get(aspect_ratio, (1280, 720))


def _build_shader_art_html(prompt: str, style: str, width: int, height: int, seed: int) -> str:
    cfg = STYLE_PRESETS.get(style, STYLE_PRESETS["cinematic_film"])
    p_low = prompt.lower()
    has_arch = any(k in p_low for k in ("gate", "temple", "arch", "stone", "monument", "ruin", "door"))
    has_orb = any(k in p_low for k in ("orb", "star", "crystal", "moon", "sun", "lantern", "glow", "light"))
    has_glass = any(k in p_low for k in ("glass", "studio", "panel", "card", "prism", "minimal", "atelier"))
    if not (has_arch or has_orb or has_glass):
        has_arch = True
        has_orb = True

    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"/>
<style>
  html,body{{margin:0;padding:0;width:{width}px;height:{height}px;overflow:hidden;background:{cfg['bg']};}}
  canvas{{display:block;width:{width}px;height:{height}px;}}
</style>
<script type="importmap">
{{
  "imports": {{
    "three": "/node_modules/three/build/three.module.js",
    "three/addons/": "/node_modules/three/examples/jsm/"
  }}
}}
</script>
</head>
<body>
<script type="module">
import * as THREE from 'three';
import {{ RoomEnvironment }} from 'three/addons/environments/RoomEnvironment.js';
import {{ EffectComposer }} from 'three/addons/postprocessing/EffectComposer.js';
import {{ RenderPass }} from 'three/addons/postprocessing/RenderPass.js';
import {{ UnrealBloomPass }} from 'three/addons/postprocessing/UnrealBloomPass.js';

const W={width}, H={height}, SEED={seed};
function rand(n){{ const x=Math.sin(n*12.9898 + SEED*78.233)*43758.5453; return x - Math.floor(x); }}

const renderer = new THREE.WebGLRenderer({{antialias:true, preserveDrawingBuffer:true}});
renderer.setSize(W,H);
renderer.setPixelRatio(1);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.15;
renderer.shadowMap.enabled = true;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.fog = new THREE.FogExp2(new THREE.Color("{cfg['sky_bot']}").multiplyScalar(0.32), 0.032);

const camera = new THREE.PerspectiveCamera(42, W/H, 0.1, 160);
camera.position.set(0.8 * (rand(1)-0.5), 2.15, 11.2);
camera.lookAt(0, 1.4, 0);

// Atmospheric gradient dome shader (zero flat black voids)
const skyGeo = new THREE.SphereGeometry(75, 48, 32);
const skyMat = new THREE.ShaderMaterial({{
  side: THREE.BackSide,
  uniforms: {{
    topCol: {{ value: new THREE.Color("{cfg['sky_top']}") }},
    botCol: {{ value: new THREE.Color("{cfg['sky_bot']}") }},
    sunCol: {{ value: new THREE.Color("{cfg['gold']}") }},
  }},
  vertexShader: `varying vec3 vPos; void main(){{ vPos=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }}`,
  fragmentShader: `varying vec3 vPos; uniform vec3 topCol, botCol, sunCol;
    void main(){{
      float h = normalize(vPos).y * 0.5 + 0.5;
      vec3 col = mix(botCol * 0.36, topCol * 0.72, smoothstep(0.15, 0.85, h));
      float sun = pow(max(0.0, dot(normalize(vPos), normalize(vec3(0.25, 0.35, -1.0)))), 14.0);
      col += sunCol * sun * 0.65;
      gl_FragColor = vec4(col, 1.0);
    }}`
}});
scene.add(new THREE.Mesh(skyGeo, skyMat));

// Procedural stone / travertine PBR texture on canvas
function makeStoneTex(seedOffset, warmTint){{
  const c = document.createElement('canvas'); c.width=512; c.height=512;
  const g = c.getContext('2d');
  g.fillStyle = warmTint; g.fillRect(0,0,512,512);
  for(let i=0;i<2800;i++){{
    const x = rand(i*3+seedOffset)*512, y=rand(i*3+1+seedOffset)*512;
    const w = 4 + rand(i*5)*32, h = 2 + rand(i*7)*8;
    const a = 0.03 + rand(i*11)*0.08;
    g.fillStyle = rand(i*13)>0.45 ? `rgba(255,246,232,${{a}})` : `rgba(24,20,16,${{a}})`;
    g.fillRect(x,y,w,h);
  }}
  const t = new THREE.CanvasTexture(c); t.wrapS=t.wrapT=THREE.RepeatWrapping; t.repeat.set(3,3);
  return t;
}}

// Sculpted displaced water / stone terrain ground
const terrainGeo = new THREE.PlaneGeometry(54, 54, 64, 64);
terrainGeo.rotateX(-Math.PI/2);
const pos = terrainGeo.attributes.position;
for(let i=0;i<pos.count;i++){{
  const x = pos.getX(i), z = pos.getZ(i);
  const dist = Math.hypot(x, z);
  const hill = Math.sin(x*0.24 + SEED*0.3)*Math.cos(z*0.21)*0.95 + Math.sin(x*0.65)*0.22;
  const basin = Math.smoothstep ? 0 : Math.min(1, Math.max(0, (dist - 3.5)/9.0));
  pos.setY(i, hill * basin - 0.15 + 0.03*Math.sin(dist*2.1));
}}
terrainGeo.computeVertexNormals();
const groundMat = new THREE.MeshStandardMaterial({{
  map: makeStoneTex(11, "#3d352e"),
  roughness: 0.28,
  metalness: 0.22,
}});
const ground = new THREE.Mesh(terrainGeo, groundMat);
ground.receiveShadow = true;
scene.add(ground);

// Reflective shallow mirror pool in center clearing
const pool = new THREE.Mesh(
  new THREE.CircleGeometry(6.2, 64),
  new THREE.MeshPhysicalMaterial({{ color: 0x1e2830, roughness: 0.04, metalness: 0.15, transmission: 0.35, clearcoat: 1.0 }})
);
pool.rotation.x = -Math.PI/2;
pool.position.y = -0.06;
scene.add(pool);

const stoneMat = new THREE.MeshStandardMaterial({{ map: makeStoneTex(99, "#7d7264"), roughness: 0.78, metalness: 0.08 }});
const mossMat = new THREE.MeshStandardMaterial({{ color: 0x3b5835, roughness: 0.92 }});
const goldMat = new THREE.MeshStandardMaterial({{ color: new THREE.Color("{cfg['gold']}"), roughness: 0.22, metalness: 0.92, emissive: new THREE.Color("{cfg['accent']}"), emissiveIntensity: 0.35 }});

if ({'true' if has_arch else 'false'}) {{
  const archGroup = new THREE.Group();
  // Carved torus stone arch + tapered fluted columns (no sharp cube sticks)
  const colGeo = new THREE.CylinderGeometry(0.42, 0.56, 4.4, 24);
  const cL = new THREE.Mesh(colGeo, stoneMat); cL.position.set(-2.2, 2.2, -1.6);
  const cR = new THREE.Mesh(colGeo, stoneMat); cR.position.set(2.2, 2.2, -1.6);
  const crown = new THREE.Mesh(new THREE.TorusGeometry(2.2, 0.44, 24, 64, Math.PI), stoneMat);
  crown.position.set(0, 4.1, -1.6);
  const runeRing = new THREE.Mesh(new THREE.TorusGeometry(1.75, 0.045, 16, 64, Math.PI), goldMat);
  runeRing.position.set(0, 4.1, -1.25);
  archGroup.add(cL, cR, crown, runeRing);
  // Carved plinths, capital rings & luminous stone runes
  for(let side of [-2.2, 2.2]){{
    const base = new THREE.Mesh(new THREE.CylinderGeometry(0.68, 0.78, 0.45, 24), stoneMat);
    base.position.set(side, 0.22, -1.6);
    const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.58, 0.46, 0.35, 24), stoneMat);
    cap.position.set(side, 4.15, -1.6);
    const band = new THREE.Mesh(new THREE.TorusGeometry(0.49, 0.032, 12, 32), goldMat);
    band.rotation.x = Math.PI/2;
    band.position.set(side, 2.6, -1.6);
    archGroup.add(base, cap, band);
  }}
  const step1 = new THREE.Mesh(new THREE.CylinderGeometry(3.1, 3.3, 0.24, 48), stoneMat);
  step1.position.set(0, 0.08, -1.6);
  archGroup.add(step1);
  scene.add(archGroup);
}}

if ({'true' if has_glass else 'false'}) {{
  for(let k=0;k<3;k++){{
    const panel = new THREE.Mesh(
      new THREE.CylinderGeometry(1.8, 1.8, 2.6, 32, 1, true, (k-1)*0.7 - 0.3, 0.58),
      new THREE.MeshPhysicalMaterial({{
        color: 0xf4efe6, roughness: 0.14, metalness: 0.05, transmission: 0.65,
        thickness: 0.3, transparent: true, opacity: 0.72, side: THREE.DoubleSide
      }})
    );
    panel.position.set((k-1)*0.55, 2.0, -0.5 - k*0.35);
    panel.rotation.y = (k-1)*0.28;
    scene.add(panel);
  }}
}}

if ({'true' if has_orb else 'false'}) {{
  const core = new THREE.Mesh(new THREE.IcosahedronGeometry(0.62, 2), new THREE.MeshPhysicalMaterial({{
    color: new THREE.Color("{cfg['gold']}"), emissive: new THREE.Color("{cfg['accent']}"),
    emissiveIntensity: 1.8, roughness: 0.12, metalness: 0.35, clearcoat: 1.0
  }}));
  core.position.set(0, 2.25, -0.8);
  scene.add(core);
  const halo = new THREE.Mesh(new THREE.TorusGeometry(1.08, 0.025, 12, 80), goldMat);
  halo.position.copy(core.position);
  halo.rotation.set(0.6, 0.3, 0.2);
  scene.add(halo);
}}

// Volumetric Shader Light Cones
const coneMat = new THREE.ShaderMaterial({{
  transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
  uniforms: {{ col: {{ value: new THREE.Color("{cfg['gold']}") }} }},
  vertexShader: `varying vec2 vUv; void main(){{ vUv=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }}`,
  fragmentShader: `varying vec2 vUv; uniform vec3 col; void main(){{
    float fade = smoothstep(0.0, 0.85, vUv.y) * smoothstep(1.0, 0.2, vUv.y);
    gl_FragColor = vec4(col, fade * 0.18);
  }}`
}});
for(let r=-1;r<=1;r++){{
  const beam = new THREE.Mesh(new THREE.ConeGeometry(2.6, 10.5, 32, 1, true), coneMat);
  beam.position.set(r*1.4, 4.8, -1.6);
  beam.rotation.z = r * -0.18;
  scene.add(beam);
}}

// Particle fireflies / dust motes
const pCount = 240;
const pGeo = new THREE.BufferGeometry();
const pArr = new Float32Array(pCount*3);
for(let i=0;i<pCount;i++){{
  pArr[i*3] = (rand(i*7)-0.5)*16.0;
  pArr[i*3+1] = 0.2 + rand(i*7+1)*5.5;
  pArr[i*3+2] = -6.0 + rand(i*7+2)*11.0;
}}
pGeo.setAttribute('position', new THREE.BufferAttribute(pArr, 3));
scene.add(new THREE.Points(pGeo, new THREE.PointsMaterial({{ color: "{cfg['gold']}", size: 0.085, transparent:true, opacity:0.85 }})));

// Lighting rig
const key = new THREE.DirectionalLight("{cfg['gold']}", 2.8);
key.position.set(4.5, 8.5, 4.0); scene.add(key);
const fill = new THREE.PointLight("{cfg['accent']}", 6.5, 18);
fill.position.set(0, 2.3, -0.6); scene.add(fill);
const rim = new THREE.DirectionalLight("{cfg['sky_top']}", 1.6);
rim.position.set(-5.0, 4.0, -6.0); scene.add(rim);

const composer = new EffectComposer(renderer);
composer.addPass(new RenderPass(scene, camera));
composer.addPass(new UnrealBloomPass(new THREE.Vector2(W,H), 0.34, 0.55, 0.82));
composer.render();
window.__IMG_READY = true;
</script></body></html>"""


def _pil_atmospheric_fallback(prompt: str, style: str, width: int, height: int, seed: int) -> np.ndarray:
    """High-craft CPU procedural matte painting with multi-octave sky gradients, sunbeams, silhouette arches, and glowing motes."""
    cfg = STYLE_PRESETS.get(style, STYLE_PRESETS["cinematic_film"])

    def hex_bgr(hx: str) -> np.ndarray:
        hx = hx.lstrip("#")
        return np.array([int(hx[4:6], 16), int(hx[2:4], 16), int(hx[0:2], 16)], dtype=np.float32)

    top = hex_bgr(cfg["sky_top"])
    bot = hex_bgr(cfg["sky_bot"]) * 0.45
    acc = hex_bgr(cfg["accent"])
    gold = hex_bgr(cfg["gold"])

    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    ny = yy / max(1, height)
    nx = xx / max(1, width)

    img = (top * (1.0 - ny[..., None] ** 0.8) + bot * (ny[..., None] ** 0.8)).astype(np.float32)

    # Radial volumetric god-rays
    cx, cy = 0.52, 0.34
    dx = nx - cx
    dy = ny - cy
    dist = np.sqrt(dx * dx + dy * dy)
    ang = np.arctan2(dy, dx)
    rays = (0.5 + 0.5 * np.cos(ang * 9.0 + seed * 0.2)) ** 2 * np.exp(-dist * 2.2)
    img += rays[..., None] * gold * 0.55 + np.exp(-dist * dist * 16.0)[..., None] * acc * 0.65

    # Ground horizon & mirror reflection water
    horizon = int(height * 0.68)
    for y in range(horizon, height):
        t = (y - horizon) / max(1, height - horizon)
        refl = img[max(0, horizon - (y - horizon)), :, :]
        img[y, :, :] = refl * (0.62 - 0.25 * t) + bot * 0.42

    # Painterly mountain silhouettes
    rng = np.random.default_rng(seed)
    xs = np.arange(width)
    ridge = (horizon - (height * 0.14) * (0.4 + 0.35 * np.sin(xs * 0.008 + seed) + 0.25 * np.cos(xs * 0.019))).astype(int)
    pts = np.vstack([np.column_stack([xs, ridge]), [[width - 1, horizon], [0, horizon]]]).astype(np.int32)
    out_u8 = np.clip(img, 0, 255).astype(np.uint8)
    cv2.fillPoly(out_u8, [pts], (int(bot[0] * 0.55), int(bot[1] * 0.55), int(bot[2] * 0.55)), lineType=cv2.LINE_AA)

    # Glowing firefly orbs
    glow = np.zeros_like(out_u8, dtype=np.float32)
    for _ in range(36):
        px = int(rng.uniform(0.1 * width, 0.9 * width))
        py = int(rng.uniform(0.15 * height, 0.82 * height))
        rad = int(rng.uniform(2, 6))
        cv2.circle(glow, (px, py), rad * 3, (float(gold[0] * 0.3), float(gold[1] * 0.3), float(gold[2] * 0.3)), -1, cv2.LINE_AA)
        cv2.circle(glow, (px, py), max(1, rad // 2), (240.0, 245.0, 255.0), -1, cv2.LINE_AA)

    return np.clip(out_u8.astype(np.float32) + cv2.GaussianBlur(glow, (0, 0), 3.0), 0, 255).astype(np.uint8)


class ImageGenerationAdapter:
    """Generates rich atmospheric/PBR studio concept art & keyframes for the Studio Image Tool."""

    def __init__(self, workspace_dir: Path | str = ".") -> None:
        self.workspace_dir = Path(workspace_dir).resolve()
        self.gallery_dir = self.workspace_dir / "projects" / "generated_images"
        self.gallery_dir.mkdir(parents=True, exist_ok=True)

    def generate(
        self,
        prompt: str,
        style: str = "cinematic_film",
        aspect_ratio: str = "16:9",
        seed: Optional[int] = None,
    ) -> Dict[str, Any]:
        width, height = _aspect_dims(aspect_ratio)
        use_seed = int(seed) if seed is not None else int(hashlib.sha256(f"{prompt}:{style}:{time.time()}".encode()).hexdigest()[:8], 16) % 100000
        img_id = f"img_{int(time.time() * 1000) % 10000000}_{use_seed % 9999}"
        out_jpg = self.gallery_dir / f"{img_id}.jpg"
        meta_json = self.gallery_dir / f"{img_id}.json"

        spec = parse_prompt_to_scene_spec(prompt, style=style, seed=use_seed)
        engine_used = f"threejs_pbr_studio:{spec['actor']}_{spec['setting']}"
        runtime_root = self.workspace_dir / "integrations" / "_web_runtime"
        exe = find_chromium_exe()

        rendered_ok = False
        if _has_three_runtime() and exe and exe.exists():
            html_file = runtime_root / f"_img_{img_id}.html"
            srv: Optional[ThreadingHTTPServer] = None
            try:
                from playwright.sync_api import sync_playwright  # type: ignore

                html_file.write_text(build_dynamic_threejs_html(spec, width=width, height=height, is_still=True), encoding="utf-8")
                srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(_QuietHandler, directory=str(runtime_root)))
                port = srv.server_address[1]
                threading.Thread(target=srv.serve_forever, daemon=True).start()

                with sync_playwright() as pw:
                    browser = pw.chromium.launch(
                        headless=True,
                        executable_path=str(exe),
                        args=["--enable-webgl", "--ignore-gpu-blocklist", "--use-gl=angle", "--use-angle=swiftshader"],
                    )
                    try:
                        page = browser.new_page(viewport={"width": width, "height": height})
                        page.goto(f"http://127.0.0.1:{port}/{html_file.name}", wait_until="networkidle")
                        page.wait_for_function("Boolean(window.__IMG_READY)", timeout=20000)
                        png_tmp = self.gallery_dir / f"{img_id}.tmp.png"
                        page.screenshot(path=str(png_tmp), omit_background=False)
                        arr = cv2.imread(str(png_tmp), cv2.IMREAD_COLOR)
                        if arr is not None:
                            cv2.imwrite(str(out_jpg), arr, [int(cv2.IMWRITE_JPEG_QUALITY), 94])
                            rendered_ok = True
                        png_tmp.unlink(missing_ok=True)
                    finally:
                        browser.close()
            except Exception as exc:
                engine_used = f"procedural_matte ({type(exc).__name__})"
            finally:
                if srv is not None:
                    srv.shutdown()
                    srv.server_close()
                html_file.unlink(missing_ok=True)

        if not rendered_ok:
            if engine_used.startswith("threejs_pbr_studio"):
                engine_used = f"procedural_matte:{spec['actor']}"
            arr = _pil_atmospheric_fallback(prompt, style, width, height, use_seed)
            cv2.imwrite(str(out_jpg), arr, [int(cv2.IMWRITE_JPEG_QUALITY), 94])

        meta = {
            "image_id": img_id,
            "prompt": prompt,
            "actor": spec["actor"],
            "action": spec["action"],
            "setting": spec["setting"],
            "style": style,
            "style_label": STYLE_PRESETS.get(style, {}).get("label", style),
            "aspect_ratio": aspect_ratio,
            "width": width,
            "height": height,
            "seed": use_seed,
            "engine": engine_used,
            "image_path": str(out_jpg),
            "image_url": f"/generated-images/{out_jpg.name}",
            "created_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        }
        meta_json.write_text(json.dumps(meta, indent=2), encoding="utf-8")
        return meta

    def list_images(self, limit: int = 24) -> List[Dict[str, Any]]:
        metas = sorted(self.gallery_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
        out: List[Dict[str, Any]] = []
        for m in metas[:limit]:
            try:
                data = json.loads(m.read_text(encoding="utf-8"))
                if Path(data.get("image_path", "")).exists():
                    out.append(data)
            except Exception:
                continue
        return out
