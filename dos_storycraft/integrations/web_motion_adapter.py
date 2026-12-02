"""Three.js WebGL PBR + UnrealBloomPass + Theatre.js + SVG.js motion engine via Headless Chromium."""

from __future__ import annotations

import base64
import json
import os
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from PIL import Image, ImageDraw, ImageFont

from dos_storycraft.integrations.base import AdapterCapability, AdapterStatus, SoftwareAdapter


class _QuietHTTPHandler(SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return


def find_chromium_exe() -> Optional[Path]:
    """Locate Playwright Chromium / headless shell or system Edge/Chrome executable."""
    local_app = os.environ.get("LOCALAPPDATA")
    if local_app:
        pw_root = Path(local_app) / "ms-playwright"
        if pw_root.exists():
            for pat in (
                "chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe",
                "chromium-*/chrome-win64/chrome.exe",
            ):
                for cand in sorted(pw_root.glob(pat), reverse=True):
                    if cand.exists():
                        return cand

    for sys_path in (
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    ):
        if sys_path.exists():
            return sys_path

    try:
        from playwright.sync_api import sync_playwright  # type: ignore

        with sync_playwright() as p:
            exe = Path(p.chromium.executable_path)
            if exe.exists():
                return exe
    except Exception:
        pass
    return None


def _web_runtime_root() -> Path:
    return Path(__file__).resolve().parents[2] / "integrations" / "_web_runtime"


def _has_three_runtime() -> bool:
    three_mod = _web_runtime_root() / "node_modules" / "three" / "build" / "three.module.js"
    return three_mod.exists()


def _build_threejs_studio_html(
    template: str,
    title: str,
    subtitle: str,
    width: int,
    height: int,
    palette: Sequence[str],
    metrics: Optional[List[Dict[str, Any]]] = None,
    transparent: bool = False,
) -> str:
    pal = list(palette) if palette else ["#090B14", "#38BDF8", "#F59E0B", "#F8FAFC"]
    while len(pal) < 4:
        pal.append(pal[-1])

    # Three.js PBR multi-act scenes: studio_logo_convergence, ancient_gate_story, study_orb_story, threejs_webgl
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<style>
  html, body {{
    margin: 0; padding: 0; width: {width}px; height: {height}px;
    overflow: hidden; background: {'transparent' if transparent else '#05070e'};
  }}
  #stage {{ width: {width}px; height: {height}px; display: block; }}
  #hud {{
    position: absolute; inset: 0; pointer-events: none;
    font-family: 'Segoe UI', system-ui, sans-serif;
  }}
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
<canvas id="stage" width="{width}" height="{height}"></canvas>
<canvas id="hud" width="{width}" height="{height}"></canvas>
<script type="module">
import * as THREE from 'three';
import {{ RoomEnvironment }} from 'three/addons/environments/RoomEnvironment.js';
import {{ EffectComposer }} from 'three/addons/postprocessing/EffectComposer.js';
import {{ RenderPass }} from 'three/addons/postprocessing/RenderPass.js';
import {{ UnrealBloomPass }} from 'three/addons/postprocessing/UnrealBloomPass.js';
import {{ FontLoader }} from 'three/addons/loaders/FontLoader.js';
import {{ TextGeometry }} from 'three/addons/geometries/TextGeometry.js';
import {{ Reflector }} from 'three/addons/objects/Reflector.js';

const W = {width}, H = {height};
const TEMPLATE = {json.dumps(template)};
const TITLE = {json.dumps(title)};
const SUBTITLE = {json.dumps(subtitle)};
const PAL = {json.dumps(pal)};
const METRICS = {json.dumps(metrics or [])};
const TRANSPARENT = {json.dumps(transparent)};

const canvas = document.getElementById('stage');
const hudCanvas = document.getElementById('hud');
const hctx = hudCanvas.getContext('2d');

const renderer = new THREE.WebGLRenderer({{
  canvas,
  antialias: true,
  alpha: TRANSPARENT,
  preserveDrawingBuffer: true,
}});
renderer.setSize(W, H, false);
renderer.setPixelRatio(1);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.22;
renderer.shadowMap.enabled = true;

const scene = new THREE.Scene();
if (!TRANSPARENT) {{
  scene.background = new THREE.Color(0x070a12);
  scene.fog = new THREE.FogExp2(0x090d18, 0.042);
}}

const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;

const camera = new THREE.PerspectiveCamera(42, W / H, 0.1, 120);
camera.position.set(0, 2.2, 8.5);

const composer = new EffectComposer(renderer);
composer.addPass(new RenderPass(scene, camera));
const bloomPass = new UnrealBloomPass(new THREE.Vector2(W, H), 0.28, 0.42, 0.88);
if (!TRANSPARENT) {{
  composer.addPass(bloomPass);
}}

// Procedural Canvas Textures (Marble Floor, Mossy Stone, Wood Grain)
function makeMarbleTexture() {{
  const c = document.createElement('canvas'); c.width = 512; c.height = 512;
  const g = c.getContext('2d');
  g.fillStyle = '#12151f'; g.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 40; i++) {{
    g.strokeStyle = i % 3 === 0 ? 'rgba(218,165,92,0.28)' : 'rgba(130,145,180,0.16)';
    g.lineWidth = 1 + (i % 3);
    g.beginPath();
    let x = (i * 73) % 512, y = 0;
    g.moveTo(x, y);
    for (let s = 0; s < 10; s++) {{
      x += Math.sin(i * 1.7 + s) * 42;
      y += 52;
      g.lineTo(x, y);
    }}
    g.stroke();
  }}
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(3, 3);
  return tex;
}}

function makeStoneTexture() {{
  const c = document.createElement('canvas'); c.width = 512; c.height = 512;
  const g = c.getContext('2d');
  g.fillStyle = '#2d3538'; g.fillRect(0, 0, 512, 512);
  const rows = 8;
  const bh = 512 / rows;
  for (let r = 0; r < rows; r++) {{
    const offset = (r % 2) * 48;
    for (let k = -1; k < 6; k++) {{
      const bw = 96;
      const x = k * bw + offset;
      const y = r * bh;
      const v = 42 + ((r * 17 + k * 29) % 22);
      g.fillStyle = `rgb(${{v}}, ${{v+6}}, ${{v+4}})`;
      g.fillRect(x + 3, y + 3, bw - 6, bh - 6);
      if ((r + k) % 3 === 0) {{
        g.fillStyle = 'rgba(65, 118, 62, 0.35)';
        g.fillRect(x + 4, y + 4, bw * 0.45, 12);
      }}
    }}
  }}
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(2, 2);
  return tex;
}}

function makeWoodTexture() {{
  const c = document.createElement('canvas'); c.width = 512; c.height = 512;
  const g = c.getContext('2d');
  g.fillStyle = '#3b2416'; g.fillRect(0, 0, 512, 512);
  for (let y = 0; y < 512; y += 4) {{
    const shade = 20 + Math.sin(y * 0.08) * 14;
    g.fillStyle = `rgba(22, 12, 6, ${{0.15 + Math.abs(Math.sin(y*0.03))*0.2}})`;
    g.fillRect(0, y, 512, 2);
  }}
  return new THREE.CanvasTexture(c);
}}

