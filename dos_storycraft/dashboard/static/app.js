const dockBtns = document.querySelectorAll('.dock-btn');
const panels = document.querySelectorAll('.tab-panel');
let allAgents = [];
let pollHandle = null;

function activateTab(tabName) {
  dockBtns.forEach(b => b.classList.toggle('active', b.dataset.tab === tabName));
  panels.forEach(p => p.classList.toggle('active', p.id === `tab-${tabName}`));
}

dockBtns.forEach(btn => btn.addEventListener('click', () => activateTab(btn.dataset.tab)));
document.querySelectorAll('[data-jump]').forEach(el => {
  el.addEventListener('click', () => activateTab(el.dataset.jump));
});

// Apple Segmented Controls (Quality Tier & Aspect Ratio)
function wireSegmented(containerId, hiddenId) {
  const wrap = document.getElementById(containerId);
  if (!wrap) return;
  wrap.querySelectorAll('.seg-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      wrap.querySelectorAll('.seg-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      document.getElementById(hiddenId).value = btn.dataset.val;
    });
  });
}
wireSegmented('qualitySeg', 'projQuality');
wireSegmented('aspectSeg', 'imgAspect');

const durSlider = document.getElementById('projDuration');
durSlider.addEventListener('input', () => {
  document.getElementById('durLabel').textContent = `${durSlider.value}s`;
});

const IMG_PRESETS = {
  gate: {
    prompt: 'Ancient mossy stone temple gate opening under golden volumetric sunbeams with glowing crystal orb over mirror water',
    style: 'cinematic_film',
  },
  orb: {
    prompt: 'Moonlit wooden film atelier desk with warm brass lamp and glowing golden-cyan starlight orb floating over open sketchbook',
    style: 'storybook_2d',
  },
  glass: {
    prompt: 'Three frosted architectural glass panels and molten champagne gold light ribbons on travertine studio floor',
    style: 'editorial_glass',
  },
};
document.querySelectorAll('[data-imgpreset]').forEach(btn => {
  btn.addEventListener('click', () => {
    const p = IMG_PRESETS[btn.dataset.imgpreset];
    if (!p) return;
    document.getElementById('imgPrompt').value = p.prompt;
    document.getElementById('imgStyle').value = p.style;
  });
});

const SAMPLES = {
  cinema: {
    title: 'DOS AI StoryCraft',
    workflow: 'cinematic_film',
    brief: 'Create a cinematic 3D animated film: in a moonlit study, a boy watches a luminous star orb, journeys to awaken an ancient mossy stone gate with golden sunbeams, and enters the frosted glass DOS AI StoryCraft studio.',
  },
  cartoon: {
    title: 'Pip the Paper Fox & the Clockwork Moon',
    workflow: '2d_cartoon',
    brief: 'Create a 2D cartoon story about Pip, a cheerful origami fox exploring a lantern workshop and winding giant golden clockwork gears back to life under the moon.',
  },
  hybrid: {
    title: 'Lanterns Across Two Worlds',
    workflow: 'hybrid_reality',
    brief: 'Create a DOS Hybrid Reality animation combining 3D mossy temple ruins with frosted holographic HUD runes, volumetric god-rays, and floating firefly embers.',
  },
};
document.querySelectorAll('[data-sample]').forEach(btn => {
  btn.addEventListener('click', () => {
    const s = SAMPLES[btn.dataset.sample];
    if (!s) return;
    document.getElementById('projTitle').value = s.title;
    document.getElementById('projWorkflow').value = s.workflow;
    document.getElementById('projBrief').value = s.brief;
  });
});

function setSourceImageForVideo(imagePath, imageUrl, label) {
  document.getElementById('sourceImagePath').value = imagePath || '';
  const banner = document.getElementById('attachedSourceBanner');
  if (imagePath) {
    document.getElementById('attachedSourceThumb').src = imageUrl;
    document.getElementById('attachedSourceLabel').textContent = label || imagePath;
    banner.classList.remove('hidden');
  } else {
    banner.classList.add('hidden');
  }
}
document.getElementById('clearSourceBtn').addEventListener('click', () => setSourceImageForVideo('', '', ''));

async function fetchJson(url) {
  const r = await fetch(url);
  return r.json();
}

