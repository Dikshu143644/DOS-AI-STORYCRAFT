const dockBtns = document.querySelectorAll('.dock-btn');
const panels = document.querySelectorAll('.tab-panel');
let allAgents = [];

function activateTab(tabName) {
  dockBtns.forEach(b => b.classList.toggle('active', b.dataset.tab === tabName));
  panels.forEach(p => p.classList.toggle('active', p.id === `tab-${tabName}`));
}

dockBtns.forEach(btn => btn.addEventListener('click', () => activateTab(btn.dataset.tab)));
document.querySelectorAll('[data-jump]').forEach(el => {
  el.addEventListener('click', () => activateTab(el.dataset.jump));
});

// iOS Segmented Control for Quality Tier
document.querySelectorAll('#qualitySeg .seg-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('#qualitySeg .seg-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById('projQuality').value = btn.dataset.val;
  });
});

// Duration range label
const durSlider = document.getElementById('projDuration');
durSlider.addEventListener('input', () => {
  document.getElementById('durLabel').textContent = `${durSlider.value}s`;
});

// Quick Sample Brief Pills
const SAMPLES = {
  cinema: {
    title: 'DOS AI StoryCraft',
    workflow: 'cinematic_film',
    brief: 'Create a cinematic 3D animated film: a boy in his lamp-lit study watches a glowing star orb, journeys with his crystal star sprite to awaken an ancient mossy stone gate, and converges into the 3D DOS AI StoryCraft emblem.',
  },
  cartoon: {
    title: 'Pip the Paper Fox & the Clockwork Moon',
    workflow: '2d_cartoon',
    brief: 'Create a 2D cartoon story about Pip, a cheerful origami fox who explores a lantern workshop and winds the giant golden clockwork gears back to life.',
  },
  hybrid: {
    title: 'Lanterns Across Two Worlds',
    workflow: 'hybrid_reality',
    brief: 'Create a DOS Hybrid Reality Animation combining 3D PBR ancient stone ruins and studio glass cards with transparent holographic HUD runes, volumetric god-rays, and firefly particles.',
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
          <span class="ios-eyebrow">${a.department.toUpperCase()}</span>
          <h3>${a.name}</h3>
        </div>
        <span class="ios-chip">${a.agent_id}</span>
      </div>
      <p style="font-size:13px;color:var(--text-secondary);line-height:1.5;margin-bottom:10px;">${a.description}</p>
      <div style="display:flex;flex-wrap:wrap;gap:6px;">
        ${(a.skills || []).slice(0, 4).map(s => `<span class="ios-chip accent">${s}</span>`).join('')}
      </div>
    </article>
  `).join('');
}

document.getElementById('agentSearch').addEventListener('input', renderAgents);
document.getElementById('agentDept').addEventListener('change', renderAgents);

async function openProjectModal(projectId) {
  const data = await fetchJson(`/api/projects/${projectId}`);
  document.getElementById('modalTitle').textContent = data.request?.title || projectId;
  const qa = (data.qa_reports || []).slice(-1)[0];
  document.getElementById('modalBody').innerHTML = `
    <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px;">
      <span class="ios-chip accent">${data.plan?.detected_workflow || 'auto'}</span>
      <span class="ios-chip ${qa?.passed ? 'ok' : 'warn'}">QA: ${qa ? qa.overall_score + '/100' : 'N/A'}</span>
      <span class="ios-chip">${data.request?.quality_tier || 'standard'}</span>
    </div>
    ${data.video_url ? `<video controls src="${data.video_url}"></video>` : ''}
    ${data.storyboard_url ? `<h4 style="margin-top:16px;">Storyboard Contact Sheet</h4><img src="${data.storyboard_url}" alt="Storyboard"/>` : ''}
    ${qa ? `<h4 style="margin-top:16px;">QA Checks (${qa.checks.length})</h4><div class="glass-list" style="margin-top:8px;">${qa.checks.map(c => `<div class="project-row"><span>${c.check_name}</span><span class="ios-chip ${c.passed ? 'ok' : 'warn'}">${c.score}</span></div>`).join('')}</div>` : ''}
  `;
  document.getElementById('projectModal').classList.remove('hidden');
}

document.getElementById('closeModal').addEventListener('click', () => {
  document.getElementById('projectModal').classList.add('hidden');
});
document.querySelector('.modal-backdrop').addEventListener('click', () => {
  document.getElementById('projectModal').classList.add('hidden');
});

async function loadProjectsAndEvents() {
  const [projects, events] = await Promise.all([
    fetchJson('/api/projects'),
    fetchJson('/api/events'),
  ]);
  document.getElementById('projectsList').innerHTML = projects.projects.length
    ? projects.projects.map(p => `
      <div class="project-row" data-pid="${p.project_id}">
        <div>
          <strong>${p.title}</strong>
          <div style="font-size:12px;color:var(--text-secondary);">${p.workflow || 'auto'} • ${p.status}</div>
        </div>
        <span class="ios-chip ${p.qa_passed ? 'ok' : 'warn'}">${p.qa_score !== null ? 'QA ' + p.qa_score : 'PLANNED'}</span>
      </div>
    `).join('')
    : '<p style="color:var(--text-secondary);font-size:13px;">No studio projects executed yet.</p>';

  document.querySelectorAll('[data-pid]').forEach(row => {
    row.addEventListener('click', () => openProjectModal(row.dataset.pid));
  });

  document.getElementById('eventsList').innerHTML = (events.events || []).slice(-18).reverse().map(e => `
    <div class="event-item"><strong>[${e.source}]</strong> ${e.message}</div>
  `).join('') || '<div class="event-item">Studio event bus ready.</div>';
}

async function boot() {
  const [res, agents, skills, workflows, integrations, demos, research] = await Promise.all([
    fetchJson('/api/resources'),
    fetchJson('/api/agents'),
    fetchJson('/api/skills'),
    fetchJson('/api/workflows'),
    fetchJson('/api/integrations'),
    fetchJson('/api/demos'),
    fetchJson('/api/research'),
  ]);

  const ramUsedPct = Math.round(((res.total_ram_mb - res.available_ram_mb) / Math.max(1, res.total_ram_mb)) * 100);
  document.getElementById('topTelemetry').textContent = `${res.cpu_cores} Cores • ${res.available_ram_mb} MB Free • ${res.recommended_tier.toUpperCase()}`;
  document.getElementById('tierChip').textContent = res.recommended_tier.toUpperCase();
  document.getElementById('sysMetrics').innerHTML = `
    <div>CPU Threads: <strong>${res.cpu_cores}</strong> • Max Workers: <strong>${res.max_render_workers}</strong></div>
    <div>RAM Free: <strong>${res.available_ram_mb} / ${res.total_ram_mb} MB</strong>
      <div class="meter-track"><div class="meter-fill" style="width:${ramUsedPct}%"></div></div>
    </div>
    <div>Disk Free: <strong>${res.disk_free_gb} GB</strong></div>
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
      <span class="ios-eyebrow">SKILL.MD PLAYBOOK</span>
      <h3 style="margin-bottom:8px;">${s.name}</h3>
      <p style="font-size:13px;color:var(--text-secondary);line-height:1.5;">${s.description}</p>
    </article>
  `).join('');

  document.getElementById('workflowsGrid').innerHTML = (workflows.workflows || []).map(w => `
    <article class="bento-tile">
      <div class="tile-header">
        <div>
          <span class="ios-eyebrow">${w.workflow_type.toUpperCase()}</span>
          <h3>${w.name}</h3>
        </div>
        <span class="ios-chip accent">${(w.required_agents || []).length} agents</span>
      </div>
      <p style="font-size:13px;color:var(--text-secondary);line-height:1.5;">${w.description}</p>
    </article>
  `).join('');

  document.getElementById('integrationsGrid').innerHTML = Object.entries(integrations.integrations || {}).map(([k, v]) => `
    <article class="bento-tile">
      <div class="tile-header">
        <h3>${v.name || k}</h3>
        <span class="ios-chip ${v.execution_mode === 'native' ? 'ok' : 'warn'}">${(v.execution_mode || (v.available ? 'active' : 'external')).toUpperCase()}</span>
      </div>
      <p style="font-size:13px;color:var(--text-secondary);line-height:1.5;">${v.notes || v.detail || ''}</p>
    </article>
  `).join('');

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
    return `
      <article class="bento-tile span-4 demo-card">
        <div class="tile-header">
          <div>
            <span class="ios-eyebrow">${(s.workflow || d.workflow || d.id).toUpperCase()}</span>
            <h3>${s.title || d.title || d.id}</h3>
          </div>
          ${qaScore !== undefined && qaScore !== null ? `<span class="ios-chip ok">QA ${qaScore}</span>` : ''}
        </div>
        ${d.video_url ? `<video controls preload="metadata" ${poster ? `poster="${poster}"` : ''} src="${d.video_url}"></video>` : '<p style="color:var(--text-secondary);">Video pending</p>'}
        <div style="display:flex;gap:6px;flex-wrap:wrap;">
          ${engines.map(e => `<span class="ios-chip accent">${e}</span>`).join('')}
          ${duration ? `<span class="ios-chip">${duration}s</span>` : ''}
        </div>
      </article>
    `;
  }).join('');

  const techs = research.technologies || [];
  document.getElementById('researchPanel').innerHTML = `
    <article class="bento-tile span-12">
      <div class="tile-header">
        <div>
          <span class="ios-eyebrow">AUTONOMOUS R&amp;D ENGINE</span>
          <h3>Evaluated Open-Source Technologies (${techs.length})</h3>
        </div>
      </div>
      <div class="cards-bento">
        ${techs.map(t => `
          <div class="mini-kpi">
            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;">
              <strong>${t.name}</strong>
              <span class="ios-chip ${t.installed_locally ? 'ok' : 'warn'}">${t.composite_score}</span>
            </div>
            <div style="font-size:12px;color:var(--text-secondary);">${t.license} • ${t.hardware_compatibility}</div>
          </div>
        `).join('')}
      </div>
    </article>
  `;

  await loadProjectsAndEvents();
}

document.getElementById('refreshBtn').addEventListener('click', loadProjectsAndEvents);

document.getElementById('produceForm').addEventListener('submit', async (ev) => {
  ev.preventDefault();
  const btn = document.getElementById('produceSubmit');
  const hint = document.getElementById('produceStateHint');
  const out = document.getElementById('produceOutput');
  const box = document.getElementById('produceResultBox');

  btn.disabled = true;
  hint.textContent = 'Executing Director DAG & Rendering Media...';
  out.textContent = 'Running multi-agent pipeline...';

  try {
    const r = await fetch('/api/produce', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        title: document.getElementById('projTitle').value,
        workflow: document.getElementById('projWorkflow').value || null,
        quality_tier: document.getElementById('projQuality').value,
        target_duration_sec: Number(document.getElementById('projDuration').value),
        brief: document.getElementById('projBrief').value,
      }),
    });
    const data = await r.json();
    const qa = (data.qa_reports || []).slice(-1)[0];
    box.innerHTML = `
      <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:10px;">
        <span class="ios-chip ok">${data.status}</span>
        ${qa ? `<span class="ios-chip accent">QA ${qa.overall_score}/100</span>` : ''}
      </div>
      ${data.video_url ? `<video controls src="${data.video_url}"></video>` : ''}
    `;
    out.textContent = JSON.stringify({ project_id: data.project_id, status: data.status, qa }, null, 2);
    hint.textContent = 'Production complete!';
    await loadProjectsAndEvents();
  } catch (err) {
    hint.textContent = 'Error: ' + err.message;
  } finally {
    btn.disabled = false;
  }
});

boot().catch(err => console.error(err));