function easeOutCubic(x) {{ x = Math.max(0, Math.min(1, x)); return 1 - Math.pow(1 - x, 3); }}
function easeInOut(x) {{ x = Math.max(0, Math.min(1, x)); return x < 0.5 ? 4*x*x*x : 1 - Math.pow(-2*x+2, 3)/2; }}
function smoothstep(a, b, x) {{ const t = Math.max(0, Math.min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t); }}

function buildVolumetricCone(colorHex, opacity, radiusBottom, height, pos, rotZ=0) {{
  const geo = new THREE.ConeGeometry(radiusBottom, height, 48, 1, true);
  const mat = new THREE.ShaderMaterial({{
    uniforms: {{
      uColor: {{ value: new THREE.Color(colorHex) }},
      uOpacity: {{ value: opacity }},
    }},
    vertexShader: `
      varying vec2 vUv;
      varying vec3 vNormalView;
      varying vec3 vViewPos;
      void main() {{
        vUv = uv;
        vec4 mvPos = modelViewMatrix * vec4(position, 1.0);
        vViewPos = -mvPos.xyz;
        vNormalView = normalize(normalMatrix * normal);
        gl_Position = projectionMatrix * mvPos;
      }}
    `,
    fragmentShader: `
      uniform vec3 uColor;
      uniform float uOpacity;
      varying vec2 vUv;
      varying vec3 vNormalView;
      varying vec3 vViewPos;
      void main() {{
        vec3 viewDir = normalize(vViewPos);
        float fresnel = pow(abs(dot(vNormalView, viewDir)), 1.85);
        float vertFade = smoothstep(0.0, 0.35, vUv.y) * smoothstep(1.0, 0.65, vUv.y);
        float alpha = uOpacity * fresnel * vertFade;
        gl_FragColor = vec4(uColor, alpha);
      }}
    `,
    transparent: true,
    side: THREE.DoubleSide,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
  }});
  const m = new THREE.Mesh(geo, mat);
  m.position.copy(pos);
  m.rotation.z = rotZ;
  return m;
}}

function buildArticulatedBoy(hoodieColor=0x1e2430, trimColor=0xf97316) {{
  const boy = new THREE.Group();
  const skinMat = new THREE.MeshPhysicalMaterial({{ color: 0xf0baa0, roughness: 0.52, clearcoat: 0.15, sheen: 0.4, sheenColor: new THREE.Color(0xffbfa0) }});
  const hairMat = new THREE.MeshStandardMaterial({{ color: 0x261812, roughness: 0.72 }});
  const hoodieMat = new THREE.MeshStandardMaterial({{ color: hoodieColor, roughness: 0.78 }});
  const trimMat = new THREE.MeshStandardMaterial({{ color: trimColor, roughness: 0.55 }});
  const eyeWhite = new THREE.MeshBasicMaterial({{ color: 0xfefefe }});
  const irisMat = new THREE.MeshStandardMaterial({{ color: 0x5c3820, roughness: 0.2, metalness: 0.1 }});
  const pupilMat = new THREE.MeshBasicMaterial({{ color: 0x0b0c12 }});

  // Torso + hoodie hood + orange trim
  const torso = new THREE.Mesh(new THREE.CapsuleGeometry(0.32, 0.58, 12, 20), hoodieMat);
  torso.position.y = 1.05;
  torso.castShadow = true;
  boy.add(torso);

  const collar = new THREE.Mesh(new THREE.TorusGeometry(0.24, 0.065, 12, 24), trimMat);
  collar.position.set(0, 1.44, 0.02);
  collar.rotation.x = Math.PI * 0.48;
  boy.add(collar);

  const hem = new THREE.Mesh(new THREE.CylinderGeometry(0.33, 0.34, 0.08, 20), trimMat);
  hem.position.y = 0.72;
  boy.add(hem);

  // Legs
  const pantMat = new THREE.MeshStandardMaterial({{ color: 0x161b24, roughness: 0.85 }});
  const leftLeg = new THREE.Mesh(new THREE.CapsuleGeometry(0.11, 0.48, 8, 14), pantMat);
  leftLeg.position.set(-0.15, 0.35, 0);
  const rightLeg = leftLeg.clone(); rightLeg.position.x = 0.15;
  boy.add(leftLeg, rightLeg);

  // Arms
  const leftArmPivot = new THREE.Group(); leftArmPivot.position.set(-0.38, 1.35, 0);
  const armGeo = new THREE.CapsuleGeometry(0.085, 0.46, 8, 14);
  const leftArm = new THREE.Mesh(armGeo, hoodieMat); leftArm.position.y = -0.25;
  const leftHand = new THREE.Mesh(new THREE.SphereGeometry(0.08, 14, 14), skinMat); leftHand.position.y = -0.54;
  leftArmPivot.add(leftArm, leftHand);

  const rightArmPivot = new THREE.Group(); rightArmPivot.position.set(0.38, 1.35, 0);
  const rightArm = new THREE.Mesh(armGeo, hoodieMat); rightArm.position.y = -0.25;
  const rightHand = new THREE.Mesh(new THREE.SphereGeometry(0.08, 14, 14), skinMat); rightHand.position.y = -0.54;
  rightArmPivot.add(rightArm, rightHand);
  boy.add(leftArmPivot, rightArmPivot);

  // Head + Pixar-like eyes + layered hair tufts
  const headPivot = new THREE.Group();
  headPivot.position.set(0, 1.78, 0.02);
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.31, 24, 24), skinMat);
  head.scale.set(0.96, 1.04, 1.0);
  head.castShadow = true;
  headPivot.add(head);

  // Nose & ears
  const nose = new THREE.Mesh(new THREE.SphereGeometry(0.055, 12, 12), skinMat);
  nose.position.set(0, -0.02, 0.30);
  headPivot.add(nose);
  for (const s of [-1, 1]) {{
    const ear = new THREE.Mesh(new THREE.SphereGeometry(0.075, 12, 12), skinMat);
    ear.position.set(s * 0.30, -0.02, -0.02);
    ear.scale.set(0.55, 1.0, 0.8);
    headPivot.add(ear);
  }}

  // Expressive Eyes
  const eyeGroups = [];
  for (const s of [-1, 1]) {{
    const eg = new THREE.Group();
    eg.position.set(s * 0.11, 0.03, 0.25);
    const sclera = new THREE.Mesh(new THREE.SphereGeometry(0.068, 16, 16), eyeWhite);
    sclera.scale.set(1.0, 1.15, 0.6);
    const iris = new THREE.Mesh(new THREE.SphereGeometry(0.042, 14, 14), irisMat);
    iris.position.set(0, 0, 0.026);
    const pupil = new THREE.Mesh(new THREE.SphereGeometry(0.024, 12, 12), pupilMat);
    pupil.position.set(0, 0, 0.044);
    const glint = new THREE.Mesh(new THREE.SphereGeometry(0.011, 8, 8), eyeWhite);
    glint.position.set(-0.014, 0.018, 0.058);
    eg.add(sclera, iris, pupil, glint);
    headPivot.add(eg);
    eyeGroups.push(eg);
  }}

  // Layered hair dome + sculpted curved locks + eyebrows
  const hairCap = new THREE.Mesh(new THREE.SphereGeometry(0.328, 24, 20, 0, Math.PI*2, 0, Math.PI*0.64), hairMat);
  hairCap.position.set(0, 0.04, -0.02);
  hairCap.rotation.x = -0.28;
  headPivot.add(hairCap);
  for (let i = 0; i < 11; i++) {{
    const a = -1.35 + (i / 10) * 2.7;
    const pts = [
      new THREE.Vector3(Math.sin(a)*0.12, 0.24, Math.cos(a)*0.10),
      new THREE.Vector3(Math.sin(a)*0.24, 0.28 + (i%2)*0.04, Math.cos(a)*0.22),
      new THREE.Vector3(Math.sin(a)*0.30, 0.12 + (i%3)*0.03, Math.cos(a)*0.29),
    ];
    const lock = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 8, 0.045, 8, false), hairMat);
    headPivot.add(lock);
  }}
  for (const s of [-1, 1]) {{
    const brow = new THREE.Mesh(new THREE.CapsuleGeometry(0.018, 0.08, 4, 8), hairMat);
    brow.position.set(s * 0.11, 0.125, 0.265);
    brow.rotation.z = Math.PI * 0.5 - s * 0.15;
    headPivot.add(brow);
  }}

  boy.add(headPivot);
  boy.userData = {{ headPivot, leftArmPivot, rightArmPivot, leftLeg, rightLeg, eyeGroups }};
  return boy;
}}