function renderAgents() {
  const q = (document.getElementById('agentSearch').value || '').toLowerCase();
  const dept = document.getElementById('agentDept').value;
  const filtered = allAgents.filter(a => {
    const matchDept = !dept || a.department === dept;
    const matchText = !q || `${a.name} ${a.description} ${(a.skills || []).join(' ')}`.toLowerCase().includes(q);
    return matchDept && matchText;
  });
  document.getElementById('agentsGrid').innerHTML = filtered.map(a => `
    <article class="bento-tile">
      <div class="tile-header">
        <div>
          <span class="eyebrow">${a.department.toUpperCase()}</span>
          <h3>${a.name}</h3>
        </div>
        <span class="apple-chip ${a.active ? 'ok' : ''}">${a.active ? 'ACTIVE' : 'STANDBY'}</span>
      </div>
      <p style="font-size:13px;color:var(--ink-secondary);line-height:1.5;margin-bottom:10px;">${a.description}</p>
      <div style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:12px;">
        <span class="apple-chip">${a.agent_id}</span>
        ${(a.skills || []).slice(0, 3).map(s => `<span class="apple-chip terracotta">${s}</span>`).join('')}
      </div>
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;">
        <button type="button" class="apple-btn-glass sm test-agent-btn" data-aid="${a.agent_id}">Run Specialist Test</button>
        <span class="hint-text" id="agentRun_${a.agent_id}">Ready</span>
      </div>
    </article>
  `).join('');

  document.querySelectorAll('.test-agent-btn').forEach(btn => {
    btn.addEventListener('click', async () => {
      const aid = btn.dataset.aid;
      const statusEl = document.getElementById(`agentRun_${aid}`);
      btn.disabled = true;
      statusEl.textContent = 'Running...';
      try {
        const res = await fetch(`/api/agents/${aid}/run`, { method: 'POST' }).then(r => r.json());
        statusEl.textContent = `${res.status.toUpperCase()} (${res.duration_sec}s)`;
        document.getElementById('modalTitle').textContent = `${aid} — Specialist Telemetry`;
        document.getElementById('modalBody').innerHTML = `
          <div style="display:flex;gap:8px;margin-bottom:12px;">
            <span class="apple-chip ok">${res.status}</span>
            <span class="apple-chip">${res.duration_sec}s</span>
          </div>
          <p style="margin-bottom:10px;">${res.summary}</p>
          <pre class="atelier-code" style="max-height:340px;">${JSON.stringify(res, null, 2)}</pre>
        `;
        document.getElementById('projectModal').classList.remove('hidden');
        await loadProjectsAndEvents();
      } catch (e) {
        statusEl.textContent = `Err: ${e.message}`;
      } finally {
        btn.disabled = false;
      }
    });
  });
}

document.getElementById('agentSearch').addEventListener('input', renderAgents);
document.getElementById('agentDept').addEventListener('change', renderAgents);

async function activateAllAgents() {
  const res = await fetch('/api/agents/activate-all', { method: 'POST' }).then(r => r.json());
  allAgents = allAgents.map(a => ({ ...a, active: true }));
  document.getElementById('navAgentBadge').textContent = res.active_count;
  document.getElementById('agentsActiveCounter').textContent = `${res.active_count} / ${res.count} ACTIVE`;
  document.getElementById('heroAgentStatus').textContent = `${res.active_count} / ${res.count} SPECIALISTS ACTIVE`;
  document.getElementById('createAgentPill').textContent = `${res.active_count} / ${res.count} AGENTS ON`;
  renderAgents();
  await loadProjectsAndEvents();
}
document.getElementById('activateAllBtn').addEventListener('click', activateAllAgents);
document.getElementById('quickActivateBtn').addEventListener('click', activateAllAgents);

async function loadImageGallery() {
  const data = await fetchJson('/api/images');
  const imgs = data.images || [];
  document.getElementById('imageGallery').innerHTML = imgs.length
    ? imgs.map(im => `
      <div class="gallery-card">
        <img src="${im.image_url}" alt="Generated artwork" />
        <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;">
          <span class="apple-chip terracotta">${im.style_label || im.style}</span>
          <span class="apple-chip">${im.width}×${im.height}</span>
        </div>
        <p>${im.prompt.slice(0, 92)}</p>
        <button type="button" class="apple-btn-ink sm use-img-btn" data-path="${im.image_path}" data-url="${im.image_url}" data-prompt="${im.prompt.replace(/"/g, '&quot;')}">Animate into Video →</button>
      </div>
    `).join('')
    : '<p style="color:var(--ink-secondary);font-size:13px;">No custom generated images yet. Use the form above to generate studio frames.</p>';

  document.querySelectorAll('.use-img-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      setSourceImageForVideo(btn.dataset.path, btn.dataset.url, btn.dataset.prompt.slice(0, 64));
      document.getElementById('projBrief').value = btn.dataset.prompt;
      activateTab('create');
    });
  });
}

