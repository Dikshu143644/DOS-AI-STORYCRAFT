"""Prompt-Driven Dynamic 3D Scene & Articulated Actor Engine (Three.js PBR + Motion)."""

from __future__ import annotations

import hashlib
from typing import Any, Dict


def parse_prompt_to_scene_spec(prompt: str, style: str = "cinematic_film", seed: int | None = None) -> Dict[str, Any]:
    """Extract actor, action, setting, and lighting cleanly from any user prompt."""
    low = (prompt or "").lower()
    use_seed = int(seed) if seed is not None else int(hashlib.sha256(low.encode("utf-8")).hexdigest()[:8], 16) % 100000

    # 1. Detect primary articulated actor from user prompt (NO hardcoded stone gate fallback!)
    if any(w in low for w in ("cat", "kitten", "kitty", "tabby", "feline")):
        actor = "cat"
    elif any(w in low for w in ("dog", "puppy", "hound", "wolf")):
        actor = "dog"
    elif "fox" in low or "pip" in low:
        actor = "fox"
    elif any(w in low for w in ("robot", "mech", "android", "bot", "cyborg")):
        actor = "robot"
    elif any(w in low for w in ("rocket", "spaceship", "shuttle", "spacecraft")):
        actor = "rocket"
    elif any(w in low for w in ("car", "vehicle", "sports car", "train", "bike", "truck")):
        actor = "car"
    elif any(w in low for w in ("bird", "dragon", "phoenix", "owl", "eagle", "butterfly")):
        actor = "bird"
    elif any(w in low for w in ("boy", "girl", "child", "traveler", "hero", "astronaut", "knight", "human", "person")):
        actor = "character"
    elif any(w in low for w in ("gate", "temple", "arch", "monument", "ruin", "portal")):
        actor = "temple_gate"
    elif any(w in low for w in ("glass", "studio", "logo", "emblem", "panel", "storycraft")):
        actor = "studio_glass"
    else:
        actor = "crystal_orb"

    # 2. Detect motion action
    if any(w in low for w in ("walk", "stroll", "march", "step", "patrol")):
        action = "walking"
    elif any(w in low for w in ("run", "sprint", "chase", "gallop", "race", "drive")):
        action = "running"
    elif any(w in low for w in ("fly", "soar", "glide", "launch", "hover", "float")):
        action = "flying"
    elif any(w in low for w in ("dance", "jump", "spin", "orbit")):
        action = "dancing"
    else:
        action = "walking" if actor in {"cat", "dog", "fox", "robot", "character"} else ("flying" if actor in {"rocket", "bird"} else "orbiting")

    # 3. Detect setting / biome
    if any(w in low for w in ("space", "galaxy", "planet", "moon", "cosmos", "stars")):
        setting = "space"
    elif any(w in low for w in ("city", "street", "cyber", "building", "alley", "neon", "road")):
        setting = "city"
    elif any(w in low for w in ("ocean", "sea", "beach", "lake", "river", "water")):
        setting = "ocean"
    elif any(w in low for w in ("forest", "tree", "woods", "jungle", "garden", "park", "meadow")):
        setting = "forest"
    elif any(w in low for w in ("temple", "ruin", "ancient", "stone")):
        setting = "temple"
    elif any(w in low for w in ("study", "room", "desk", "library", "workshop")):
        setting = "room"
    elif actor in {"cat", "dog", "fox"}:
        setting = "garden_path"
    else:
        setting = "meadow"

    # 4. Detect mood lighting
    if any(w in low for w in ("night", "midnight", "moon", "star", "dark")):
        mood = "night"
        sky_top, sky_bot, sun_col = "#131c31", "#3a415a", "#fbbf24"
    elif any(w in low for w in ("sunset", "golden", "dawn", "sunrise", "warm")):
        mood = "golden"
        sky_top, sky_bot, sun_col = "#36466b", "#e38c52", "#ffd27d"
    elif style == "atelier_daylight" or any(w in low for w in ("day", "sunny", "bright", "morning")):
        mood = "daylight"
        sky_top, sky_bot, sun_col = "#6ca4d8", "#f2dec2", "#fff0c2"
    else:
        mood = "twilight"
        sky_top, sky_bot, sun_col = "#1e2e46", "#8c6449", "#f59e0b"

    return {
        "prompt": prompt,
        "actor": actor,
        "action": action,
        "setting": setting,
        "mood": mood,
        "sky_top": sky_top,
        "sky_bot": sky_bot,
        "sun_col": sun_col,
        "seed": use_seed,
    }