function buildCrystalStarSprite() {{
  const g = new THREE.Group();
  const glass = new THREE.Mesh(
    new THREE.IcosahedronGeometry(0.36, 1),
    new THREE.MeshPhysicalMaterial({{
      color: 0xcbeafe, metalness: 0.06, roughness: 0.08, transmission: 0.78, thickness: 0.7,
      ior: 1.48, clearcoat: 1.0, iridescence: 0.75, transparent: true, opacity: 0.62, flatShading: true
    }})
  );
  const starMat = new THREE.MeshStandardMaterial({{
    color: 0xffd166, emissive: 0xff9f1c, emissiveIntensity: 1.25, roughness: 0.2
  }});
  const starA = new THREE.Mesh(new THREE.OctahedronGeometry(0.20, 0), starMat);
  starA.scale.set(0.45, 1.35, 0.45);
  const starB = new THREE.Mesh(new THREE.OctahedronGeometry(0.20, 0), starMat);
  starB.scale.set(1.35, 0.45, 0.45);

  const wingMat = new THREE.MeshPhysicalMaterial({{
    color: 0xbae6fd, emissive: 0x0284c7, emissiveIntensity: 0.35, roughness: 0.12,
    transmission: 0.55, clearcoat: 1.0, transparent: true, opacity: 0.75, flatShading: true
  }});
  const wings = [];
  for (const s of [-1, 1]) {{
    const wg = new THREE.Group();
    wg.position.set(s * 0.34, 0.08, -0.05);
    for (let k = 0; k < 2; k++) {{
      const blade = new THREE.Mesh(new THREE.ConeGeometry(0.085, 0.38 - k*0.1, 6), wingMat);
      blade.rotation.z = -s * (0.85 + k*0.42);
      blade.position.set(s * 0.16, 0.08 - k*0.12, 0);
      wg.add(blade);
    }}
    g.add(wg);
    wings.push(wg);
  }}
  const haloLight = new THREE.PointLight(0xffcf56, 2.2, 6.5);
  g.add(glass, starA, starB, haloLight);
  g.userData = {{ wings, starA, starB }};
  return g;
}}

let renderSceneAt = (t, p) => {{}};
const loader = new FontLoader();
let loadedFont = null;

