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

let allAgents = [];

async function fetchJson(url) {
  const r = await fetch(url);
  return r.json();
}

function renderAgents() {
  const q = (document.getElementById('agentSearch')?.value || '').trim().toLowerCase();
  const dept = document.getElementById('agentDeptFilter')?.value || '';
  const filtered = allAgents.filter(a => {
    if (dept && a.department !== dept) return false;
    if (!q) return true;
    const hay = `${a.name} ${a.agent_id} ${a.department} ${a.description} ${(a.skills || []).join(' ')}`.toLowerCase();
    return hay.includes(q);
  });
  document.getElementById('agentsGrid').innerHTML = filtered.map(a => `
    <div class="card">
      <h3>${a.name}</h3>
      <p style="font-size:12px;color:#94a3b8;margin-bottom:8px;">${a.description}</p>
      <span class="tag">${a.department}</span>
      <span class="tag">${a.agent_id}</span>
      <div style="margin-top:6px;">${(a.skills || []).map(s => `<span class="tag">${s}</span>`).join('')}</div>
    </div>
  `).join('') || '<div class="card">No matching agents found.</div>';
}

async function inspectProject(projectId) {
  const box = document.getElementById('projectInspector');
  box.style.display = 'block';
  box.innerHTML = `<p style="color:#94a3b8;">Loading project <b>${projectId}</b>...</p>`;
  const p = await fetchJson(`/api/projects/${encodeURIComponent(projectId)}`);
  const qa = (p.qa_reports && p.qa_reports.length) ? p.qa_reports[p.qa_reports.length - 1] : null;
  const checksHtml = qa
    ? qa.checks.map(c => `<li><span class="tag ${c.passed ? 'ok' : 'warn'}">${c.passed ? 'PASS' : 'FAIL'}</span> <b>${c.check_name}</b> (${c.score.toFixed(1)}) — ${c.details}</li>`).join('')
    : '<li>No QA report generated yet.</li>';

  box.innerHTML = `
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
      <h3>${p.request.title} <span class="tag">${p.project_id}</span></h3>
      <button class="nav-btn" onclick="document.getElementById('projectInspector').style.display='none'">Close</button>
    </div>
    <p style="font-size:12px;color:#94a3b8;margin-bottom:10px;">${p.request.brief}</p>
    <div style="margin-bottom:12px;">
      <span class="tag">${p.plan ? p.plan.detected_workflow : 'auto'}</span>
      <span class="tag">${p.request.quality_tier}</span>
      <span class="tag">${p.scenes.length} scenes</span>
      <span class="tag">${Object.keys(p.characters || {}).length} characters</span>
      ${qa ? `<span class="tag ${qa.passed ? 'ok' : 'warn'}">QA ${qa.overall_score}/100</span>` : ''}
    </div>
    <div class="split-grid">
      <div>
        ${p.video_url ? `<video controls src="${p.video_url}"></video>` : '<p style="color:#94a3b8;font-size:12px;">No video rendered yet.</p>'}
      </div>
      <div>
        ${p.storyboard_url ? `<img src="${p.storyboard_url}" alt="Storyboard" class="preview-img" />` : ''}
        <h4 style="margin:10px 0 6px;font-size:13px;">Quality Checks</h4>
        <ul class="qa-list">${checksHtml}</ul>
      </div>
    </div>
  `;
}
window.inspectProject = inspectProject;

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
  if (wfSelect.options.length <= 1) {
    workflows.workflows.forEach(w => {
      const opt = document.createElement('option');
      opt.value = w.workflow_type;
      opt.textContent = w.name;
      wfSelect.appendChild(opt);
    });
  }

  allAgents = agents.agents || [];
  const deptSelect = document.getElementById('agentDeptFilter');
  if (deptSelect && deptSelect.options.length <= 1) {
    [...new Set(allAgents.map(a => a.department))].sort().forEach(dept => {
      const opt = document.createElement('option');
      opt.value = dept;
      opt.textContent = dept;
      deptSelect.appendChild(opt);
    });
  }
  renderAgents();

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
      <p style="font-size:12px;color:#94a3b8;margin-top:8px;">${v.detail || v.notes || ''}</p>
    </div>
  `).join('');

  document.getElementById('projectsList').innerHTML = projects.projects.length
    ? projects.projects.map(p => `
        <div class="proj-row" onclick="inspectProject('${p.project_id}')">
          <div>
            <b>${p.title}</b> <span style="color:#64748b;">(${p.workflow || 'auto'})</span>
          </div>
          <div>
            <span class="tag">${p.status}</span>
            ${p.qa_score !== null ? `<span class="tag ${p.qa_passed ? 'ok' : 'warn'}">QA ${p.qa_score}</span>` : ''}
          </div>
        </div>
      `).join('')
    : 'No studio projects executed yet.';

  document.getElementById('eventsList').innerHTML = events.events.slice(-20).reverse().map(e => `<div>[${e.source}] ${e.message}</div>`).join('') || 'No events yet.';

  document.getElementById('demosGrid').innerHTML = demos.demos.map(d => `
    <div class="card">
      <h3>${d.title || d.id}</h3>
      <div style="margin-bottom:8px;">
        <span class="tag">${d.id}</span>
        ${d.workflow ? `<span class="tag">${d.workflow}</span>` : ''}
        ${d.duration_sec ? `<span class="tag">${d.duration_sec}s</span>` : ''}
        ${d.qa_score !== null && d.qa_score !== undefined ? `<span class="tag ${d.qa_passed ? 'ok' : 'warn'}">QA ${d.qa_score}/100</span>` : ''}
      </div>
      ${d.video_url ? `<video controls src="${d.video_url}"></video>` : '<p style="color:#94a3b8;font-size:12px;">Not rendered yet</p>'}
      ${d.storyboard_url ? `<img src="${d.storyboard_url}" alt="${d.id} storyboard" class="preview-img" style="margin-top:8px;" />` : ''}
      <div style="margin-top:8px;">${(d.render_engines_used || []).map(e => `<span class="tag ok">${e}</span>`).join('')}</div>
      <div style="margin-top:6px;">${d.files.map(f => `<span class="tag">${f}</span>`).join('')}</div>
    </div>
  `).join('') || '<div class="card">Run demos/run_demos.py to generate Demo A, B, and C.</div>';

  document.getElementById('researchPanel').innerHTML = `<h3>Autonomous R&amp;D Catalog</h3><pre style="font-size:12px;color:#94a3b8;white-space:pre-wrap;">${JSON.stringify(research, null, 2)}</pre>`;
}

document.getElementById('agentSearch')?.addEventListener('input', renderAgents);
document.getElementById('agentDeptFilter')?.addEventListener('change', renderAgents);

document.getElementById('produceForm').addEventListener('submit', async (ev) => {
  ev.preventDefault();
  const statusPill = document.getElementById('studioStatus');
  const out = document.getElementById('produceOutput');
  statusPill.textContent = 'RENDERING';
  out.textContent = 'Executing Central Production Director pipeline...';
  try {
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
    await boot();
    statusPill.textContent = 'READY';
  } catch (err) {
    out.textContent = `Production error: ${err}`;
    statusPill.textContent = 'ERROR';
  }
});

boot().catch(err => console.error(err));