def build_dynamic_threejs_html(
    spec: Dict[str, Any],
    width: int = 1280,
    height: int = 720,
    is_still: bool = False,
    transparent: bool = False,
) -> str:
    """Build a dynamic Three.js WebGL PBR page that builds & animates the prompt's actor and setting."""
    actor = spec["actor"]
    action = spec["action"]
    setting = spec["setting"]
    seed = int(spec["seed"])
    sky_top = spec["sky_top"]
    sky_bot = spec["sky_bot"]
    sun_col = spec["sun_col"]

    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"/>
<style>
  html,body{{margin:0;padding:0;width:{width}px;height:{height}px;overflow:hidden;background:{'transparent' if transparent else '#141312'};}}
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
import {{ EffectComposer }} from 'three/addons/postprocessing/EffectComposer.js';
import {{ RenderPass }} from 'three/addons/postprocessing/RenderPass.js';
import {{ UnrealBloomPass }} from 'three/addons/postprocessing/UnrealBloomPass.js';

const W={width}, H={height}, SEED={seed};
const ACTOR="{actor}", ACTION="{action}", SETTING="{setting}";
const IS_STILL = {'true' if is_still else 'false'};
function rand(n){{ const x=Math.sin(n*12.9898 + SEED*78.233)*43758.5453; return x - Math.floor(x); }}

const renderer = new THREE.WebGLRenderer({{antialias:true, alpha:true, preserveDrawingBuffer:true}});
renderer.setSize(W,H);
renderer.setPixelRatio(1);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.12;
document.body.appendChild(renderer.domElement);

const scene = new THREE.Scene();
scene.fog = new THREE.FogExp2(new THREE.Color("{sky_bot}").multiplyScalar(0.42), SETTING==='space' ? 0.008 : 0.024);

const camera = new THREE.PerspectiveCamera(42, W/H, 0.1, 180);

// Atmospheric Sky Dome
const skyMat = new THREE.ShaderMaterial({{
  side: THREE.BackSide,
  uniforms: {{
    topC: {{ value: new THREE.Color("{sky_top}") }},
    botC: {{ value: new THREE.Color("{sky_bot}") }},
    sunC: {{ value: new THREE.Color("{sun_col}") }},
  }},
  vertexShader: `varying vec3 vP; void main(){{ vP=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }}`,
  fragmentShader: `varying vec3 vP; uniform vec3 topC, botC, sunC;
    void main(){{
      float h = normalize(vP).y*0.5+0.5;
      vec3 c = mix(botC*0.48, topC*0.85, smoothstep(0.15, 0.85, h));
      float sun = pow(max(0.0, dot(normalize(vP), normalize(vec3(0.35, 0.28, -1.0)))), 18.0);
      c += sunC * sun * 0.72;
      gl_FragColor = vec4(c, 1.0);
    }}`
}});
scene.add(new THREE.Mesh(new THREE.SphereGeometry(90, 32, 24), skyMat));

function makeTex(baseHex, accentHex, streak=false){{
  const c = document.createElement('canvas'); c.width=256; c.height=256;
  const g = c.getContext('2d');
  g.fillStyle = baseHex; g.fillRect(0,0,256,256);
  for(let i=0;i<900;i++){{
    g.fillStyle = rand(i*3)>0.5 ? accentHex : 'rgba(20,16,12,0.12)';
    const x=rand(i*5)*256, y=rand(i*7)*256;
    g.fillRect(x, y, streak ? 28 : 4+rand(i)*12, streak ? 2 : 4+rand(i+2)*10);
  }}
  const t = new THREE.CanvasTexture(c); t.wrapS=t.wrapT=THREE.RepeatWrapping; t.repeat.set(8, 8);
  return t;
}}

// Environment World Group (tracks scrolling props behind moving actor)
const envProps = new THREE.Group();
scene.add(envProps);

