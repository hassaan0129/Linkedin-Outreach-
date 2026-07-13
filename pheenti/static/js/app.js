const DAYS = ['Mon','Tue','Wed','Thu','Fri','Sat','Sun'];
const TAG_LABEL  = {post:'Post',connect:'Connect',dm:'DM',upwork:'Upwork',habit:'Habit'};
const TAG_CLASS  = {post:'tag-post',connect:'tag-connect',dm:'tag-dm',upwork:'tag-upwork',habit:'tag-habit'};
const STATUS_LABEL = {new:'Found',connected:'Connected',engaged:'Engaged',dmd:'DM sent',replied:'Replied'};
const STATUS_CLASS = {new:'s-new',connected:'s-connected',engaged:'s-engaged',dmd:'s-dmd',replied:'s-replied'};
const NEXT_STATUS  = {new:'connected',connected:'engaged',engaged:'dmd',dmd:'replied',replied:'replied'};
const NEXT_LABEL   = {new:'Connected',connected:'Engaged',engaged:'DM sent',dmd:'Replied',replied:'Done'};

const HABIT_META = [
  {key:'gym',          label:'Gym',                    icon:'ti-barbell',         color:'on-teal',   iconBg:'#E1F5EE', iconColor:'#085041'},
  {key:'reading',      label:'Read 20 pages',          icon:'ti-book',            color:'on-teal',   iconBg:'#E1F5EE', iconColor:'#085041'},
  {key:'github_commit',label:'GitHub commit',          icon:'ti-brand-github',    color:'on-teal',   iconBg:'#E1F5EE', iconColor:'#085041'},
  {key:'german',       label:'German (Nicos Weg)',     icon:'ti-language',        color:'on-purple', iconBg:'#EEEDFE', iconColor:'#3C3489'},
  {key:'linkedin_post',label:'LinkedIn post',          icon:'ti-brand-linkedin',  color:'on-purple', iconBg:'#EEEDFE', iconColor:'#3C3489'},
  {key:'outreach',     label:'Outreach (DMs/connects)',icon:'ti-send',            color:'on-purple', iconBg:'#EEEDFE', iconColor:'#3C3489'},
  {key:'no_phone',     label:'No phone before/after sleep', icon:'ti-device-mobile-off', color:'on-amber', iconBg:'#FAEEDA', iconColor:'#633806'},
  {key:'no_sugar',     label:'No sugar',               icon:'ti-candy-off',       color:'on-amber',  iconBg:'#FAEEDA', iconColor:'#633806'},
  {key:'no_porn',      label:'No porn / NoFap',        icon:'ti-eye-off',         color:'on-amber',  iconBg:'#FAEEDA', iconColor:'#633806'},
];

let currentDay = todayIndex();
let currentFilter = 'all';
let weekTasksCache = {};
let allProspects = [];

function todayIndex() {
  const d = new Date().getDay();
  return d === 0 ? 6 : d - 1;
}

function esc(s) {
  return String(s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;');
}

async function api(method, url, body) {
  const opts = {method, headers:{'Content-Type':'application/json'}};
  if (body) opts.body = JSON.stringify(body);
  try {
    const r = await fetch(url, opts);
    if (!r.ok) return null;
    return r.json();
  } catch(e) { console.error(e); return null; }
}

// ── PAGE SWITCHING ──────────────────────────────────────
function switchPage(name) {
  document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));
  document.querySelectorAll('.nav-item, .mobile-nav-item').forEach(n => n.classList.remove('active'));
  document.getElementById('page-'+name).classList.add('active');
  document.querySelectorAll(`[data-page="${name}"]`).forEach(el => el.classList.add('active'));
  if (name === 'week')      loadWeek();
  if (name === 'habits')    loadHabits();
  if (name === 'prospects') loadProspects();
  if (name === 'content')   loadContent();
}