async function initScene() {{
  if (TEMPLATE === 'studio_logo_convergence' || TEMPLATE === 'threejs_webgl' || TEMPLATE === 'kinetic_typography') {{
    const fontResp = await fetch('/node_modules/three/examples/fonts/helvetiker_bold.typeface.json');
    loadedFont = loader.parse(await fontResp.json());

    // Reflective cracked-marble studio floor
    const marbleTex = makeMarbleTexture();
    const reflector = new Reflector(new THREE.PlaneGeometry(32, 32), {{
      clipBias: 0.003, textureWidth: W, textureHeight: H, color: 0x303645
    }});
    reflector.rotation.x = -Math.PI / 2;
    reflector.position.y = -1.85;
    scene.add(reflector);

    const floorOverlay = new THREE.Mesh(
      new THREE.PlaneGeometry(32, 32),
      new THREE.MeshStandardMaterial({{ map: marbleTex, transparent: true, opacity: 0.72, roughness: 0.25, metalness: 0.35 }})
    );
    floorOverlay.rotation.x = -Math.PI / 2;
    floorOverlay.position.y = -1.84;
    scene.add(floorOverlay);

    // Volumetric Studio God-Rays
    const ray1 = buildVolumetricCone(0xf6c478, 0.11, 5.2, 16, new THREE.Vector3(-3.5, 4.8, -3.0), -0.38);
    const ray2 = buildVolumetricCone(0xd946ef, 0.08, 4.6, 15, new THREE.Vector3(3.8, 4.6, -2.5), 0.35);
    const ray3 = buildVolumetricCone(0x38bdf8, 0.07, 4.0, 14, new THREE.Vector3(0, 5.5, -4.0), 0.0);
    scene.add(ray1, ray2, ray3);

    // Studio Lighting
    const keyL = new THREE.SpotLight(0xffe1b5, 48, 30, Math.PI / 4, 0.65);
    keyL.position.set(4.5, 6.5, 5.5);
    const rimL = new THREE.PointLight(0xe879f9, 24, 18);
    rimL.position.set(-4.5, 2.5, -2.0);
    const fillL = new THREE.PointLight(0x38bdf8, 16, 18);
    fillL.position.set(3.5, 0.5, 3.5);
    scene.add(keyL, rimL, fillL);

    // 3 Iridescent Glass Cards (converging Act I -> Act II)
    const cardMatDefs = [
      {{ color: 0xffd194, iridescence: 0.9, emissive: 0x92400e }},
      {{ color: 0xf472b6, iridescence: 1.0, emissive: 0x701a75 }},
      {{ color: 0xe0f2fe, iridescence: 1.0, emissive: 0x0e7490 }},
    ];
    const cards = cardMatDefs.map((d, i) => {{
      const grp = new THREE.Group();
      const cardGeo = new THREE.BoxGeometry(1.55, 2.35, 0.08);
      const card = new THREE.Mesh(
        cardGeo,
        new THREE.MeshPhysicalMaterial({{
          color: d.color, metalness: 0.25, roughness: 0.08, clearcoat: 1.0,
          iridescence: d.iridescence, transmission: 0.55, transparent: true, opacity: 0.92,
          emissive: d.emissive, emissiveIntensity: 0.35
        }})
      );
      const rim = new THREE.LineSegments(
        new THREE.EdgesGeometry(cardGeo),
        new THREE.LineBasicMaterial({{ color: d.color }})
      );
      grp.add(card, rim);
      scene.add(grp);
      return grp;
    }});

    // Fluid Gold & Magenta Liquid Ribbons
    function makeSpiralRibbon(radius, turns, colorHex, phase) {{
      const pts = [];
      for (let i = 0; i <= 48; i++) {{
        const u = i / 48;
        const a = u * Math.PI * 2 * turns + phase;
        const r = radius * (0.75 + 0.35 * Math.sin(u * Math.PI));
        pts.push(new THREE.Vector3(Math.cos(a) * r, (u - 0.5) * 3.4, Math.sin(a) * r));
      }}
      const curve = new THREE.CatmullRomCurve3(pts);
      const geo = new THREE.TubeGeometry(curve, 96, 0.075, 16, false);
      const mat = new THREE.MeshPhysicalMaterial({{
        color: colorHex, metalness: 0.85, roughness: 0.08, clearcoat: 1.0,
        iridescence: 0.8, emissive: colorHex, emissiveIntensity: 0.35
      }});
      return new THREE.Mesh(geo, mat);
    }}
    const goldRibbon = makeSpiralRibbon(2.65, 1.35, 0xfbbf24, 0.0);
    const magRibbon = makeSpiralRibbon(2.55, 1.35, 0xe879f9, Math.PI);
    const ribbonGroup = new THREE.Group();
    ribbonGroup.add(goldRibbon, magRibbon);
    scene.add(ribbonGroup);

    // 3D Extruded Metallic Logo Group
    const logoGroup = new THREE.Group();
    const topGeo = new TextGeometry('DOS AI', {{
      font: loadedFont, size: 0.82, depth: 0.22, curveSegments: 10,
      bevelEnabled: true, bevelThickness: 0.04, bevelSize: 0.03, bevelSegments: 4
    }});
    topGeo.center();
    const topMat = new THREE.MeshPhysicalMaterial({{
      color: 0xfde68a, metalness: 0.92, roughness: 0.12, clearcoat: 1.0,
      iridescence: 0.6, emissive: 0xb45309, emissiveIntensity: 0.28
    }});
    const topText = new THREE.Mesh(topGeo, topMat);
    topText.position.y = 0.55;

    const subTextStr = TITLE && TITLE.length <= 22 ? TITLE.toUpperCase() : 'STORYCRAFT';
    const botGeo = new TextGeometry(subTextStr, {{
      font: loadedFont, size: 0.44, depth: 0.14, curveSegments: 8,
      bevelEnabled: true, bevelThickness: 0.025, bevelSize: 0.02, bevelSegments: 3
    }});
    botGeo.center();
    const botMat = new THREE.MeshPhysicalMaterial({{
      color: 0xf9a8d4, metalness: 0.88, roughness: 0.14, clearcoat: 1.0,
      emissive: 0xa21caf, emissiveIntensity: 0.42
    }});
    const botText = new THREE.Mesh(botGeo, botMat);
    botText.position.y = -0.35;

    // Pen nib / crest emblem
    const nib = new THREE.Mesh(
      new THREE.ConeGeometry(0.28, 0.72, 4),
      new THREE.MeshPhysicalMaterial({{ color: 0xf59e0b, metalness: 0.95, roughness: 0.1, emissive: 0xf59e0b, emissiveIntensity: 0.65 }})
    );
    nib.rotation.z = Math.PI;
    nib.position.y = -1.12;
    logoGroup.add(topText, botText, nib);
    scene.add(logoGroup);

    // Floating Golden & Crystal Droplets / Sparks
    const pCount = 140;
    const pGeo = new THREE.BufferGeometry();
    const pPos = new Float32Array(pCount * 3);
    const pMeta = [];
    for (let i = 0; i < pCount; i++) {{
      const a = (i * 2.39996);
      const r = 1.2 + (i % 9) * 0.42;
      const y = ((i % 17) - 8) * 0.35;
      pMeta.push({{ a, r, y, spd: 0.4 + (i % 5) * 0.22 }});
      pPos[i*3] = Math.cos(a)*r; pPos[i*3+1] = y; pPos[i*3+2] = Math.sin(a)*r;
    }}
    pGeo.setAttribute('position', new THREE.BufferAttribute(pPos, 3));
    const pMat = new THREE.PointsMaterial({{ color: 0xffe4a0, size: 0.09, transparent: true, opacity: 0.9, blending: THREE.AdditiveBlending }});
    const particles = new THREE.Points(pGeo, pMat);
    scene.add(particles);

    renderSceneAt = (t, p) => {{
      // Act I (0-0.38): Glass cards orbit & accelerate inward
      // Act II (0.38-0.68): Cards converge & dissolve into liquid swirl
      // Act III (0.68-1.0): 3D Logo erupts out of swirl & settles with orbiting ribbons
      const converge = easeInOut(smoothstep(0.18, 0.56, p));
      const logoIn = easeOutCubic(smoothstep(0.45, 0.72, p));

      cards.forEach((c, idx) => {{
        const baseA = (idx * Math.PI * 2 / 3) + p * Math.PI * 2.8;
        const rad = (1.0 - converge) * 3.4;
        c.position.set(Math.cos(baseA) * rad, Math.sin(baseA * 1.4 + idx) * (1.0 - converge) * 1.1, Math.sin(baseA) * rad);
        c.rotation.set(0.25 * Math.sin(p * 6 + idx), baseA + Math.PI * 0.5, 0.18 * Math.cos(p * 5 + idx));
        const sc = Math.max(0.001, 1.0 - smoothstep(0.42, 0.58, p));
        c.scale.setScalar(sc);
        c.visible = sc > 0.02;
      }});

      ribbonGroup.rotation.y = p * Math.PI * 3.5;
      ribbonGroup.rotation.z = Math.sin(p * Math.PI * 2) * 0.22;
      const ribScale = 0.35 + 0.85 * Math.sin(Math.min(1, p * 1.35) * Math.PI * 0.65);
      ribbonGroup.scale.setScalar(ribScale);

      logoGroup.visible = logoIn > 0.01;
      logoGroup.scale.setScalar(0.35 + 0.65 * logoIn);
      logoGroup.position.z = (1 - logoIn) * -3.0;
      logoGroup.rotation.y = (1 - logoIn) * 0.9 + Math.sin(p * Math.PI * 2) * 0.08;

      const arr = pGeo.attributes.position.array;
      for (let i = 0; i < pCount; i++) {{
        const m = pMeta[i];
        const ang = m.a + p * Math.PI * 2 * m.spd;
        const burst = 1.0 + 0.55 * Math.sin(smoothstep(0.45, 0.85, p) * Math.PI);
        arr[i*3] = Math.cos(ang) * m.r * burst;
        arr[i*3+1] = m.y + Math.sin(p * 8 + i) * 0.25;
        arr[i*3+2] = Math.sin(ang) * m.r * burst;
      }}
      pGeo.attributes.position.needsUpdate = true;

      // Dynamic Camera Choreography
      const camAng = -0.35 + p * 0.72;
      const camDist = 8.4 - 2.6 * smoothstep(0.0, 0.65, p) + 0.8 * smoothstep(0.7, 1.0, p);
      camera.position.set(Math.sin(camAng) * camDist * 0.55, 1.35 - 0.85 * smoothstep(0.1, 0.7, p), Math.cos(camAng) * camDist);
      camera.lookAt(0, 0.05, 0);

      ray1.rotation.z = -0.38 + Math.sin(p * 4) * 0.06;
      ray2.rotation.z = 0.35 - Math.cos(p * 4) * 0.06;

      hctx.clearRect(0, 0, W, H);
      // Clean subtle cinematic subtitle bar in Act III
      if (p > 0.65 && SUBTITLE) {{
        hctx.save();
        hctx.globalAlpha = smoothstep(0.65, 0.78, p);
        hctx.fillStyle = 'rgba(248, 250, 252, 0.86)';
        hctx.font = `600 ${{Math.round(H * 0.028)}}px 'Segoe UI', sans-serif`;
        hctx.textAlign = 'center';
        hctx.fillText(SUBTITLE.slice(0, 64), W * 0.5, H * 0.90);
        hctx.restore();
      }}
    }};
  }} else if (TEMPLATE === 'ancient_gate_story') {{
    scene.background = new THREE.Color(0x0b151a);
    scene.fog = new THREE.FogExp2(0x102026, 0.048);

    const stoneTex = makeStoneTexture();
    const stoneMat = new THREE.MeshStandardMaterial({{ map: stoneTex, roughness: 0.85, metalness: 0.08 }});
    const darkStoneMat = new THREE.MeshStandardMaterial({{ color: 0x1e282a, roughness: 0.9 }});
    const mossMat = new THREE.MeshStandardMaterial({{ color: 0x2f5e34, roughness: 0.85 }});

    // Flagstone courtyard floor
    const floor = new THREE.Mesh(new THREE.PlaneGeometry(36, 36), stoneMat);
    floor.rotation.x = -Math.PI / 2;
    floor.receiveShadow = true;
    scene.add(floor);

    // Side temple walls + hanging vines
    for (const s of [-1, 1]) {{
      const wall = new THREE.Mesh(new THREE.BoxGeometry(1.4, 8, 20), stoneMat);
      wall.position.set(s * 5.2, 4, -2);
      scene.add(wall);
      for (let v = 0; v < 5; v++) {{
        const vine = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.02, 2.5 + (v%2), 6), mossMat);
        vine.position.set(s * 4.3, 6.2 - (v%2)*0.4, -5 + v * 2.2);
        scene.add(vine);
      }}
    }}

    // Back masonry wall + Stone Archway Frame + Twin Opening Stone Doors
    const backL = new THREE.Mesh(new THREE.BoxGeometry(4.2, 8.5, 1.2), stoneMat); backL.position.set(-4.3, 4.25, -4.5);
    const backR = new THREE.Mesh(new THREE.BoxGeometry(4.2, 8.5, 1.2), stoneMat); backR.position.set(4.3, 4.25, -4.5);
    const backTop = new THREE.Mesh(new THREE.BoxGeometry(12, 3.2, 1.2), stoneMat); backTop.position.set(0, 7.2, -4.5);
    scene.add(backL, backR, backTop);

    // Carved Arch Runes (9 glowing segments)
    const archRunes = [];
    for (let i = 0; i < 9; i++) {{
      const ang = Math.PI * (0.12 + 0.76 * (i / 8));
      const rMat = new THREE.MeshStandardMaterial({{
        color: 0x475569, emissive: 0xffb703, emissiveIntensity: 0.05, roughness: 0.5
      }});
      const block = new THREE.Mesh(new THREE.BoxGeometry(0.55, 0.72, 1.35), stoneMat);
      block.position.set(Math.cos(ang) * 2.65, 2.4 + Math.sin(ang) * 2.65, -4.4);
      block.rotation.z = ang - Math.PI / 2;
      const runeGlyph = new THREE.Mesh(new THREE.OctahedronGeometry(0.18, 0), rMat);
      runeGlyph.position.set(Math.cos(ang) * 2.65, 2.4 + Math.sin(ang) * 2.65, -3.68);
      runeGlyph.scale.set(0.9, 1.3, 0.4);
      scene.add(block, runeGlyph);
      archRunes.push(rMat);
    }}

    // Twin Heavy Stone Doors (hinged left & right)
    const doorLeftPivot = new THREE.Group(); doorLeftPivot.position.set(-2.15, 0, -4.4);
    const doorL = new THREE.Mesh(new THREE.BoxGeometry(2.12, 4.8, 0.45), darkStoneMat); doorL.position.x = 1.06; doorL.position.y = 2.4;
    doorLeftPivot.add(doorL);

    const doorRightPivot = new THREE.Group(); doorRightPivot.position.set(2.15, 0, -4.4);
    const doorR = new THREE.Mesh(new THREE.BoxGeometry(2.12, 4.8, 0.45), darkStoneMat); doorR.position.x = -1.06; doorR.position.y = 2.4;
    doorRightPivot.add(doorR);
    scene.add(doorLeftPivot, doorRightPivot);

    // Golden Sanctuary Chamber behind gate
    const chamberCore = new THREE.Mesh(
      new THREE.IcosahedronGeometry(1.0, 2),
      new THREE.MeshStandardMaterial({{ color: 0xfde047, emissive: 0xd97706, emissiveIntensity: 1.45, roughness: 0.25 }})
    );
    chamberCore.position.set(0, 2.4, -8.5);
    const chamberLight = new THREE.PointLight(0xffb703, 0.0, 20);
    chamberLight.position.set(0, 2.6, -7.0);
    const gateRays = buildVolumetricCone(0xffd166, 0.0, 3.8, 10.0, new THREE.Vector3(0, 2.5, -5.0), 0);
    gateRays.rotation.x = Math.PI / 2;
    scene.add(chamberCore, chamberLight, gateRays);

    // Overhead cool temple moonlight + volumetric shaft
    const moonLight = new THREE.DirectionalLight(0x8be9fd, 2.2);
    moonLight.position.set(2, 9, 5);
    const topCone = buildVolumetricCone(0x7dd3fc, 0.07, 4.2, 12, new THREE.Vector3(0, 5.5, -2.0), 0.12);
    scene.add(moonLight, topCone);

    // Hero Boy & Crystal Star Sprite
    const boy = buildArticulatedBoy(0x1f242d, 0xf97316);
    scene.add(boy);
    const sprite = buildCrystalStarSprite();
    scene.add(sprite);

    // Magic energy beam mesh (dynamic curve in Act II)
    const beamMat = new THREE.MeshBasicMaterial({{ color: 0xffe066, transparent: true, opacity: 0.0, blending: THREE.AdditiveBlending }});
    const beamMesh = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.05, 1.0, 8), beamMat);
    scene.add(beamMesh);

    // Golden magic particles
    const pCount = 120;
    const pGeo = new THREE.BufferGeometry();
    const pPos = new Float32Array(pCount * 3);
    pGeo.setAttribute('position', new THREE.BufferAttribute(pPos, 3));
    const pCloud = new THREE.Points(pGeo, new THREE.PointsMaterial({{ color: 0xffd166, size: 0.085, transparent: true, opacity: 0.85, blending: THREE.AdditiveBlending }}));
    scene.add(pCloud);

    renderSceneAt = (t, p) => {{
      // Act I (0-0.30): Boy walks into temple courtyard with Sprite hovering nearby
      // Act II (0.30-0.62): Sprite flies up to keystone rune & channels golden magic beam; runes ignite
      // Act III (0.62-1.0): Heavy twin stone doors swing open; golden light floods out; camera pushes into sanctuary
      const walkProg = smoothstep(0.0, 0.30, p);
      const beamProg = smoothstep(0.32, 0.62, p);
      const gateOpen = easeInOut(smoothstep(0.58, 0.88, p));

      boy.position.set(-1.15 + walkProg * 0.25, 0, 1.8 - walkProg * 2.4);
      boy.rotation.y = Math.PI + 0.32 * (1.0 - smoothstep(0.25, 0.45, p));
      const walkCycle = walkProg < 0.98 ? p * Math.PI * 16 : 0;
      boy.userData.leftLeg.rotation.x = Math.sin(walkCycle) * 0.45;
      boy.userData.rightLeg.rotation.x = -Math.sin(walkCycle) * 0.45;
      boy.userData.leftArmPivot.rotation.x = -Math.sin(walkCycle) * 0.35;
      boy.userData.rightArmPivot.rotation.x = Math.sin(walkCycle) * 0.35;
      boy.userData.headPivot.rotation.x = 0.25 * smoothstep(0.28, 0.55, p);

      // Blink every ~2s
      const blink = (Math.floor(t * 24) % 48) < 2 ? 0.1 : 1.0;
      boy.userData.eyeGroups.forEach(eg => {{ eg.scale.y = blink; }});

      // Crystal Star Sprite flight
      const sx = 1.05 - 0.45 * smoothstep(0.25, 0.55, p) + Math.sin(t * 3.1) * 0.18;
      const sy = 1.85 + 1.05 * smoothstep(0.25, 0.55, p) + Math.cos(t * 4.2) * 0.14;
      const sz = 0.65 - 2.35 * smoothstep(0.25, 0.55, p);
      sprite.position.set(sx, sy, sz);
      sprite.userData.wings[0].rotation.y = Math.sin(t * 14) * 0.45;
      sprite.userData.wings[1].rotation.y = -Math.sin(t * 14) * 0.45;
      sprite.userData.starA.rotation.z = t * 1.8;
      sprite.userData.starB.rotation.z = t * 1.8;

      // Magic Beam connecting sprite to keystone rune (0, 5.05, -3.68)
      const beamActive = Math.sin(beamProg * Math.PI);
      beamMat.opacity = beamActive * 0.92;
      if (beamActive > 0.02) {{
        const start = sprite.position.clone();
        const end = new THREE.Vector3(0, 5.05, -3.68);
        const mid = start.clone().lerp(end, 0.5);
        beamMesh.position.copy(mid);
        beamMesh.scale.set(1 + beamActive, start.distanceTo(end), 1 + beamActive);
        beamMesh.lookAt(end);
        beamMesh.rotateX(Math.PI / 2);
      }}

      // Ignite arch runes sequentially
      archRunes.forEach((rm, idx) => {{
        const distCenter = Math.abs(idx - 4) / 4.0;
        const lit = smoothstep(0.36 + distCenter * 0.18, 0.50 + distCenter * 0.18, p);
        rm.emissiveIntensity = 0.08 + lit * 4.5;
      }});

      // Swing open twin stone doors + golden light burst
      doorLeftPivot.rotation.y = -gateOpen * Math.PI * 0.48;
      doorRightPivot.rotation.y = gateOpen * Math.PI * 0.48;
      chamberLight.intensity = gateOpen * 12.0;
      gateRays.material.uniforms.uOpacity.value = gateOpen * 0.28;
      chamberCore.rotation.y = t * 1.2;

      // Swirling particles
      const arr = pGeo.attributes.position.array;
      for (let i = 0; i < pCount; i++) {{
        const ang = i * 0.6 + t * 1.3;
        const rad = 0.3 + ((i % 12) * 0.28);
        arr[i*3] = sprite.position.x + Math.cos(ang) * rad * (1 + beamActive * 0.8);
        arr[i*3+1] = sprite.position.y + Math.sin(t * 2 + i) * 0.75;
        arr[i*3+2] = sprite.position.z + Math.sin(ang) * rad;
      }}
      pGeo.attributes.position.needsUpdate = true;

      // Multi-shot continuous camera choreography (no repetitive static frame!)
      if (p < 0.35) {{
        const u = p / 0.35;
        camera.position.set(-2.4 + u * 1.1, 2.3 - u * 0.3, 5.8 - u * 2.2);
        camera.lookAt(0, 1.9, -2.5);
      }} else if (p < 0.65) {{
        const u = (p - 0.35) / 0.30;
        camera.position.set(-1.3 + u * 1.3, 2.0 + u * 0.6, 3.6 - u * 1.8);
        camera.lookAt(0, 2.6 + u * 0.8, -3.8);
      }} else {{
        const u = (p - 0.65) / 0.35;
        camera.position.set(0, 2.6 - u * 0.3, 1.8 - u * 5.2);
        camera.lookAt(0, 2.4, -8.5);
      }}

      hctx.clearRect(0, 0, W, H);
    }};
  }} else if (TEMPLATE === 'study_orb_story') {{
    scene.background = new THREE.Color(0x0b0a09);
    scene.fog = new THREE.FogExp2(0x110e0b, 0.06);

    const woodTex = makeWoodTexture();
    const desk = new THREE.Mesh(
      new THREE.BoxGeometry(10, 0.4, 6),
      new THREE.MeshStandardMaterial({{ map: woodTex, roughness: 0.32, metalness: 0.08 }})
    );
    desk.position.set(0, -0.2, 0);
    scene.add(desk);

    // Cut-crystal faceted glass tumbler
    const tumbler = new THREE.Mesh(
      new THREE.CylinderGeometry(0.42, 0.34, 1.05, 12, 1, false),
      new THREE.MeshPhysicalMaterial({{
        color: 0xffffff, transmission: 0.92, roughness: 0.05, metalness: 0.02,
        ior: 1.52, thickness: 0.5, clearcoat: 1.0, flatShading: true
      }})
    );
    tumbler.position.set(0.85, 0.53, 0.65);
    scene.add(tumbler);

    // Overhead warm pendant desk lamp + spotlight cone
    const shade = new THREE.Mesh(
      new THREE.ConeGeometry(0.85, 0.65, 24, 1, true),
      new THREE.MeshStandardMaterial({{ color: 0x1e2228, roughness: 0.4, metalness: 0.6, side: THREE.DoubleSide }})
    );
    shade.position.set(1.3, 3.1, 0.2);
    const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.22, 16, 16), new THREE.MeshBasicMaterial({{ color: 0xffe69c }}));
    bulb.position.set(1.3, 2.95, 0.2);
    const lampLight = new THREE.SpotLight(0xffd28e, 14, 14, Math.PI / 3.2, 0.65);
    lampLight.position.set(1.3, 2.95, 0.2);
    const fillL = new THREE.PointLight(0x60a5fa, 3.5, 10);
    fillL.position.set(-2.5, 1.5, 2.5);
    const lampCone = buildVolumetricCone(0xffd28e, 0.16, 2.4, 3.6, new THREE.Vector3(1.3, 1.3, 0.2), 0);
    scene.add(shade, bulb, lampLight, fillL, lampCone);

    const boy = buildArticulatedBoy(0x28322e, 0x3b4942);
    boy.position.set(-0.95, -0.85, -0.4);
    boy.rotation.y = 0.52;
    scene.add(boy);

    const orb = buildCrystalStarSprite();
    orb.position.set(0.82, 1.65, 0.55);
    scene.add(orb);

    renderSceneAt = (t, p) => {{
      orb.position.y = 1.65 + Math.sin(t * 2.2) * 0.12;
      orb.userData.starA.rotation.z = t * 1.5;
      orb.userData.starB.rotation.z = t * 1.5;
      orb.userData.wings.forEach(w => w.visible = false);

      boy.userData.headPivot.rotation.x = -0.1 + 0.12 * Math.sin(p * Math.PI);
      boy.userData.headPivot.rotation.y = 0.25;
      const blink = (Math.floor(t * 24) % 48) < 2 ? 0.1 : 1.0;
      boy.userData.eyeGroups.forEach(eg => {{ eg.scale.y = blink; }});

      const angle = 0.18 - p * 0.42;
      const dist = 3.9 - p * 0.95;
      camera.position.set(Math.sin(angle) * dist, 1.55 + Math.sin(p * Math.PI) * 0.2, Math.cos(angle) * dist);
      camera.lookAt(0.1, 1.05, 0.2);
      hctx.clearRect(0, 0, W, H);
    }};
  }} else {{
    // HUD / Infographic / Explainer WebGL mode (used by Hybrid Reality HUD or Explainers)
    const grp = new THREE.Group();
    const ringMat = new THREE.MeshPhysicalMaterial({{ color: PAL[1], emissive: PAL[1], emissiveIntensity: 0.7, metalness: 0.7, roughness: 0.2 }});
    const r1 = new THREE.Mesh(new THREE.TorusGeometry(1.5, 0.035, 12, 64), ringMat);
    const r2 = new THREE.Mesh(new THREE.TorusGeometry(1.15, 0.025, 12, 64), new THREE.MeshPhysicalMaterial({{ color: PAL[2], emissive: PAL[2], emissiveIntensity: 0.8 }}));
    grp.add(r1, r2);
    if (TEMPLATE === 'hud_overlay') {{ grp.position.set(2.3, 0.2, 0); grp.scale.setScalar(0.65); }}
    scene.add(grp);
    const dl = new THREE.DirectionalLight(0xffffff, 2.0); dl.position.set(2, 4, 5); scene.add(dl);

    renderSceneAt = (t, p) => {{
      r1.rotation.x = 0.55 + p * Math.PI; r1.rotation.y = p * Math.PI * 2;
      r2.rotation.y = -p * Math.PI * 2.5; r2.rotation.z = p * Math.PI;
      camera.position.set(0, 0.2, 5.4); camera.lookAt(0, 0, 0);

      hctx.clearRect(0, 0, W, H);
      const enter = easeOutCubic(Math.min(1, p * 2.2));
      hctx.save();
      hctx.globalAlpha = enter;
      hctx.fillStyle = PAL[3];
      hctx.font = `800 ${{Math.round(H * 0.056)}}px 'Segoe UI', sans-serif`;
      hctx.textAlign = TEMPLATE === 'hud_overlay' ? 'left' : 'center';
      const tx = TEMPLATE === 'hud_overlay' ? W * 0.06 : W * 0.5;
      const ty = TEMPLATE === 'hud_overlay' ? H * 0.16 : H * 0.20;
      hctx.fillText(TITLE, tx, ty);
      hctx.fillStyle = PAL[1];
      hctx.font = `500 ${{Math.round(H * 0.028)}}px 'Segoe UI', sans-serif`;
      hctx.fillText(SUBTITLE, tx, ty + Math.round(H * 0.055));
      hctx.restore();
    }};
  }}
  window.__THREE_READY = true;
}}