if (SETTING !== 'space') {{
  const gMat = new THREE.MeshStandardMaterial({{
    map: makeTex(SETTING==='city' ? '#2c3038' : '#3a4a33', 'rgba(255,244,220,0.08)'),
    roughness: 0.82
  }});
  const terrain = new THREE.Mesh(new THREE.PlaneGeometry(120, 120, 48, 48), gMat);
  terrain.rotation.x = -Math.PI/2;
  scene.add(terrain);

  // Cobblestone / boardwalk / road path along Z axis
  const pathMat = new THREE.MeshStandardMaterial({{
    map: makeTex(SETTING==='city' ? '#22242a' : '#736556', 'rgba(255,245,230,0.15)'),
    roughness: SETTING==='city' ? 0.35 : 0.75,
    metalness: SETTING==='city' ? 0.25 : 0.05
  }});
  const path = new THREE.Mesh(new THREE.BoxGeometry(2.8, 0.08, 110), pathMat);
  path.position.set(0, 0.04, 0);
  scene.add(path);

  // Scrolling Trees / Street Lamps / City Buildings / Temple Pillars
  const trunkMat = new THREE.MeshStandardMaterial({{ color: 0x4b382a, roughness: 0.9 }});
  const leafMat = new THREE.MeshStandardMaterial({{ color: 0x2e5939, roughness: 0.85 }});
  const lampGlow = new THREE.MeshStandardMaterial({{ color: 0xfff3d1, emissive: 0xffb347, emissiveIntensity: 2.2 }});
  const towerMat = new THREE.MeshStandardMaterial({{ color: 0x2f3b4d, roughness: 0.28, metalness: 0.65 }});

  for (let i = -8; i <= 14; i++) {{
    const z = -i * 4.5;
    for (let side of [-1, 1]) {{
      const g = new THREE.Group();
      if (SETTING === 'city') {{
        const h = 4 + rand(i*7+side)*9;
        const bldg = new THREE.Mesh(new THREE.BoxGeometry(2.6, h, 2.6), towerMat);
        bldg.position.set(side * (3.6 + rand(i+2)*2.2), h/2, z);
        g.add(bldg);
        if (i % 2 === 0) {{
          const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.07, 2.8, 12), towerMat);
          pole.position.set(side*1.85, 1.4, z);
          const bulb = new THREE.Mesh(new THREE.SphereGeometry(0.16, 16, 16), lampGlow);
          bulb.position.set(side*1.85, 2.9, z);
          g.add(pole, bulb);
        }}
      }} else {{
        // Stylized Layered Pine / Garden Trees + Warm Pathway Lanterns
        const tx = side * (2.6 + rand(i*5+side)*3.2);
        const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.17, 1.4, 12), trunkMat);
        trunk.position.set(tx, 0.7, z);
        const c1 = new THREE.Mesh(new THREE.ConeGeometry(0.95, 1.8, 14), leafMat); c1.position.set(tx, 2.0, z);
        const c2 = new THREE.Mesh(new THREE.ConeGeometry(0.72, 1.4, 14), leafMat); c2.position.set(tx, 2.9, z);
        g.add(trunk, c1, c2);
        if (i % 2 === 0) {{
          const lPost = new THREE.Mesh(new THREE.CylinderGeometry(0.04, 0.06, 1.1, 10), trunkMat);
          lPost.position.set(side*1.55, 0.55, z + 1.0);
          const lantern = new THREE.Mesh(new THREE.OctahedronGeometry(0.14, 0), lampGlow);
          lantern.position.set(side*1.55, 1.2, z + 1.0);
          g.add(lPost, lantern);
        }}
      }}
      envProps.add(g);
    }}
  }}
}} else {{
  // Space planet + starfield
  const planet = new THREE.Mesh(
    new THREE.SphereGeometry(4.8, 48, 36),
    new THREE.MeshStandardMaterial({{ color: 0x3b6e8c, roughness: 0.45, metalness: 0.2 }})
  );
  planet.position.set(-7.5, -1.8, -18);
  const ring = new THREE.Mesh(new THREE.TorusGeometry(6.8, 0.22, 12, 72), new THREE.MeshStandardMaterial({{ color: 0xdcb478, roughness: 0.4 }}));
  ring.position.copy(planet.position); ring.rotation.set(1.2, 0.3, 0.1);
  scene.add(planet, ring);
}}

// Star / Ember Particles
const pGeo = new THREE.BufferGeometry();
const pArr = new Float32Array(220 * 3);
for (let i=0;i<220;i++) {{
  pArr[i*3] = (rand(i*3)-0.5)*26;
  pArr[i*3+1] = 0.4 + rand(i*3+1)*9.0;
  pArr[i*3+2] = (rand(i*3+2)-0.5)*42;
}}
pGeo.setAttribute('position', new THREE.BufferAttribute(pArr, 3));
const particles = new THREE.Points(pGeo, new THREE.PointsMaterial({{ color: "{sun_col}", size: 0.08, transparent:true, opacity:0.85 }}));
scene.add(particles);

// BUILD ARTICULATED PROMPT ACTOR
const actorRig = new THREE.Group();
scene.add(actorRig);
const limbs = [];
const tailParts = [];
const wheels = [];
const wings = [];