document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.nav-item, .mobile-nav-item').forEach(btn => {
    btn.addEventListener('click', () => switchPage(btn.dataset.page));
  });
  document.querySelectorAll('.filter-chip').forEach(chip => {
    chip.addEventListener('click', () => {
      document.querySelectorAll('.filter-chip').forEach(c => c.classList.remove('active'));
      chip.classList.add('active');
      currentFilter = chip.dataset.filter;
      renderProspects();
    });
  });
  document.getElementById('new-task-label')?.addEventListener('keydown', e => { if (e.key==='Enter') addTask(); });
  document.getElementById('new-idea')?.addEventListener('keydown', e => { if (e.key==='Enter') addIdea(); });
  loadWeek();
  loadProspectBadge();
});

// ── WEEK ────────────────────────────────────────────────
async function loadWeek() {
  const data = await api('GET', `/api/tasks/?week=${window.WEEK_START}`);
  if (!data) return;
  weekTasksCache = data.tasks;

  // Week title from Jinja
  const title = document.getElementById('week-title');
  if (title && window.WEEK_LABEL) title.textContent = window.WEEK_LABEL;

  renderWeekSub(data.tasks);
  renderMetrics(data.tasks);
  renderDayTabs();
  renderTaskList(currentDay);
}

function renderWeekSub(tasks) {
  const monday = new Date(window.WEEK_START + 'T00:00:00');
  const sunday = new Date(monday); sunday.setDate(monday.getDate() + 6);
  const fmt = d => d.toLocaleDateString('en-GB', {day:'numeric', month:'short'});
  const todayTasks = tasks[todayIndex()] || [];
  const remaining = todayTasks.filter(t => !t.done).length;
  document.getElementById('week-sub').textContent =
    `${fmt(monday)} – ${fmt(sunday)}  ·  ${remaining} task${remaining===1?'':'s'} left today`;
}

function renderMetrics(tasks) {
  let done=0, total=0, posts=0, connects=0, dms=0, github=0;
  Object.values(tasks).forEach(arr => arr.forEach(t => {
    total++;
    if (t.done) {
      done++;
      if (t.task_type==='post')    posts++;
      if (t.task_type==='connect') connects++;
      if (t.task_type==='dm')      dms++;
    }
    if (t.task_type==='habit' && t.label.toLowerCase().includes('github') && t.done) github++;
  }));
  document.getElementById('week-metrics').innerHTML = `
    <div class="metric"><div class="metric-label">Tasks done</div><div class="metric-val">${done}<span>/${total}</span></div><div class="metric-sub">this week</div></div>
    <div class="metric"><div class="metric-label">Posts</div><div class="metric-val">${posts}<span>/2</span></div><div class="metric-sub">target 2/week</div></div>
    <div class="metric"><div class="metric-label">Outreach days</div><div class="metric-val">${dms + connects}</div><div class="metric-sub">connects + DMs</div></div>
    <div class="metric"><div class="metric-label">GitHub</div><div class="metric-val">${github}<span>/7</span></div><div class="metric-sub">commits this week</div></div>`;
}

function renderDayTabs() {
  const ti = todayIndex();
  document.getElementById('day-tabs').innerHTML = DAYS.map((d, i) => {
    const isToday  = i === ti;
    const isActive = i === currentDay;
    return `<button class="day-tab${isToday?' today':''}${isActive?' active':''}" onclick="selectDay(${i})">${d}${isToday?' · today':''}</button>`;
  }).join('');
}

function selectDay(idx) {
  currentDay = idx;
  renderDayTabs();
  renderTaskList(idx);
}

function renderTaskList(dayIdx) {
  const tasks = weekTasksCache[dayIdx] || [];
  const el = document.getElementById('task-list');
  if (!tasks.length) {
    el.innerHTML = '<div class="empty" style="padding:24px 0"><p>No tasks — add one below.</p></div>';
    return;
  }
  el.innerHTML = tasks.map(t => `
    <div class="task-row${t.done?' done-row':''}" onclick="toggleTask(${t.id}, ${!t.done})">
      <div class="task-check${t.done?' done':""}">
        ${t.done ? '<i class="ti ti-check" aria-hidden="true"></i>' : ''}
      </div>
      <span class="task-label">${esc(t.label)}</span>
      <span class="task-tag ${TAG_CLASS[t.task_type]||'tag-habit'}">${TAG_LABEL[t.task_type]||'Habit'}</span>
    </div>`).join('');
}