document.getElementById('imageForm').addEventListener('submit', async ev => {
  ev.preventDefault();
  const btn = document.getElementById('imgSubmit');
  const hint = document.getElementById('imgHint');
  const box = document.getElementById('imgPreviewBox');
  const actions = document.getElementById('imgActionBtns');
  btn.disabled = true;
  hint.textContent = 'Rendering PBR shaders & atmospheric lighting...';
  try {
    const seedRaw = (document.getElementById('imgSeed')?.value || '').trim();
    const meta = await fetch('/api/generate-image', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        prompt: document.getElementById('imgPrompt').value,
        style: document.getElementById('imgStyle').value,
        aspect_ratio: document.getElementById('imgAspect').value,
        seed: seedRaw ? Number(seedRaw) : null,
      }),
    }).then(r => r.json());
    box.innerHTML = `<img src="${meta.image_url}" alt="Generated studio image" />`;
    actions.innerHTML = `
      <a href="${meta.image_url}" download="${meta.image_id}.jpg" class="apple-btn-glass sm" style="text-decoration:none;">Download JPG</a>
      <button type="button" class="apple-btn-ink sm" id="animateCurrentBtn">Animate into Video →</button>
    `;
    document.getElementById('animateCurrentBtn').addEventListener('click', () => {
      setSourceImageForVideo(meta.image_path, meta.image_url, meta.prompt.slice(0, 64));
      document.getElementById('projBrief').value = meta.prompt;
      activateTab('create');
    });
    hint.textContent = `Rendered ${meta.width}×${meta.height} (${meta.engine})`;
    await loadImageGallery();
    await loadProjectsAndEvents();
  } catch (err) {
    hint.textContent = `Error: ${err.message}`;
  } finally {
    btn.disabled = false;
  }
});

async function openProjectModal(projectId) {
  const data = await fetchJson(`/api/projects/${projectId}`);
  document.getElementById('modalTitle').textContent = data.request?.title || projectId;
  const qa = (data.qa_reports || []).slice(-1)[0];
  document.getElementById('modalBody').innerHTML = `
    <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px;">
      <span class="apple-chip terracotta">${data.plan?.detected_workflow || 'auto'}</span>
      <span class="apple-chip ${qa?.passed ? 'ok' : 'warn'}">QA: ${qa ? qa.overall_score + '/100' : 'N/A'}</span>
      <span class="apple-chip">${data.request?.quality_tier || 'standard'}</span>
    </div>
    ${data.video_url ? `<video controls src="${data.video_url}"></video>` : ''}
    ${data.storyboard_url ? `<h4 style="margin-top:16px;">Storyboard Contact Sheet</h4><img src="${data.storyboard_url}" alt="Storyboard"/>` : ''}
    ${qa ? `<h4 style="margin-top:16px;">QA Checks (${qa.checks.length})</h4><div class="glass-list" style="margin-top:8px;">${qa.checks.map(c => `<div class="project-row"><span>${c.check_name}</span><span class="apple-chip ${c.passed ? 'ok' : 'warn'}">${c.score}</span></div>`).join('')}</div>` : ''}
  `;
  document.getElementById('projectModal').classList.remove('hidden');
}
document.getElementById('closeModal').addEventListener('click', () => document.getElementById('projectModal').classList.add('hidden'));
document.querySelector('.modal-backdrop').addEventListener('click', () => document.getElementById('projectModal').classList.add('hidden'));