if (ACTOR === 'cat' || ACTOR === 'dog' || ACTOR === 'fox') {{
  const furColor = ACTOR === 'cat' ? 0xd97d3a : (ACTOR === 'fox' ? 0xe0642b : 0xa67449);
  const bellyColor = 0xf5eadc;
  const furMat = new THREE.MeshStandardMaterial({{ map: makeTex('#' + furColor.toString(16).padStart(6,'0'), 'rgba(255,250,235,0.12)', true), roughness: 0.68 }});
  const creamMat = new THREE.MeshStandardMaterial({{ color: bellyColor, roughness: 0.72 }});
  const eyeMat = new THREE.MeshStandardMaterial({{ color: 0x6ee7b7, emissive: 0x10b981, emissiveIntensity: 0.7, roughness: 0.15 }});
  const darkMat = new THREE.MeshStandardMaterial({{ color: 0x181412, roughness: 0.3 }});

  const bodyGrp = new THREE.Group();
  bodyGrp.position.set(0, 0.72, 0);
  actorRig.add(bodyGrp);

  // Sculpted Torso (capsule along Z walking forward +Z or -Z; walk along -Z -> +Z camera)
  const torso = new THREE.Mesh(new THREE.CapsuleGeometry(0.28, 0.68, 12, 24), furMat);
  torso.rotation.x = Math.PI/2;
  const chest = new THREE.Mesh(new THREE.SphereGeometry(0.27, 20, 16), creamMat);
  chest.position.set(0, -0.04, 0.25);
  bodyGrp.add(torso, chest);

  // Head + Muzzle + Ears + Eyes
  const headGrp = new THREE.Group();
  headGrp.position.set(0, 0.28, 0.48);
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.26, 24, 20), furMat);
  const muzzle = new THREE.Mesh(new THREE.SphereGeometry(ACTOR==='cat' ? 0.11 : 0.15, 16, 14), creamMat);
  muzzle.position.set(0, -0.06, ACTOR==='cat' ? 0.20 : 0.25);
  const nose = new THREE.Mesh(new THREE.SphereGeometry(0.038, 12, 12), darkMat);
  nose.position.set(0, -0.02, muzzle.position.z + 0.09);
  headGrp.add(head, muzzle, nose);

  for (let s of [-1, 1]) {{
    const ear = new THREE.Mesh(new THREE.ConeGeometry(0.11, 0.24, 16), furMat);
    ear.position.set(s*0.16, 0.22, -0.02);
    ear.rotation.z = -s*0.24;
    const eye = new THREE.Mesh(new THREE.SphereGeometry(0.052, 16, 12), eyeMat);
    eye.position.set(s*0.11, 0.04, 0.21);
    const pupil = new THREE.Mesh(new THREE.SphereGeometry(0.026, 12, 12), darkMat);
    pupil.position.set(s*0.115, 0.04, 0.255);
    headGrp.add(ear, eye, pupil);
  }}
  bodyGrp.add(headGrp);

  // 4 Articulated Legs (front L/R, back L/R)
  const legCoords = [[-0.16, -0.08, 0.28, 0], [0.16, -0.08, 0.28, Math.PI], [-0.16, -0.08, -0.30, Math.PI], [0.16, -0.08, -0.30, 0]];
  for (let [lx, ly, lz, ph] of legCoords) {{
    const pivot = new THREE.Group();
    pivot.position.set(lx, ly, lz);
    const upper = new THREE.Mesh(new THREE.CapsuleGeometry(0.075, 0.36, 8, 16), furMat);
    upper.position.y = -0.22;
    const paw = new THREE.Mesh(new THREE.SphereGeometry(0.082, 14, 12), creamMat);
    paw.scale.set(1.0, 0.72, 1.25);
    paw.position.set(0, -0.44, 0.03);
    pivot.add(upper, paw);
    pivot.userData = {{ phase: ph }};
    bodyGrp.add(pivot);
    limbs.push(pivot);
  }}

  // Segmented Curved Tail
  let parentT = bodyGrp;
  for (let k=0;k<5;k++) {{
    const tSeg = new THREE.Group();
    tSeg.position.set(0, k===0 ? 0.14 : 0.18, k===0 ? -0.44 : 0);
    const m = new THREE.Mesh(new THREE.CapsuleGeometry(0.055 - k*0.006, 0.14, 8, 12), k===4 ? creamMat : furMat);
    m.position.y = 0.09;
    tSeg.add(m);
    parentT.add(tSeg);
    tailParts.push(tSeg);
    parentT = tSeg;
  }}
  actorRig.userData = {{ bodyGrp, headGrp }};
}} else if (ACTOR === 'rocket') {{
  const hull = new THREE.Mesh(new THREE.CapsuleGeometry(0.42, 1.8, 16, 32), new THREE.MeshStandardMaterial({{ color: 0xf4efe6, metalness: 0.45, roughness: 0.25 }}));
  const cone = new THREE.Mesh(new THREE.ConeGeometry(0.44, 0.9, 32), new THREE.MeshStandardMaterial({{ color: 0xc2410c, metalness: 0.35, roughness: 0.3 }}));
  cone.position.y = 1.25;
  const flame = new THREE.Mesh(new THREE.ConeGeometry(0.32, 1.1, 24), new THREE.MeshBasicMaterial({{ color: 0xffb703 }}));
  flame.rotation.x = Math.PI; flame.position.y = -1.45;
  actorRig.add(hull, cone, flame);
  actorRig.rotation.x = 0.35;
  actorRig.position.y = 2.2;
}} else if (ACTOR === 'bird') {{
  const bMat = new THREE.MeshStandardMaterial({{ color: 0xd97736, roughness: 0.55 }});
  const body = new THREE.Mesh(new THREE.CapsuleGeometry(0.24, 0.7, 12, 20), bMat); body.rotation.x = Math.PI/2;
  actorRig.add(body);
  for (let s of [-1, 1]) {{
    const wp = new THREE.Group();
    const wMesh = new THREE.Mesh(new THREE.BoxGeometry(1.15, 0.04, 0.42), bMat);
    wMesh.position.x = s * 0.6;
    wp.add(wMesh); wp.userData = {{ side: s }};
    actorRig.add(wp); wings.push(wp);
  }}
  actorRig.position.y = 2.4;
}} else if (ACTOR === 'robot' || ACTOR === 'character') {{
  const bodyM = new THREE.MeshStandardMaterial({{ color: ACTOR==='robot' ? 0xd4d4d8 : 0x3b6e8c, metalness: ACTOR==='robot' ? 0.75 : 0.1, roughness: 0.35 }});
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.24, 24, 20), new THREE.MeshStandardMaterial({{ color: ACTOR==='robot' ? 0x27272a : 0xf1c27d, roughness: 0.4 }}));
  head.position.y = 1.65;
  const torso = new THREE.Mesh(new THREE.CapsuleGeometry(0.24, 0.52, 12, 20), bodyM); torso.position.y = 1.12;
  actorRig.add(head, torso);
  for (let [sx, ph] of [[-0.14, 0], [0.14, Math.PI]]) {{
    const leg = new THREE.Group(); leg.position.set(sx, 0.78, 0);
    const lMesh = new THREE.Mesh(new THREE.CapsuleGeometry(0.08, 0.55, 8, 14), bodyM); lMesh.position.y = -0.35;
    leg.add(lMesh); leg.userData = {{ phase: ph }};
    actorRig.add(leg); limbs.push(leg);
  }}
}} else if (ACTOR === 'car') {{
  const cMat = new THREE.MeshPhysicalMaterial({{ color: 0xc2410c, metalness: 0.6, roughness: 0.2, clearcoat: 1.0 }});
  const chassis = new THREE.Mesh(new THREE.BoxGeometry(1.3, 0.44, 2.6), cMat); chassis.position.y = 0.48;
  const cabin = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.38, 1.3), new THREE.MeshPhysicalMaterial({{ color: 0x18181b, roughness: 0.1, transmission: 0.4 }})); cabin.position.set(0, 0.85, -0.1);
  actorRig.add(chassis, cabin);
  const wMat = new THREE.MeshStandardMaterial({{ color: 0x1c1917, roughness: 0.6 }});
  for (let [wx, wz] of [[-0.68, 0.8], [0.68, 0.8], [-0.68, -0.8], [0.68, -0.8]]) {{
    const wh = new THREE.Mesh(new THREE.CylinderGeometry(0.26, 0.26, 0.18, 20), wMat);
    wh.rotation.z = Math.PI/2; wh.position.set(wx, 0.26, wz);
    actorRig.add(wh); wheels.push(wh);
  }}
}} else if (ACTOR === 'temple_gate') {{
  const stMat = new THREE.MeshStandardMaterial({{ map: makeTex('#7a7062', 'rgba(255,245,230,0.1)'), roughness: 0.8 }});
  const gMat2 = new THREE.MeshStandardMaterial({{ color: 0xf59e0b, emissive: 0xd97706, emissiveIntensity: 0.8 }});
  for (let sx of [-1.8, 1.8]) {{
    const p = new THREE.Mesh(new THREE.CylinderGeometry(0.38, 0.5, 3.8, 24), stMat); p.position.set(sx, 1.9, -2.0);
    actorRig.add(p);
  }}
  const arch = new THREE.Mesh(new THREE.TorusGeometry(1.8, 0.4, 20, 48, Math.PI), stMat); arch.position.set(0, 3.6, -2.0);
  const orb = new THREE.Mesh(new THREE.IcosahedronGeometry(0.55, 2), gMat2); orb.position.set(0, 2.1, -1.6);
  actorRig.add(arch, orb);
}} else {{
  const gMat3 = new THREE.MeshPhysicalMaterial({{ color: 0xf59e0b, emissive: 0xd97706, emissiveIntensity: 1.1, roughness: 0.15, clearcoat: 1.0 }});
  const orb = new THREE.Mesh(new THREE.IcosahedronGeometry(0.75, 2), gMat3); orb.position.set(0, 1.7, 0);
  const ring1 = new THREE.Mesh(new THREE.TorusGeometry(1.25, 0.04, 14, 64), gMat3); ring1.position.copy(orb.position);
  actorRig.add(orb, ring1);
}}