async function toggleTask(id, done) {
  await api('PATCH', `/api/tasks/${id}`, {done});
  await loadWeek();
}

function toggleAddForm() {
  const form = document.getElementById('add-task-form');
  form.classList.toggle('open');
  if (form.classList.contains('open')) document.getElementById('new-task-label').focus();
}

async function addTask() {
  const label = document.getElementById('new-task-label').value.trim();
  const type  = document.getElementById('new-task-type').value;
  if (!label) return;
  await api('POST', '/api/tasks/', {day_index: currentDay, label, task_type: type});
  document.getElementById('new-task-label').value = '';
  document.getElementById('add-task-form').classList.remove('open');
  await loadWeek();
}

// ── HABITS ──────────────────────────────────────────────
async function loadHabits() {
  const start = window.SUMMER_START;
  const end   = window.SUMMER_END;
  const logs  = await api('GET', `/api/habits/?start=${start}&end=${end}`) || [];

  const logMap = {};
  logs.forEach(l => { logMap[`${l.habit_key}|${l.log_date}`] = l.done; });

  const summerStart = new Date(start + 'T00:00:00');
  const today = new Date();
  const todayOffset = Math.min(Math.floor((today - summerStart) / 86400000), 59);

  let maxStreak = 0;
  const el = document.getElementById('habit-list');

  el.innerHTML = HABIT_META.map(h => {
    let streak = 0;
    for (let i = todayOffset; i >= 0; i--) {
      const d = new Date(summerStart); d.setDate(summerStart.getDate() + i);
      if (logMap[`${h.key}|${d.toISOString().slice(0,10)}`]) streak++;
      else break;
    }
    if (streak > maxStreak) maxStreak = streak;

    const doneCount = Array.from({length:60}, (_,i) => {
      const d = new Date(summerStart); d.setDate(summerStart.getDate() + i);
      return logMap[`${h.key}|${d.toISOString().slice(0,10)}`] ? 1 : 0;
    }).reduce((a,b) => a+b, 0);

    const dots = Array.from({length:60}, (_,i) => {
      const d = new Date(summerStart); d.setDate(summerStart.getDate() + i);
      const ds = d.toISOString().slice(0,10);
      const done = !!logMap[`${h.key}|${ds}`];
      const future = i > todayOffset;
      return `<div class="hdot${done&&!future?' '+h.color:''}${future?' future':''}"
        onclick="toggleHabit('${h.key}','${ds}')" title="${ds}"></div>`;
    }).join('');

    return `<div class="habit-card">
      <div class="habit-card-top">
        <div class="habit-icon" style="background:${h.iconBg};color:${h.iconColor}">
          <i class="ti ${h.icon}" aria-hidden="true"></i>
        </div>
        <div class="habit-meta">
          <div class="habit-name">${h.label}</div>
          <div class="habit-streak"><strong>${streak}</strong> day streak · ${doneCount}/60 done</div>
        </div>
      </div>
      <div class="dots-row">${dots}</div>
    </div>`;
  }).join('');

  const badge = document.getElementById('streak-badge');
  if (badge) badge.textContent = maxStreak + '🔥';
}

async function toggleHabit(habitKey, logDate) {
  await api('POST', '/api/habits/toggle', {habit_key: habitKey, log_date: logDate});
  loadHabits();
}

// ── PROSPECTS ────────────────────────────────────────────
async function loadProspects() {
  allProspects = await api('GET', '/api/prospects/') || [];
  renderProspects();
  updateProspectSub();
  loadProspectBadge();
}

async function loadProspectBadge() {
  const data = await api('GET', '/api/prospects/');
  if (!data) return;
  const badge = document.getElementById('prospect-badge');
  if (badge) badge.textContent = data.length;
}

function updateProspectSub() {
  const replied = allProspects.filter(p => p.status==='replied').length;
  const dmd     = allProspects.filter(p => p.status==='dmd').length;
  document.getElementById('prospect-sub').textContent =
    `${allProspects.length} prospects · ${dmd} DMs out · ${replied} replied`;
}

