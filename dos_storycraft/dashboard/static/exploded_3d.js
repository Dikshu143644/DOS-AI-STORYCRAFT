import * as THREE from 'three';

function initExplodedModelStage() {
  const container = document.getElementById('model3dCanvasHost');
  const labelsHost = document.getElementById('model3dLabels');
  const descEl = document.getElementById('model3dModeDesc');
  const segBtns = document.querySelectorAll('#model3dModes .seg-btn');
  if (!container) return;

  const MODE_DESCS = {
    fanout: 'Fan-Out: Each modular engine layer separates cleanly along a horizontal axis with live callout pins explaining its studio role.',
    seethrough: 'See-Through: Outer anodized housing turns optically clear crystal glass, revealing internal optical lenses and neural compute coils in place.',
    rebuild: 'Rebuild: Components expand out into exploded order and systematically reassemble back into alignment step-by-step like a master technician.',
    powerup: 'Power-Up: The casing seals tight, internal energy coils ignite in molten amber, orbital gyroscopes spin up, and the lens projects its beam.',
  };

  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  } catch (err) {
    container.innerHTML = '<div style="padding:32px;text-align:center;color:#57534e;">WebGL unavailable on this display; showing static architecture specs.</div>';
    return;
  }

  const w = Math.max(480, container.clientWidth || 960);
  const h = Math.max(360, container.clientHeight || 460);
  renderer.setSize(w, h);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.15;
  container.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(40, w / h, 0.1, 100);
  camera.position.set(0.4, 2.2, 8.8);
  camera.lookAt(0, 0.1, 0);

  // Studio Lighting
  scene.add(new THREE.AmbientLight(0xfff7ed, 0.9));
  const key = new THREE.DirectionalLight(0xffdfb0, 2.5);
  key.position.set(5, 7, 6);
  scene.add(key);
  const rim = new THREE.DirectionalLight(0x93c5fd, 1.3);
  rim.position.set(-6, 4, -5);
  scene.add(rim);
  const coreLight = new THREE.PointLight(0xff9f1c, 0.5, 14);
  coreLight.position.set(0, 0, 0);
  scene.add(coreLight);

  const rig = new THREE.Group();
  scene.add(rig);

  // Materials
  const shellMat = new THREE.MeshPhysicalMaterial({
    color: 0x292524,
    metalness: 0.72,
    roughness: 0.24,
    clearcoat: 0.85,
    transparent: true,
    opacity: 1.0,
  });
  const glassMat = new THREE.MeshPhysicalMaterial({
    color: 0xe6dfd4,
    roughness: 0.08,
    metalness: 0.15,
    clearcoat: 1.0,
    transparent: true,
    opacity: 0.42,
  });
  const brassMat = new THREE.MeshStandardMaterial({
    color: 0xd99b26,
    metalness: 0.9,
    roughness: 0.22,
    emissive: 0xb45309,
    emissiveIntensity: 0.15,
  });
  const coreMat = new THREE.MeshPhysicalMaterial({
    color: 0xf59e0b,
    emissive: 0xd97706,
    emissiveIntensity: 0.45,
    roughness: 0.15,
    clearcoat: 1.0,
  });

  // 6 Articulated Modular Components of DOS AI StoryCraft Cinema Core
  const parts = [];

  function addPart(name, role, fanPos, rebuildOrder, mesh) {
    const grp = new THREE.Group();
    grp.add(mesh);
    grp.userData = {
      name,
      role,
      home: new THREE.Vector3(0, 0, 0),
      fanPos: new THREE.Vector3(...fanPos),
      rebuildOrder,
    };
    rig.add(grp);
    parts.push(grp);
    return grp;
  }

  // 1. Front Optical Lens Assembly
  const lensGrp = new THREE.Group();
  const barrel = new THREE.Mesh(new THREE.CylinderGeometry(0.95, 1.05, 0.75, 36), shellMat);
  barrel.rotation.x = Math.PI / 2;
  barrel.position.z = 1.45;
  const opticGlass = new THREE.Mesh(new THREE.CylinderGeometry(0.76, 0.76, 0.18, 36), glassMat);
  opticGlass.rotation.x = Math.PI / 2;
  opticGlass.position.z = 1.82;
  const focusRing = new THREE.Mesh(new THREE.TorusGeometry(0.98, 0.06, 16, 48), brassMat);
  focusRing.position.z = 1.55;
  lensGrp.add(barrel, opticGlass, focusRing);
  addPart('Optical Lens Array', 'Sub-pixel 2.5D depth & PBR bloom optics', [-3.6, 0.25, 1.2], 5, lensGrp);

  // 2. Sapphire Diffusion Glass Filter
  const prismMesh = new THREE.Mesh(new THREE.BoxGeometry(2.0, 1.6, 0.14), glassMat);
  prismMesh.position.z = 0.72;
  addPart('Glass Prism Filter', 'Hybrid Reality HUD & volumetric ray layer', [-2.1, -0.15, 0.7], 4, prismMesh);

  // 3. Multi-Agent Neural Compute Core (Icosahedron + Gyro Rings)
  const neuralGrp = new THREE.Group();
  const crystal = new THREE.Mesh(new THREE.IcosahedronGeometry(0.62, 1), coreMat);
  const gyro1 = new THREE.Mesh(new THREE.TorusGeometry(0.96, 0.04, 14, 56), brassMat);
  const gyro2 = new THREE.Mesh(new THREE.TorusGeometry(1.12, 0.03, 14, 56), brassMat);
  gyro2.rotation.y = Math.PI / 3;
  neuralGrp.add(crystal, gyro1, gyro2);
  addPart('32-Agent Neural Core', 'Central Production Director & parallel DAG', [-0.65, 0.35, 0.0], 2, neuralGrp);

  // 4. Outer Titanium Studio Chassis (turns clear in See-Through)
  const housingGrp = new THREE.Group();
  const boxTop = new THREE.Mesh(new THREE.BoxGeometry(2.5, 0.16, 2.4), shellMat);
  boxTop.position.y = 1.15;
  const boxBot = new THREE.Mesh(new THREE.BoxGeometry(2.5, 0.16, 2.4), shellMat);
  boxBot.position.y = -1.15;
  const sideL = new THREE.Mesh(new THREE.BoxGeometry(0.16, 2.3, 2.4), shellMat);
  sideL.position.x = -1.25;
  const sideR = new THREE.Mesh(new THREE.BoxGeometry(0.16, 2.3, 2.4), shellMat);
  sideR.position.x = 1.25;
  housingGrp.add(boxTop, boxBot, sideL, sideR);
  addPart('Anodized Chassis', 'Hardware-throttled thermal & memory envelope', [0.85, -0.35, -0.4], 3, housingGrp);

  // 5. Resonator Audio & SFX Engine Chamber
  const audioGrp = new THREE.Group();
  const audioDisk = new THREE.Mesh(new THREE.CylinderGeometry(0.88, 0.88, 0.28, 32), brassMat);
  audioDisk.rotation.x = Math.PI / 2;
  audioDisk.position.z = -0.82;
  audioGrp.add(audioDisk);
  addPart('Noise-Free Audio Matrix', 'Edge-TTS narration, SFX & -14 LUFS mastering', [2.25, 0.25, -0.6], 1, audioGrp);

  // 6. Rear Fusion Power & QA Inspection Plate
  const rearGrp = new THREE.Group();
  const backPlate = new THREE.Mesh(new THREE.BoxGeometry(2.2, 1.9, 0.26), shellMat);
  backPlate.position.z = -1.35;
  const qaRing = new THREE.Mesh(new THREE.TorusGeometry(0.55, 0.05, 16, 40), coreMat);
  qaRing.position.z = -1.5;
  rearGrp.add(backPlate, qaRing);
  addPart('QA & Fusion Power Core', '10-point automated quality gate & FFmpeg muxer', [3.7, -0.15, -1.0], 0, rearGrp);

  // Projection Light Beam (visible in Power-Up mode)
  const beamMat = new THREE.MeshBasicMaterial({
    color: 0xffb703,
    transparent: true,
    opacity: 0.0,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
    depthWrite: false,
  });
  const beamCone = new THREE.Mesh(new THREE.ConeGeometry(1.7, 5.2, 32, 1, true), beamMat);
  beamCone.rotation.x = -Math.PI / 2;
  beamCone.position.z = 4.4;
  rig.add(beamCone);

  // Build floating HTML callout pins
  const labelEls = parts.map(p => {
    const el = document.createElement('div');
    el.className = 'callout-pin';
    el.innerHTML = `<strong>${p.userData.name}</strong><span>${p.userData.role}</span>`;
    labelsHost.appendChild(el);
    return el;
  });

  let activeMode = 'fanout';
  let modeStart = performance.now() * 0.001;
  let dragging = false;
  let lastX = 0;
  let lastY = 0;
  let targetRotY = -0.38;
  let targetRotX = 0.22;

  renderer.domElement.addEventListener('pointerdown', ev => {
    dragging = true;
    lastX = ev.clientX;
    lastY = ev.clientY;
  });
  window.addEventListener('pointerup', () => { dragging = false; });
  window.addEventListener('pointermove', ev => {
    if (!dragging) return;
    targetRotY += (ev.clientX - lastX) * 0.007;
    targetRotX = Math.max(-0.65, Math.min(0.8, targetRotX + (ev.clientY - lastY) * 0.005));
    lastX = ev.clientX;
    lastY = ev.clientY;
  });

  segBtns.forEach(btn => {
    btn.addEventListener('click', () => {
      segBtns.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      activeMode = btn.dataset.mode3d;
      modeStart = performance.now() * 0.001;
      if (descEl) descEl.textContent = MODE_DESCS[activeMode] || '';
    });
  });

  const tmpVec = new THREE.Vector3();
  let isVisible = false;
  if ('IntersectionObserver' in window) {
    const obs = new IntersectionObserver(entries => {
      isVisible = Boolean(entries[0] && entries[0].isIntersecting);
    }, { threshold: 0.05 });
    obs.observe(container);
  }
  let lastRenderMs = 0;

  function animate(tsMs) {
    requestAnimationFrame(animate);
    if (document.hidden || !isVisible || !container.offsetParent) return;
    if (tsMs && (tsMs - lastRenderMs) < 30) return; // Cap ~33fps to keep UI & SwiftShader responsive
    lastRenderMs = tsMs || performance.now();
    const now = performance.now() * 0.001;
    const elapsed = now - modeStart;

    if (!dragging) {
      rig.rotation.y += ((targetRotY + Math.sin(now * 0.35) * 0.16) - rig.rotation.y) * 0.06;
    } else {
      rig.rotation.y += (targetRotY - rig.rotation.y) * 0.14;
    }
    rig.rotation.x += (targetRotX - rig.rotation.x) * 0.10;

    // Mode State Physics
    let targetOpacity = 1.0;
    let targetGlow = 0.35;
    let targetBeam = 0.0;
    let spinRate = 0.6;

    if (activeMode === 'fanout') {
      parts.forEach((p, idx) => {
        const hoverY = Math.sin(now * 1.4 + idx) * 0.06;
        p.position.x += (p.userData.fanPos.x - p.position.x) * 0.08;
        p.position.y += ((p.userData.fanPos.y + hoverY) - p.position.y) * 0.08;
        p.position.z += (p.userData.fanPos.z - p.position.z) * 0.08;
      });
      targetOpacity = 1.0;
    } else if (activeMode === 'seethrough') {
      parts.forEach(p => {
        p.position.lerp(p.userData.home, 0.09);
      });
      targetOpacity = 0.18;
      targetGlow = 1.3;
    } else if (activeMode === 'rebuild') {
      // Loop a 7s disassemble -> sequential technician reassembly cycle
      const cyc = (elapsed % 7.5) / 7.5;
      parts.forEach(p => {
        const ord = p.userData.rebuildOrder; // 0..5
        let factor = 0.0;
        if (cyc < 0.24) {
          factor = cyc / 0.24; // disassemble outward
        } else {
          const seatStart = 0.28 + ord * 0.10;
          const seatEnd = seatStart + 0.10;
          factor = 1.0 - Math.max(0, Math.min(1, (cyc - seatStart) / (seatEnd - seatStart)));
        }
        const tx = p.userData.fanPos.x * 0.85 * factor;
        const ty = p.userData.fanPos.y * 1.4 * factor + (factor > 0.05 ? 0.15 : 0);
        const tz = p.userData.fanPos.z * 0.85 * factor;
        p.position.x += (tx - p.position.x) * 0.14;
        p.position.y += (ty - p.position.y) * 0.14;
        p.position.z += (tz - p.position.z) * 0.14;
      });
      targetOpacity = 0.88;
    } else if (activeMode === 'powerup') {
      parts.forEach(p => {
        p.position.lerp(p.userData.home, 0.12);
      });
      targetOpacity = 0.94;
      targetGlow = 2.6 + Math.sin(now * 6.0) * 0.5;
      targetBeam = 0.28 + Math.sin(now * 5.0) * 0.05;
      spinRate = 3.8;
    }

    shellMat.opacity += (targetOpacity - shellMat.opacity) * 0.1;
    coreMat.emissiveIntensity += (targetGlow - coreMat.emissiveIntensity) * 0.1;
    coreLight.intensity = targetGlow * 1.8;
    beamMat.opacity += (targetBeam - beamMat.opacity) * 0.1;
    crystal.rotation.y = now * spinRate;
    gyro1.rotation.x = now * spinRate * 0.8;
    gyro2.rotation.z = -now * spinRate * 1.1;

    renderer.render(scene, camera);

    // Update projected 2D HTML callout labels for Fan-Out & Rebuild
    const showLabels = activeMode === 'fanout' || activeMode === 'rebuild' || activeMode === 'seethrough';
    const rectW = container.clientWidth || w;
    const rectH = container.clientHeight || h;
    parts.forEach((p, idx) => {
      const el = labelEls[idx];
      if (!showLabels) {
        el.style.opacity = '0';
        return;
      }
      p.updateMatrixWorld();
      tmpVec.setFromMatrixPosition(p.matrixWorld);
      tmpVec.project(camera);
      const sx = (tmpVec.x * 0.5 + 0.5) * rectW;
      const sy = (-tmpVec.y * 0.5 + 0.5) * rectH;
      el.style.opacity = tmpVec.z < 1 ? '1' : '0';
      el.style.transform = `translate(-50%, -100%) translate(${sx.toFixed(1)}px, ${(sy - 14).toFixed(1)}px)`;
    });
  }

  window.addEventListener('resize', () => {
    const nw = container.clientWidth;
    const nh = container.clientHeight;
    if (nw > 0 && nh > 0) {
      camera.aspect = nw / nh;
      camera.updateProjectionMatrix();
      renderer.setSize(nw, nh);
    }
  });

  animate();
}

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initExplodedModelStage);
} else {
  initExplodedModelStage();
}