// Lighting Rig
scene.add(new THREE.AmbientLight(0xfff5e6, 0.85));
const key = new THREE.DirectionalLight("{sun_col}", 2.6); key.position.set(5, 8, 6); scene.add(key);
const rim = new THREE.DirectionalLight("{sky_top}", 1.4); rim.position.set(-6, 4, -6); scene.add(rim);

const composer = new EffectComposer(renderer);
composer.addPass(new RenderPass(scene, camera));
composer.addPass(new UnrealBloomPass(new THREE.Vector2(W,H), 0.28, 0.45, 0.85));

window.__renderAtTime = function(t, p) {{
  const speed = ACTION === 'running' ? 7.5 : 4.2;
  // Animate environment scrolling seamlessly past moving actor
  if (SETTING !== 'space' && ACTOR !== 'temple_gate' && ACTOR !== 'crystal_orb') {{
    envProps.position.z = -((t * speed) % 9.0);
  }}
  // Walk / Run Gait
  for (let l of limbs) {{
    l.rotation.x = Math.sin(t * speed + l.userData.phase) * 0.58;
  }}
  if (actorRig.userData.bodyGrp) {{
    actorRig.userData.bodyGrp.position.y = 0.72 + Math.abs(Math.sin(t * speed)) * 0.045;
    actorRig.userData.headGrp.rotation.y = Math.sin(t * 1.4) * 0.14;
    actorRig.userData.headGrp.rotation.x = Math.sin(t * speed * 2) * 0.04;
  }}
  for (let k=0;k<tailParts.length;k++) {{
    tailParts[k].rotation.z = Math.sin(t * 3.8 - k * 0.45) * 0.22;
    tailParts[k].rotation.x = k===0 ? -0.35 : 0.14;
  }}
  for (let w of wings) {{ w.rotation.z = w.userData.side * Math.sin(t * 6.0) * 0.55; }}
  for (let wh of wheels) {{ wh.rotation.x = t * 12.0; }}
  if (ACTOR === 'rocket' || ACTOR === 'bird') {{
    actorRig.position.y = 2.1 + Math.sin(t * 2.5) * 0.18;
    actorRig.rotation.z = Math.sin(t * 1.6) * 0.08;
  }}
  particles.rotation.y = t * 0.06;

  // Cinematic 3/4 Tracking Camera showing full motion silhouette clearly
  if (IS_STILL) {{
    camera.position.set(2.85, 1.65, 3.65);
    camera.lookAt(0, 0.9, 0.15);
  }} else {{
    const angle = 0.55 + Math.sin(p * Math.PI) * 0.45;
    const dist = 4.2 - p * 0.45;
    camera.position.set(Math.sin(angle) * dist, 1.55 + 0.25 * Math.sin(p * Math.PI), Math.cos(angle) * dist);
    camera.lookAt(0, 0.85, 0.15);
  }}
  composer.render();
}};

window.__renderAtTime(IS_STILL ? 0.65 : 0.0, IS_STILL ? 0.25 : 0.0);
window.__THREE_READY = true;
window.__IMG_READY = true;
</script></body></html>"""