function renderProspects() {
  const ORDER = {replied:0,dmd:1,engaged:2,connected:3,new:4};
  let data = [...allProspects].sort((a,b) => (ORDER[a.status]||4)-(ORDER[b.status]||4));
  if (currentFilter !== 'all') data = data.filter(p => p.status===currentFilter);

  const el = document.getElementById('prospect-list');
  if (!data.length) {
    el.innerHTML = `<div class="empty"><i class="ti ti-users" aria-hidden="true"></i><p>No prospects${currentFilter!=='all'?' at this stage':' yet'}.</p></div>`;
    return;
  }
  el.innerHTML = data.map(p => `
    <div class="prospect-card">
      <div class="prospect-card-top">
        <div class="prospect-avatar">${esc((p.name||'?').split(' ').map(w=>w[0]).join('').slice(0,2).toUpperCase())}</div>
        <div class="prospect-info">
          <div class="prospect-name-row">
            <span class="prospect-n">${esc(p.name)}</span>
            <span class="status-pill ${STATUS_CLASS[p.status]||'s-new'}">${STATUS_LABEL[p.status]||'Found'}</span>
          </div>
          <div class="prospect-role">${esc(p.role||'')}</div>
        </div>
      </div>
      ${p.niche ? `<div class="prospect-niche"><i class="ti ti-tag" aria-hidden="true" style="font-size:12px"></i>${esc(p.niche)}</div>` : ''}
      ${p.note  ? `<div class="prospect-note">${esc(p.note)}</div>` : ''}
      <div class="prospect-actions">
        ${p.status!=='replied'
          ? `<button class="btn-sm primary" onclick="advanceProspect(${p.id})">→ ${NEXT_LABEL[p.status]}</button>`
          : `<button class="btn-sm success">Replied ✓</button>`}
        <button class="btn-sm ml-auto" onclick="deleteProspect(${p.id})">Remove</button>
      </div>
    </div>`).join('');
}

async function addProspect() {
  const name = document.getElementById('p-name').value.trim();
  if (!name) { document.getElementById('p-name').focus(); return; }
  await api('POST', '/api/prospects/', {
    name,
    role:   document.getElementById('p-role').value.trim(),
    status: document.getElementById('p-status').value,
    niche:  document.getElementById('p-niche').value.trim(),
    note:   document.getElementById('p-note').value.trim(),
  });
  clearProspectForm();
  await loadProspects();
}

async function advanceProspect(id) {
  await api('PATCH', `/api/prospects/${id}`, {advance:true});
  await loadProspects();
}

async function deleteProspect(id) {
  if (!confirm('Remove this prospect?')) return;
  await api('DELETE', `/api/prospects/${id}`);
  await loadProspects();
}

function clearProspectForm() {
  ['p-name','p-role','p-niche','p-note'].forEach(id => document.getElementById(id).value='');
  document.getElementById('p-status').value = 'new';
}

// ── CONTENT ──────────────────────────────────────────────
async function loadContent() {
  const ideas = await api('GET', '/api/content/') || [];
  const used = ideas.filter(i => i.used).length;
  document.getElementById('content-sub').textContent =
    `${ideas.length} ideas · ${ideas.length-used} ready · ${used} used`;

  const el = document.getElementById('content-grid');
  if (!ideas.length) {
    el.innerHTML = '<div class="empty"><i class="ti ti-bulb" aria-hidden="true"></i><p>No ideas yet.</p></div>';
    return;
  }
  el.innerHTML = ideas.map(i => `
    <div class="idea-card${i.used?' used':''}" onclick="toggleIdea(${i.id}, ${!i.used})">
      <div class="idea-type-label">${esc(i.idea_type)}</div>
      <div class="idea-text">${esc(i.text)}</div>
      ${i.used ? '<div class="idea-used-label">Used</div>' : ''}
    </div>`).join('');
}

async function addIdea() {
  const inp = document.getElementById('new-idea');
  const text = inp.value.trim();
  if (!text) return;
  await api('POST', '/api/content/', {text, idea_type: document.getElementById('idea-type').value});
  inp.value = '';
  await loadContent();
}

async function toggleIdea(id, used) {
  await api('PATCH', `/api/content/${id}`, {used});
  await loadContent();
}