window.__renderAtTime = function(t, p) {{
  renderSceneAt(t, p);
  if (TRANSPARENT) {{
    renderer.render(scene, camera);
  }} else {{
    composer.render();
  }}
}};

initScene().then(() => {{
  window.__renderAtTime(0, 0);
}});
</script>
</body>
</html>"""


def _pil_fallback_frames(
    output_dir: Path,
    template: str,
    title: str,
    subtitle: str,
    width: int,
    height: int,
    fps: int,
    duration_sec: float,
    palette: Sequence[str],
    transparent: bool,
) -> List[Path]:
    pal = list(palette) if palette else ["#0B1120", "#38BDF8", "#F59E0B", "#F8FAFC"]
    while len(pal) < 4:
        pal.append(pal[-1])

    def _rgb(hx: str) -> tuple[int, int, int]:
        h = hx.lstrip("#")
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)) if len(h) == 6 else (56, 189, 248)

    bg, c1, c2, c3 = _rgb(pal[0]), _rgb(pal[1]), _rgb(pal[2]), _rgb(pal[3])
    try:
        font_title = ImageFont.truetype("arialbd.ttf", max(20, int(height * 0.07)))
        font_sub = ImageFont.truetype("arial.ttf", max(14, int(height * 0.036)))
    except Exception:
        font_title = ImageFont.load_default()
        font_sub = ImageFont.load_default()

    total_frames = max(1, int(round(duration_sec * fps)))
    paths: List[Path] = []
    for idx in range(total_frames):
        p = idx / max(1, total_frames - 1)
        enter = 1.0 - (1.0 - min(1.0, p * 2.2)) ** 3
        img = Image.new("RGBA", (width, height), (0, 0, 0, 0) if transparent else bg + (255,))
        draw = ImageDraw.Draw(img, "RGBA")
        cx, cy = width // 2, height // 2
        rad = int(min(width, height) * 0.28)
        ang_off = int(p * 360)
        draw.arc((cx - rad, cy - rad, cx + rad, cy + rad), start=ang_off, end=ang_off + 240, fill=c1 + (130,), width=4)
        draw.text((int(width * 0.1), int(height * 0.42)), title, fill=c3 + (int(255 * enter),), font=font_title)
        draw.text((int(width * 0.1), int(height * 0.54)), subtitle, fill=c1 + (int(240 * enter),), font=font_sub)
        fpath = output_dir / f"frame_{idx + 1:05d}.png"
        img.save(fpath, format="PNG")
        paths.append(fpath)
    return paths


class WebMotionAdapter(SoftwareAdapter):
    """Three.js PBR + Theatre.js + SVG.js headless Chromium renderer with PIL fallback."""

    adapter_id = "web_motion"
    name = "Three.js / WebGL PBR & Motion Graphics (Chromium)"
    category = "motion_graphics_webgl"

    def probe(self) -> AdapterStatus:
        exe = find_chromium_exe()
        pw_ok = False
        try:
            import playwright  # noqa: F401

            pw_ok = True
        except Exception:
            pw_ok = False

        three_ok = _has_three_runtime()
        native = bool(exe and pw_ok)
        caps = [
            AdapterCapability(
                name="studio_logo_convergence",
                description="Three.js PBR metallic/glass 3D text, reflective marble floor, iridescent cards & fluid ribbons",
                supported_formats=["png", "html"],
                native_execution=native and three_ok,
            ),
            AdapterCapability(
                name="ancient_gate_story",
                description="Continuous multi-act Three.js 3D boy, crystal star sprite, stone runes & gate opening",
                supported_formats=["png", "html"],
                native_execution=native and three_ok,
            ),
            AdapterCapability(
                name="study_orb_story",
                description="Continuous Three.js 3D study desk, cut-crystal glass, warm lamp & orb scene",
                supported_formats=["png", "html"],
                native_execution=native and three_ok,
            ),
        ]
        return AdapterStatus(
            adapter_id=self.adapter_id,
            name=self.name,
            category=self.category,
            available=True,
            execution_mode="native" if native else "fallback",
            executable_path=str(exe) if exe else None,
            version="three@0.170.0+chromium" if three_ok else "pil_fallback",
            capabilities=caps,
            notes=(
                f"Chromium + Three.js PBR WebGL ready (three_runtime={three_ok})."
                if native
                else "Chromium/Playwright unavailable; using deterministic PIL fallback."
            ),
        )

    def render_motion_frames(
        self,
        output_dir: Path | str,
        template: str = "studio_logo_convergence",
        title: str = "DOS AI STORYCRAFT",
        subtitle: str = "Multi-Agent Production Pipeline",
        width: int = 1280,
        height: int = 720,
        fps: int = 24,
        duration_sec: float = 4.0,
        palette: Optional[Sequence[str]] = None,
        metrics: Optional[List[Dict[str, Any]]] = None,
        transparent: bool = False,
        custom_prompt: Optional[str] = None,
        seed: int = 42,
    ) -> Dict[str, Any]:
        out_dir = Path(output_dir).resolve()
        out_dir.mkdir(parents=True, exist_ok=True)
        pal = list(palette) if palette else ["#090B14", "#38BDF8", "#F59E0B", "#F8FAFC"]

        runtime_root = _web_runtime_root()
        scene_id = f"scene_{abs(hash((str(out_dir), template, title, custom_prompt or ''))) % 1_000_000}"
        html_filename = f"{scene_id}.html"
        serve_dir = runtime_root if runtime_root.exists() else out_dir
        html_served = serve_dir / html_filename
        html_copy = out_dir / "motion_scene.html"

        is_dynamic_3d = template == "dynamic_prompt_3d"
        if is_dynamic_3d:
            from dos_storycraft.integrations.prompt_scene_engine import build_dynamic_threejs_html, parse_prompt_to_scene_spec

            spec = parse_prompt_to_scene_spec(custom_prompt or title, seed=seed)
            html_body = build_dynamic_threejs_html(spec, width=width, height=height, is_still=False, transparent=transparent)
        else:
            html_body = _build_threejs_studio_html(
                template=template,
                title=title,
                subtitle=subtitle,
                width=width,
                height=height,
                palette=pal,
                metrics=metrics,
                transparent=transparent,
            )
        html_copy.write_text(html_body, encoding="utf-8")
        html_served.write_text(html_body, encoding="utf-8")

        total_frames = max(1, int(round(duration_sec * fps)))
        # For fast CPU SwiftShader WebGL capture on dynamic 3D prompts, capture unique keyframes cleanly and duplicate/hold or play directly
        capture_step = max(1, int(round(fps / 10))) if (is_dynamic_3d and fps > 10) else 1
        frames: List[Path] = []
        mode = f"threejs_dynamic_3d:{spec['actor']}" if is_dynamic_3d else "threejs_webgl_chromium"
        srv: Optional[ThreadingHTTPServer] = None

        try:
            from playwright.sync_api import sync_playwright  # type: ignore

            srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(_QuietHTTPHandler, directory=str(serve_dir)))
            port = srv.server_address[1]
            threading.Thread(target=srv.serve_forever, daemon=True).start()

            with sync_playwright() as pw:
                launch_kwargs: Dict[str, Any] = {
                    "headless": True,
                    "args": [
                        "--enable-webgl",
                        "--ignore-gpu-blocklist",
                        "--use-gl=angle",
                        "--use-angle=swiftshader",
                    ],
                }
                exe = find_chromium_exe()
                if exe is not None and exe.exists():
                    launch_kwargs["executable_path"] = str(exe)

                browser = pw.chromium.launch(**launch_kwargs)
                try:
                    page = browser.new_page(viewport={"width": width, "height": height})
                    page.goto(f"http://127.0.0.1:{port}/{html_filename}", wait_until="networkidle")
                    page.wait_for_function("Boolean(window.__THREE_READY)", timeout=20000)

                    last_written: Optional[Path] = None
                    for idx in range(total_frames):
                        fpath = out_dir / f"frame_{idx + 1:05d}.png"
                        if idx % capture_step == 0 or last_written is None:
                            t_sec = idx / max(1, fps)
                            progress = idx / max(1, total_frames - 1)
                            page.evaluate(f"window.__renderAtTime({t_sec:.6f}, {progress:.6f});")
                            if transparent:
                                page.screenshot(path=str(fpath), omit_background=True)
                            elif is_dynamic_3d:
                                b64 = page.evaluate("document.querySelector('canvas').toDataURL('image/png').split(',')[1]")
                                fpath.write_bytes(base64.b64decode(b64))
                            else:
                                page.screenshot(path=str(fpath), omit_background=False)
                            last_written = fpath
                        else:
                            import shutil
                            shutil.copy2(last_written, fpath)
                        frames.append(fpath)
                finally:
                    browser.close()
        except Exception as exc:
            mode = f"pil_fallback ({type(exc).__name__}: {exc})"
            frames = _pil_fallback_frames(
                output_dir=out_dir,
                template=template,
                title=title,
                subtitle=subtitle,
                width=width,
                height=height,
                fps=fps,
                duration_sec=duration_sec,
                palette=pal,
                transparent=transparent,
            )
        finally:
            if srv is not None:
                srv.shutdown()
                srv.server_close()
            if html_served != html_copy and html_served.exists():
                html_served.unlink(missing_ok=True)

        return {
            "mode": mode,
            "html_path": str(html_copy),
            "frames": [str(f) for f in frames],
            "frame_count": len(frames),
        }