async function loadProjectsAndEvents() {
  const [projects, events] = await Promise.all([fetchJson('/api/projects'), fetchJson('/api/events')]);
  document.getElementById('projectsList').innerHTML = projects.projects.length
    ? projects.projects.slice(0, 12).map(p => `
      <div class="project-row" data-pid="${p.project_id}">
        <div>
          <strong>${p.title}</strong>
          <div style="font-size:12px;color:var(--ink-secondary);">${p.workflow || 'auto'} • ${p.status}</div>
        </div>
        <span class="apple-chip ${p.qa_passed ? 'ok' : 'warn'}">${p.qa_score !== null ? 'QA ' + p.qa_score : 'PLANNED'}</span>
      </div>
    `).join('')
    : '<p style="color:var(--ink-secondary);font-size:13px;">No studio projects executed yet.</p>';

  document.querySelectorAll('[data-pid]').forEach(row => {
    row.addEventListener('click', () => openProjectModal(row.dataset.pid));
  });

  document.getElementById('eventsList').innerHTML = (events.events || []).slice(-18).reverse().map(e => `
    <div class="event-item"><strong>[${e.source}]</strong> ${e.message}</div>
  `).join('') || '<div class="event-item">Studio orchestrator bus ready.</div>';
}

async function boot() {
  const [res, agents, skills, workflows, integrations, demos, research, wpData, socialData] = await Promise.all([
    fetchJson('/api/resources'),
    fetchJson('/api/agents'),
    fetchJson('/api/skills'),
    fetchJson('/api/workflows'),
    fetchJson('/api/integrations'),
    fetchJson('/api/demos'),
    fetchJson('/api/research'),
    fetchJson('/api/wallpapers'),
    fetchJson('/api/profile-socials'),
  ]);

  // 15-Wallpaper Auto-Rotation on Every Refresh (preserving studio_wallpaper inside set)
  const wallpapers = wpData.wallpapers || [];
  let wpIdx = 0;
  if (wallpapers.length) {
    const prev = Number(localStorage.getItem('dos_wp_idx') ?? -1);
    wpIdx = (isNaN(prev) ? 0 : (prev + 1)) % wallpapers.length;
    localStorage.setItem('dos_wp_idx', String(wpIdx));
    const applyWallpaper = (idx) => {
      const url = wallpapers[idx];
      const bg = document.getElementById('globalWallpaper');
      const heroImg = document.getElementById('heroArtImg');
      const cnt = document.getElementById('heroSceneCounter');
      if (bg) bg.style.backgroundImage = `url('${url}')`;
      if (heroImg) heroImg.src = url;
      if (cnt) cnt.textContent = `${idx + 1}/${wallpapers.length}`;
    };
    applyWallpaper(wpIdx);
    const cycBtn = document.getElementById('cycleBackdropBtn');
    if (cycBtn) {
      cycBtn.addEventListener('click', () => {
        wpIdx = (wpIdx + 1) % wallpapers.length;
        localStorage.setItem('dos_wp_idx', String(wpIdx));
        applyWallpaper(wpIdx);
      });
    }
  }

  // Horizontal Scrolling Walkthrough & Intro Feature Cards
  const WALKTHROUGH_CARDS = [
    { tag: '01 • MULTI-AGENT ORCHESTRATION', title: '32 Specialist AI Agents', desc: 'All 32 specialists stay online—Storyboard, Character Bible, 3D Rigging, VFX, Sound & QA execute via an acyclic DAG.', tab: 'agents', cta: 'Inspect 32 Agents →' },
    { tag: '02 • REAL PROMPT ENGINE', title: 'Dynamic Prompt-to-3D Actors', desc: 'Type any scene ("cat walking", "rocket in space", "robot in city")—our Three.js rig dynamically animates matching characters & settings.', tab: 'create', cta: 'Try Prompt Studio →' },
    { tag: '03 • IMAGE GENERATION', title: 'Bespoke PBR Image Lab', desc: 'Generate high-res 16:9 / 4:3 / 1:1 concept frames with custom seeds & animate any image straight into a cinema video.', tab: 'imagine', cta: 'Open Image Lab →' },
    { tag: '04 • NOISE-FREE AUDIO MATRIX', title: 'Time-Locked Voice & SFX', desc: 'Every act speaks in its exact timestamp window via Edge-TTS while pure harmonic SFX & -14 LUFS ducked music stay noise-free.', tab: 'demos', cta: 'Hear Demo Reels →' },
    { tag: '05 • DOS HYBRID REALITY', title: '2.5D Plates + Optical HUD', desc: 'Combines hand-crafted storybook & UE5 plates with transparent Three.js astrolabe HUD telemetry & volumetric embers.', tab: 'integrations', cta: 'Run Benchmark →' },
    { tag: '06 • AUTOMATED QUALITY GATE', title: '10-Point Verification', desc: 'Continuously inspects frame sharpness, motion delta, luminance, palette lock, A/V drift (<0.05s) and stream integrity.', tab: 'workflows', cta: 'View 20 DAGs →' },
  ];
  const railEl = document.getElementById('studioHorizontalRail');
  if (railEl) {
    railEl.innerHTML = WALKTHROUGH_CARDS.map(c => `
      <article class="rail-card">
        <div>
          <span class="eyebrow">${c.tag}</span>
          <h3>${c.title}</h3>
          <p>${c.desc}</p>
        </div>
        <button type="button" class="apple-btn-glass sm" data-jump="${c.tab}">${c.cta}</button>
      </article>
    `).join('');
    railEl.querySelectorAll('[data-jump]').forEach(b => b.addEventListener('click', () => activateTab(b.dataset.jump)));
    railEl.addEventListener('wheel', ev => {
      if (Math.abs(ev.deltaY) > Math.abs(ev.deltaX)) {
        railEl.scrollLeft += ev.deltaY;
      }
    }, { passive: true });
    document.getElementById('railPrevBtn')?.addEventListener('click', () => { railEl.scrollBy({ left: -360, behavior: 'smooth' }); });
    document.getElementById('railNextBtn')?.addEventListener('click', () => { railEl.scrollBy({ left: 360, behavior: 'smooth' }); });
  }

  // 60-Frame Apple Scroll-Scrub Sequence Controller
  const scrubCanvas = document.getElementById('scrollScrubCanvas');
  if (scrubCanvas) {
    const sctx = scrubCanvas.getContext('2d');
    const TOTAL_SCRUB = 60;
    const preloaded = new Array(TOTAL_SCRUB);
    let drawnOnce = false;
    for (let i = 0; i < TOTAL_SCRUB; i++) {
      const im = new Image();
      im.src = `/static/scroll_frames/frame_${String(i + 1).padStart(3, '0')}.jpg`;
      im.onload = () => {
        if (i === 0 && !drawnOnce) {
          drawnOnce = true;
          sctx.drawImage(im, 0, 0, scrubCanvas.width, scrubCanvas.height);
        }
      };
      preloaded[i] = im;
    }
    const updateScrubOnScroll = () => {
      const stage = document.getElementById('scrollCinemaStage');
      if (!stage || !stage.offsetParent) return;
      const rect = stage.getBoundingClientRect();
      const vh = window.innerHeight || 900;
      const raw = (vh - rect.top) / (vh + rect.height * 0.55);
      const u = Math.max(0, Math.min(1, raw));
      const fIdx = Math.min(TOTAL_SCRUB - 1, Math.floor(u * (TOTAL_SCRUB - 1)));
      const img = preloaded[fIdx];
      if (img && img.complete && img.naturalWidth > 0) {
        sctx.drawImage(img, 0, 0, scrubCanvas.width, scrubCanvas.height);
      }
      const badge = document.getElementById('scrollFrameBadge');
      const bar = document.getElementById('scrollScrubProgress');
      if (badge) badge.textContent = `FRAME ${String(fIdx + 1).padStart(2, '0')} / ${TOTAL_SCRUB}`;
      if (bar) bar.style.width = `${Math.round(u * 100)}%`;
      const pct = u * 100;
      document.querySelectorAll('#scrollMilestones .milestone-item').forEach(item => {
        const [a, b] = item.dataset.range.split('-').map(Number);
        item.classList.toggle('active', pct >= a && pct <= b + (b === 100 ? 1 : 0));
      });
    };
    window.addEventListener('scroll', () => requestAnimationFrame(updateScrubOnScroll), { passive: true });
    updateScrubOnScroll();
  }

  // Verified GitHub Social Media Links in Footer
  if (socialData && socialData.socials) {
    const fBrand = document.getElementById('footerBrand');
    const fAvatar = document.getElementById('footerAvatar');
    const fSocials = document.getElementById('atelierFooterSocials');
    if (fBrand && socialData.brand) fBrand.textContent = socialData.brand;
    if (fAvatar && socialData.avatar_url) fAvatar.src = socialData.avatar_url;
    if (fSocials) {
      fSocials.innerHTML = socialData.socials.map((s, i) => `
        <a href="${s.url}" target="${s.url.startsWith('mailto:') ? '_self' : '_blank'}" rel="noopener" class="${i === 0 ? 'apple-btn-ink' : 'apple-btn-glass'} sm" title="${s.label}">${s.platform}</a>
      `).join('');
    }
  }

  const ramUsedPct = Math.round(((res.total_ram_mb - res.available_ram_mb) / Math.max(1, res.total_ram_mb)) * 100);
  document.getElementById('topTelemetry').textContent = `${agents.active_count || agents.count}/${agents.count} Active • ${res.cpu_cores} Cores • ${res.available_ram_mb} MB Free`;
  document.getElementById('sysMetrics').innerHTML = `
    <div>CPU Threads: <strong>${res.cpu_cores}</strong> • Render Workers: <strong>${res.max_render_workers}</strong></div>
    <div>RAM Usage: <strong>${res.available_ram_mb} MB free / ${res.total_ram_mb} MB</strong>
      <div class="meter-track"><div class="meter-fill" style="width:${ramUsedPct}%"></div></div>
    </div>
    <div>Disk Free: <strong>${res.disk_free_gb} GB</strong> • Preset: <strong>${res.recommended_tier.toUpperCase()}</strong></div>
  `;

  document.getElementById('kpiGrid').innerHTML = `
    <div class="mini-kpi"><div class="val">${agents.count}</div><div class="lbl">AI Agents</div></div>
    <div class="mini-kpi"><div class="val">${skills.count}</div><div class="lbl">Studio Skills</div></div>
    <div class="mini-kpi"><div class="val">${workflows.count}</div><div class="lbl">Workflows</div></div>
    <div class="mini-kpi"><div class="val">${Object.keys(integrations.integrations || {}).length}</div><div class="lbl">Adapters</div></div>
  `;

  const wfSelect = document.getElementById('projWorkflow');
  workflows.workflows.forEach(w => {
    const opt = document.createElement('option');
    opt.value = w.workflow_type;
    opt.textContent = w.name;
    wfSelect.appendChild(opt);
  });

  allAgents = agents.agents || [];
  const depts = [...new Set(allAgents.map(a => a.department))].sort();
  const deptSel = document.getElementById('agentDept');
  depts.forEach(d => {
    const opt = document.createElement('option');
    opt.value = d;
    opt.textContent = d;
    deptSel.appendChild(opt);
  });
  renderAgents();

  document.getElementById('skillsGrid').innerHTML = (skills.skills || []).map(s => `
    <article class="bento-tile">
      <span class="eyebrow">SKILL.MD PLAYBOOK</span>
      <h3 style="margin-bottom:8px;">${s.name}</h3>
      <p style="font-size:13px;color:var(--ink-secondary);line-height:1.5;">${s.description}</p>
    </article>
  `).join('');

  document.getElementById('workflowsGrid').innerHTML = (workflows.workflows || []).map(w => `
    <article class="bento-tile">
      <div class="tile-header">
        <div>
          <span class="eyebrow">${w.workflow_type.toUpperCase()}</span>
          <h3>${w.name}</h3>
        </div>
        <span class="apple-chip terracotta">${(w.required_agents || []).length} core</span>
      </div>
      <p style="font-size:13px;color:var(--ink-secondary);line-height:1.5;margin-bottom:12px;">${w.description}</p>
      <button type="button" class="apple-btn-glass sm launch-wf-btn" data-wf="${w.workflow_type}" data-wfname="${w.name}">Launch in Video Studio →</button>
    </article>
  `).join('');

  document.querySelectorAll('.launch-wf-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      document.getElementById('projWorkflow').value = btn.dataset.wf;
      document.getElementById('projTitle').value = `${btn.dataset.wfname} Showcase`;
      activateTab('create');
    });
  });

  function renderIntegrations(map) {
    document.getElementById('integrationsGrid').innerHTML = Object.entries(map || {}).map(([k, v]) => `
      <article class="bento-tile">
        <div class="tile-header">
          <h3>${v.name || k}</h3>
          <span class="apple-chip ${v.execution_mode === 'native' ? 'ok' : 'warn'}">${(v.execution_mode || (v.available ? 'active' : 'external')).toUpperCase()}</span>
        </div>
        <p style="font-size:13px;color:var(--ink-secondary);line-height:1.5;">${v.notes || v.detail || ''}</p>
      </article>
    `).join('');
  }
  renderIntegrations(integrations.integrations || {});

  document.getElementById('reprobeEnginesBtn').addEventListener('click', async () => {
    const b = document.getElementById('reprobeEnginesBtn');
    b.disabled = true;
    b.textContent = 'Probing...';
    try {
      const fresh = await fetch('/api/integrations/probe', { method: 'POST' }).then(r => r.json());
      renderIntegrations(fresh.integrations || {});
      await loadProjectsAndEvents();
    } finally {
      b.disabled = false;
      b.textContent = 'Re-Probe All Engines';
    }
  });

  document.getElementById('runBenchmarkBtn').addEventListener('click', async () => {
    const b = document.getElementById('runBenchmarkBtn');
    const box = document.getElementById('benchmarkStatusBox');
    b.disabled = true;
    b.textContent = 'Running...';
    box.classList.remove('hidden');
    box.innerHTML = '<strong>Running 3-preset Hybrid Reality compositor benchmark...</strong>';
    try {
      const res = await fetch('/api/research/benchmark', { method: 'POST' }).then(r => r.json());
      box.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
          <strong>Hybrid Benchmark Complete (${(res.experiments || []).length} presets)</strong>
          <span class="apple-chip ok">VERIFIED</span>
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap;">
          ${(res.experiments || []).map(x => `<span class="apple-chip terracotta">${x.style_preset}: ${x.composite_score ?? x.avg_sharpness ?? 'OK'}</span>`).join('')}
        </div>
      `;
      await loadProjectsAndEvents();
    } catch (e) {
      box.innerHTML = `Error: ${e.message}`;
    } finally {
      b.disabled = false;
      b.textContent = 'Run Hybrid Benchmark';
    }
  });

  const DEMO_POSTERS = {
    demo_a_2d_cartoon: '/static/assets/bento_2d_animation.jpg',
    demo_b_3d_vfx: '/static/assets/bento_3d_cinema.jpg',
    demo_c_hybrid_reality: '/static/assets/bento_hybrid_reality.jpg',
  };
  document.getElementById('demosGrid').innerHTML = (demos.demos || []).map(d => {
    const s = (d.summary && Object.keys(d.summary).length) ? d.summary : d;
    const engines = s.render_engines_used || d.render_engines_used || [];
    const qaScore = s.qa_score ?? d.qa_score;
    const duration = s.duration_sec ?? d.duration_sec;
    const poster = DEMO_POSTERS[d.id] || d.storyboard_url || '';
    const wf = s.workflow || d.workflow || '';
    const title = s.title || d.title || d.id;
    return `
      <article class="bento-tile span-4 demo-card">
        <div class="tile-header">
          <div>
            <span class="eyebrow">${(wf || d.id).toUpperCase()}</span>
            <h3>${title}</h3>
          </div>
          ${qaScore !== undefined && qaScore !== null ? `<span class="apple-chip ok">QA ${qaScore}</span>` : ''}
        </div>
        ${d.video_url ? `<video controls preload="none" ${poster ? `poster="${poster}"` : ''} src="${d.video_url}"></video>` : '<p style="color:var(--ink-secondary);">Video pending</p>'}
        <div style="display:flex;gap:6px;flex-wrap:wrap;">
          ${engines.map(e => `<span class="apple-chip terracotta">${e}</span>`).join('')}
          ${duration ? `<span class="apple-chip">${duration}s</span>` : ''}
        </div>
        <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:auto;">
          ${d.video_url ? `<a href="${d.video_url}" download="${d.id}.mp4" class="apple-btn-glass sm" style="text-decoration:none;">Download MP4</a>` : ''}
          <button type="button" class="apple-btn-ink sm remix-demo-btn" data-title="${title.replace(/"/g, '&quot;')}" data-wf="${wf}">Remix in Studio →</button>
        </div>
      </article>
    `;
  }).join('');

  document.querySelectorAll('.remix-demo-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      document.getElementById('projTitle').value = `${btn.dataset.title} (Remix)`;
      if (btn.dataset.wf) document.getElementById('projWorkflow').value = btn.dataset.wf;
      activateTab('create');
    });
  });

  const techs = research.technologies || [];
  document.getElementById('researchPanel').innerHTML = `
    <article class="bento-tile span-12">
      <div class="tile-header">
        <div>
          <span class="eyebrow">R&amp;D LAB</span>
          <h3>Evaluated Open-Source Technologies (${techs.length})</h3>
        </div>
      </div>
      <div class="cards-bento">
        ${techs.map(t => `
          <div class="mini-kpi">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
              <strong>${t.name}</strong>
              <span class="apple-chip ${t.installed_locally ? 'ok' : 'warn'}">${t.composite_score}</span>
            </div>
            <div style="font-size:12px;color:var(--ink-secondary);">${t.license} • ${t.hardware_compatibility}</div>
          </div>
        `).join('')}
      </div>
    </article>
  `;

  await Promise.all([loadProjectsAndEvents(), loadImageGallery()]);
}

document.getElementById('refreshBtn').addEventListener('click', loadProjectsAndEvents);

// Non-blocking Async Video Studio Production with Live Keyframe Preview
document.getElementById('produceForm').addEventListener('submit', async ev => {
  ev.preventDefault();
  if (pollHandle) clearInterval(pollHandle);

  const btn = document.getElementById('produceSubmit');
  const hint = document.getElementById('produceStateHint');
  const progWrap = document.getElementById('jobProgressWrap');
  const pctChip = document.getElementById('jobPctChip');
  const barFill = document.getElementById('jobBarFill');
  const stageMsg = document.getElementById('jobStageMsg');
  const elapsedEl = document.getElementById('jobElapsed');
  const box = document.getElementById('produceResultBox');
  const out = document.getElementById('produceOutput');

  btn.disabled = true;
  progWrap.classList.remove('hidden');
  pctChip.textContent = 'RUNNING';
  barFill.style.width = '4%';
  stageMsg.textContent = 'Dispatching 32 agents...';
  hint.textContent = 'Running non-blocking studio pipeline...';
  out.textContent = 'Streaming live job telemetry...';

  try {
    const startRes = await fetch('/api/produce/start', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        title: document.getElementById('projTitle').value,
        workflow: document.getElementById('projWorkflow').value || null,
        quality_tier: document.getElementById('projQuality').value,
        target_duration_sec: Number(document.getElementById('projDuration').value),
        brief: document.getElementById('projBrief').value,
        activate_all_agents: document.getElementById('activateAllAgentsToggle').checked,
        source_image_path: document.getElementById('sourceImagePath').value || null,
      }),
    }).then(r => r.json());

    const jobId = startRes.job_id;
    let lastPreviewShown = '';

    pollHandle = setInterval(async () => {
      try {
        const job = await fetchJson(`/api/jobs/${jobId}`);
        barFill.style.width = `${job.percent || 5}%`;
        pctChip.textContent = `${job.percent || 5}%`;
        stageMsg.textContent = job.message || 'Processing...';
        elapsedEl.textContent = `${job.elapsed_sec ?? 0}s`;

        if (job.preview_image_url && !job.video_url && lastPreviewShown !== job.preview_image_url) {
          lastPreviewShown = job.preview_image_url;
          box.innerHTML = `
            <span class="apple-chip terracotta" style="align-self:flex-start;">Live Generated Keyframe Preview</span>
            <img src="${job.preview_image_url}" alt="Generated keyframe preview" />
          `;
        }

        if (job.status === 'completed' || job.status === 'completed_with_qa_warnings') {
          clearInterval(pollHandle);
          pollHandle = null;
          const qa = job.qa;
          box.innerHTML = `
            <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-bottom:8px;">
              <span class="apple-chip ok">${job.status}</span>
              ${qa ? `<span class="apple-chip terracotta">QA ${qa.overall_score}/100</span>` : ''}
              <span class="apple-chip">${job.agents_executed || 32}/32 agents</span>
              ${job.video_url ? `<a href="${job.video_url}" download="${job.project_id}.mp4" class="apple-btn-glass sm" style="margin-left:auto;text-decoration:none;">Download MP4</a>` : ''}
            </div>
            ${job.video_url ? `<video controls playsinline ${job.preview_image_url ? `poster="${job.preview_image_url}"` : ''} src="${job.video_url}"></video>` : ''}
          `;
          out.textContent = JSON.stringify({ project_id: job.project_id, agents_executed: job.agents_executed, elapsed_sec: job.elapsed_sec, qa }, null, 2);
          hint.textContent = `Completed in ${job.elapsed_sec}s`;
          btn.disabled = false;
          await loadProjectsAndEvents();
        } else if (job.status === 'failed') {
          clearInterval(pollHandle);
          pollHandle = null;
          pctChip.textContent = 'FAILED';
          hint.textContent = job.message || 'Generation failed';
          out.textContent = job.error || 'Unknown error';
          btn.disabled = false;
        }
      } catch (e) {
        console.error(e);
      }
    }, 650);
  } catch (err) {
    hint.textContent = 'Error: ' + err.message;
    btn.disabled = false;
  }
});

boot().catch(err => console.error(err));
