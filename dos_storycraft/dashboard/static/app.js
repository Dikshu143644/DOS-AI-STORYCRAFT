const tabs = document.querySelectorAll('.nav-btn');
const panels = document.querySelectorAll('.tab-panel');
const tabTitle = document.getElementById('tabTitle');

tabs.forEach(btn => {
  btn.addEventListener('click', () => {
    tabs.forEach(b => b.classList.remove('active'));
    panels.forEach(p => p.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById(`tab-${btn.dataset.tab}`).classList.add('active');
    tabTitle.textContent = btn.textContent;
  });
});

async function fetchJson(url) {
  const r = await fetch(url);
  return r.json();
}

async function boot() {
  const [res, agents, skills, workflows, integrations, projects, demos, research, events] = await Promise.all([
    fetchJson('/api/resources'),
    fetchJson('/api/agents'),
    fetchJson('/api/skills'),
    fetchJson('/api/workflows'),
    fetchJson('/api/integrations'),
    fetchJson('/api/projects'),
    fetchJson('/api/demos'),
    fetchJson('/api/research'),
    fetchJson('/api/events'),
  ]);

  document.getElementById('sysMetrics').innerHTML = `
    CPU Cores: <b>${res.cpu_cores}</b><br/>
    RAM Free: <b>${res.available_ram_mb} / ${res.total_ram_mb} MB</b><br/>
    Disk Free: <b>${res.disk_free_gb} GB</b><br/>
    Recommended: <b>${res.recommended_tier}</b><br/>
    Max Workers: <b>${res.max_render_workers}</b>
  `;

  document.getElementById('kpiGrid').innerHTML = `
    <div class="kpi"><div class="val">${agents.count}</div><div class="lbl">Specialist Agents</div></div>
    <div class="kpi"><div class="val">${skills.count}</div><div class="lbl">Reusable Skills</div></div>
    <div class="kpi"><div class="val">${workflows.count}</div><div class="lbl">Video Workflows</div></div>
    <div class="kpi"><div class="val">${Object.keys(integrations.integrations || {}).length}</div><div class="lbl">Software Adapters</div></div>
    <div class="kpi"><div class="val">${projects.projects.length}</div><div class="lbl">Studio Projects</div></div>
    <div class="kpi"><div class="val">${demos.demos.length}</div><div class="lbl">Demo Reels</div></div>
  `;

  const wfSelect = document.getElementById('projWorkflow');
  workflows.workflows.forEach(w => {
    const opt = document.createElement('option');
    opt.value = w.workflow_type;
    opt.textContent = w.name;
    wfSelect.appendChild(opt);
  });

  document.getElementById('agentsGrid').innerHTML = agents.agents.map(a => `
    <div class="card">
      <h3>${a.name}</h3>
      <p style="font-size:12px;color:#94a3b8;margin-bottom:8px;">${a.description}</p>
      <span class="tag">${a.department}</span>
      <span class="tag">${a.agent_id}</span>
      <div style="margin-top:6px;">${(a.skills || []).map(s => `<span class="tag">${s}</span>`).join('')}</div>
    </div>
  `).join('');

  document.getElementById('skillsGrid').innerHTML = skills.skills.map(s => `
    <div class="card">
      <h3>${s.name}</h3>
      <p style="font-size:12px;color:#94a3b8;">${s.description}</p>
    </div>
  `).join('');

  document.getElementById('workflowsGrid').innerHTML = workflows.workflows.map(w => `
    <div class="card">
      <h3>${w.name}</h3>
      <p style="font-size:12px;color:#94a3b8;margin-bottom:8px;">${w.description}</p>
      <span class="tag">${w.workflow_type}</span>
      <span class="tag">${(w.required_agents || []).length} agents</span>
    </div>
  `).join('');

  document.getElementById('integrationsGrid').innerHTML = Object.entries(integrations.integrations || {}).map(([k, v]) => `
    <div class="card">
      <h3>${k}</h3>
      <span class="tag ${v.available ? 'ok' : 'warn'}">${v.available ? 'ACTIVE' : 'STUB / EXTERNAL'}</span>
      <p style="font-size:12px;color:#94a3b8;margin-top:8px;">${v.detail || ''}</p>
    </div>
  `).join('');

  document.getElementById('projectsList').innerHTML = projects.projects.length
    ? projects.projects.map(p => `<div style="padding:8px 0;border-bottom:1px solid #27344f;"><b>${p.title}</b> (${p.workflow || 'auto'}) — <span class="tag">${p.status}</span> ${p.qa_score !== null ? `QA: ${p.qa_score}` : ''}</div>`).join('')
    : 'No studio projects executed yet.';

  document.getElementById('eventsList').innerHTML = events.events.slice(-20).reverse().map(e => `<div>[${e.source}] ${e.message}</div>`).join('') || 'No events yet.';

  document.getElementById('demosGrid').innerHTML = demos.demos.map(d => `
    <div class="card">
      <h3>${d.id}</h3>
      ${d.video_url ? `<video controls src="${d.video_url}"></video>` : '<p style="color:#94a3b8;font-size:12px;">Not rendered yet</p>'}
      <div style="margin-top:8px;">${d.files.map(f => `<span class="tag">${f}</span>`).join('')}</div>
    </div>
  `).join('') || '<div class="card">Run demos/run_demos.py to generate Demo A, B, and C.</div>';

  document.getElementById('researchPanel').innerHTML = `<h3>Autonomous R&amp;D Catalog</h3><pre style="font-size:12px;color:#94a3b8;white-space:pre-wrap;">${JSON.stringify(research, null, 2)}</pre>`;
}

document.getElementById('produceForm').addEventListener('submit', async (ev) => {
  ev.preventDefault();
  const out = document.getElementById('produceOutput');
  out.textContent = 'Executing Central Production Director pipeline...';
  const r = await fetch('/api/produce', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
      title: document.getElementById('projTitle').value,
      workflow: document.getElementById('projWorkflow').value || null,
      quality_tier: document.getElementById('projQuality').value,
      target_duration_sec: Number(document.getElementById('projDuration').value),
      brief: document.getElementById('projBrief').value,
    }),
  });
  const data = await r.json();
  out.textContent = JSON.stringify({project_id: data.project_id, status: data.status, final_video_path: data.final_video_path, qa_reports: data.qa_reports}, null, 2);
});

boot().catch(err => console.error(err));
