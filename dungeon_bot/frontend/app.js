'use strict';

// ─── Telegram WebApp init ────────────────────────────────────────────────────
const tg = window.Telegram?.WebApp;
if (tg) {
  tg.ready();
  tg.expand();
  tg.setHeaderColor('#07070f');
  tg.setBackgroundColor('#07070f');
}

const USER_ID = tg?.initDataUnsafe?.user?.id || 99999999;
const USER_NAME = tg?.initDataUnsafe?.user?.first_name || 'Герой';

// ─── State ───────────────────────────────────────────────────────────────────
let player = null;
let currentMonster = null;
let combatLocked = false;

// ─── API ─────────────────────────────────────────────────────────────────────
const API = {
  async post(path, body) {
    const r = await fetch(path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    if (!r.ok) throw new Error(await r.text());
    return r.json();
  },
  async get(path) {
    const r = await fetch(path);
    if (!r.ok) throw new Error(await r.text());
    return r.json();
  },
  getPlayer:    ()       => API.post('/api/player',   { user_id: USER_ID }),
  createPlayer: (n, cls) => API.post('/api/create',   { user_id: USER_ID, name: n, cls }),
  explore:      ()       => API.post('/api/explore',  { user_id: USER_ID }),
  action:       (act)    => API.post('/api/action',   { user_id: USER_ID, action: act }),
  inventory:    ()       => API.get(`/api/inventory/${USER_ID}`),
  equip:        (id, t, eq) => API.post('/api/equip', { user_id: USER_ID, item_id: id, itype: t, currently_equipped: eq }),
  rest:         ()       => API.post('/api/rest',     { user_id: USER_ID }),
};

// ─── Screens ─────────────────────────────────────────────────────────────────
function showScreen(id) {
  document.querySelectorAll('.screen').forEach(s => {
    s.classList.remove('active');
  });
  const el = document.getElementById('screen-' + id);
  if (el) el.classList.add('active');
}

// ─── Particles ───────────────────────────────────────────────────────────────
(function initParticles() {
  const canvas = document.getElementById('particles');
  const ctx = canvas.getContext('2d');
  let particles = [];

  function resize() {
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
  }
  resize();
  window.addEventListener('resize', resize);

  function makeParticle() {
    return {
      x: Math.random() * canvas.width,
      y: canvas.height + 10,
      size: Math.random() * 2 + 0.5,
      speed: Math.random() * 0.6 + 0.2,
      opacity: Math.random() * 0.5 + 0.1,
      drift: (Math.random() - 0.5) * 0.3,
      hue: Math.random() < 0.3 ? 45 : 270,
    };
  }

  for (let i = 0; i < 40; i++) {
    const p = makeParticle();
    p.y = Math.random() * canvas.height;
    particles.push(p);
  }

  function tick() {
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    particles.forEach((p, i) => {
      p.y -= p.speed;
      p.x += p.drift;
      p.opacity -= 0.001;
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.size, 0, Math.PI * 2);
      ctx.fillStyle = `hsla(${p.hue}, 80%, 70%, ${p.opacity})`;
      ctx.fill();
      if (p.y < -10 || p.opacity <= 0) particles[i] = makeParticle();
    });
    requestAnimationFrame(tick);
  }
  tick();
})();

// ─── Helpers ─────────────────────────────────────────────────────────────────
function anim(el, cls) {
  el.classList.remove(cls);
  void el.offsetWidth;
  el.classList.add(cls);
  el.addEventListener('animationend', () => el.classList.remove(cls), { once: true });
}

function haptic(type = 'light') {
  tg?.HapticFeedback?.impactOccurred(type);
}

function setBarWidth(barEl, pct) {
  barEl.querySelector('.bar-fill').style.width = Math.max(0, Math.min(100, pct)) + '%';
}

function updateHpBar(fillId, textId, hp, maxHp) {
  const fill = document.getElementById(fillId);
  const text = document.getElementById(textId);
  const pct = (hp / maxHp) * 100;
  fill.style.width = Math.max(0, pct) + '%';
  if (text) text.textContent = `${Math.max(0, hp)}/${maxHp}`;

  // Color based on HP%
  if (pct > 60)      fill.style.background = 'linear-gradient(90deg,#1a5276,#27ae60)';
  else if (pct > 30) fill.style.background = 'linear-gradient(90deg,#9a7d0a,#d4ac0d)';
  else               fill.style.background = 'linear-gradient(90deg,#7b241c,#c0392b)';
}

// ─── Overlay ─────────────────────────────────────────────────────────────────
function showOverlay(html, autoClose = 2400) {
  const ov = document.getElementById('overlay');
  document.getElementById('overlay-box').innerHTML = html;
  ov.classList.remove('hidden');
  if (autoClose) setTimeout(() => ov.classList.add('hidden'), autoClose);
}

// ─── Render Hub ──────────────────────────────────────────────────────────────
async function renderHub() {
  const res = await API.getPlayer();
  if (!res.exists) { showScreen('create'); return; }
  player = res.player;

  const classEmojis = { 'Воин': '⚔️', 'Маг': '🔮', 'Лучник': '🏹' };

  document.getElementById('hub-class-emoji').textContent = classEmojis[player.class] || '⚔️';
  document.getElementById('hub-name').textContent = player.name;
  document.getElementById('hub-level').textContent = `Уровень ${player.level} · Этаж ${player.floor}`;
  document.getElementById('hub-gold').textContent = `💰 ${player.gold}`;
  document.getElementById('hub-floor').textContent = player.floor;

  updateHpBar('hub-hp-bar', 'hub-hp-text', player.hp, player.max_hp);
  const xpPct = (player.xp / player.xp_needed) * 100;
  document.getElementById('hub-xp-bar').querySelector('.bar-fill').style.width = xpPct + '%';
  document.getElementById('hub-xp-text').textContent = `${player.xp}/${player.xp_needed}`;

  const restCost = Math.max(5, player.floor * 3);
  document.getElementById('rest-cost').textContent = `💰 ${restCost} за отдых`;

  const inv = await API.inventory();
  document.getElementById('inv-count').textContent = `${inv.inventory.length} предметов`;

  showScreen('hub');
}

// ─── Create Character ────────────────────────────────────────────────────────
let selectedClass = null;

document.querySelectorAll('.class-card').forEach(card => {
  card.addEventListener('click', () => {
    document.querySelectorAll('.class-card').forEach(c => c.classList.remove('selected'));
    card.classList.add('selected');
    selectedClass = card.dataset.cls;
    haptic('light');
    checkCanStart();
  });
});

const nameInput = document.getElementById('hero-name');
nameInput.addEventListener('input', checkCanStart);

function checkCanStart() {
  const ok = nameInput.value.trim().length >= 2 && selectedClass;
  document.getElementById('btn-start-game').disabled = !ok;
}

document.getElementById('btn-start-game').addEventListener('click', async () => {
  const name = nameInput.value.trim() || USER_NAME;
  haptic('medium');
  const res = await API.createPlayer(name, selectedClass);
  player = res.player;
  await renderHub();
});

// ─── Hub buttons ─────────────────────────────────────────────────────────────
document.getElementById('btn-explore').addEventListener('click', async () => {
  haptic('medium');
  try {
    const res = await API.explore();
    currentMonster = res.monster;
    player = res.player;
    startCombat(currentMonster);
  } catch (e) { console.error(e); }
});

document.getElementById('btn-rest').addEventListener('click', async () => {
  haptic('light');
  const res = await API.rest();
  player = res.player;
  showOverlay(`<div style="font-size:32px">🏕</div><p style="margin-top:12px;font-family:Cinzel,serif;color:#c8a84b">${res.msg}</p>`);
  await renderHub();
});

document.getElementById('btn-inventory').addEventListener('click', async () => {
  haptic('light');
  await renderInventory();
});

document.getElementById('btn-stats').addEventListener('click', async () => {
  haptic('light');
  renderStats();
});

// ─── Combat ──────────────────────────────────────────────────────────────────
function startCombat(monster) {
  const classEmojis = { 'Воин': '⚔️', 'Маг': '🔮', 'Лучник': '🏹' };
  combatLocked = false;

  document.getElementById('monster-emoji').textContent = monster.emoji;
  document.getElementById('monster-name').textContent = monster.name;
  document.getElementById('combat-floor-badge').textContent = `Этаж ${player.floor}`;

  const bossLabel = document.getElementById('boss-label');
  if (monster.is_boss) bossLabel.classList.remove('hidden');
  else bossLabel.classList.add('hidden');

  const mHp = monster.hp;
  document.getElementById('monster-hp-fill').style.width = '100%';
  document.getElementById('monster-hp-text').textContent = `${mHp}/${mHp}`;
  document.getElementById('monster-hp-fill').style.background = 'linear-gradient(90deg,#7b241c,#c0392b)';

  document.getElementById('combat-player-emoji').textContent = classEmojis[player.class] || '⚔️';
  document.getElementById('combat-player-name').textContent = player.name;
  updateHpBar('player-hp-fill', 'combat-player-hp-text', player.hp, player.max_hp);

  const log = document.getElementById('combat-log');
  log.innerHTML = `<p class="log-entry info">⚔️ ${monster.is_boss ? '👑 БОСС! ' : ''}${monster.emoji} <strong>${monster.name}</strong> появился!</p>`;

  setCombatBtns(true);
  showScreen('combat');
}

function setCombatBtns(enabled) {
  ['btn-attack', 'btn-potion', 'btn-flee'].forEach(id => {
    document.getElementById(id).disabled = !enabled;
  });
}

function addLog(msg, type = '') {
  const log = document.getElementById('combat-log');
  const p = document.createElement('p');
  p.className = 'log-entry ' + type;
  p.textContent = msg;
  log.appendChild(p);
  p.scrollIntoView({ behavior: 'smooth', block: 'end' });
}

async function doCombatAction(action) {
  if (combatLocked) return;
  combatLocked = true;
  setCombatBtns(false);
  haptic('medium');

  let res;
  try { res = await API.action(action); }
  catch (e) { console.error(e); combatLocked = false; setCombatBtns(true); return; }

  // Process events with animation delays
  for (let i = 0; i < res.events.length; i++) {
    const ev = res.events[i];
    await delay(i === 0 ? 0 : 350);

    if (ev.type === 'player_hit') {
      addLog(ev.msg, 'player');
      anim(document.getElementById('monster-emoji'), ev.crit ? 'anim-flash-g' : 'anim-flash-r');
      anim(document.getElementById('monster-block'), 'anim-shake');
      haptic(ev.crit ? 'heavy' : 'medium');
      // Update monster HP
      const oldPct = parseFloat(document.getElementById('monster-hp-fill').style.width);
      const newPct = (res.monster_hp / currentMonster.hp) * 100;
      document.getElementById('monster-hp-fill').style.width = Math.max(0, newPct) + '%';
      document.getElementById('monster-hp-text').textContent = `${Math.max(0, res.monster_hp)}/${currentMonster.hp}`;
    }
    else if (ev.type === 'monster_hit') {
      addLog(ev.msg, 'hit');
      anim(document.getElementById('combat-player-emoji'), 'anim-flash-r');
      anim(document.getElementById('player-block'), 'anim-shake');
      haptic('heavy');
      updateHpBar('player-hp-fill', 'combat-player-hp-text', res.player_hp, player.max_hp);
    }
    else if (ev.type === 'heal') {
      addLog(ev.msg, 'heal');
      anim(document.getElementById('combat-player-emoji'), 'anim-flash-g');
      updateHpBar('player-hp-fill', 'combat-player-hp-text', res.player_hp, player.max_hp);
    }
    else if (ev.type === 'flee') {
      addLog(ev.msg, 'info');
    }
    else if (ev.type === 'victory') {
      addLog(ev.msg, 'win');
    }
    else if (ev.type === 'death') {
      addLog(ev.msg, 'death');
    }
    else {
      addLog(ev.msg, 'info');
    }
  }

  if (res.combat_over) {
    await delay(500);

    if (res.victory) {
      haptic('heavy');
      let html = `<div style="font-family:Cinzel,serif;font-size:20px;color:#c8a84b;margin-bottom:8px">⚔️ Победа!</div>`;
      html += `<p style="color:#e8e0d0;margin:4px 0">+${res.xp_gained} XP &nbsp; +${res.gold_gained}💰</p>`;
      if (res.loot) {
        const icons = { weapon: '🗡', armor: '🛡', potion: '🧪' };
        html += `<p style="color:#f0d080;margin-top:6px">${icons[res.loot.itype] || '📦'} <strong>${res.loot.name}</strong></p>`;
      }
      if (res.levelups?.length) {
        res.levelups.forEach(l => {
          html += `<p style="color:#c8a84b;font-weight:600;margin-top:6px">🎉 ${l.msg}</p>`;
        });
        anim(document.getElementById('combat-player-emoji'), 'anim-levelup');
      }
      if (res.floor_advance) {
        html += `<p style="color:#9c27b0;margin-top:6px">⬇️ Этаж ${res.new_floor}!</p>`;
      }
      showOverlay(html, 3000);
    }

    if (res.death) {
      haptic('heavy');
      showOverlay(`
        <div style="font-size:48px">💀</div>
        <p style="font-family:Cinzel,serif;font-size:18px;color:#c0392b;margin-top:12px">Ты погиб</p>
        <p style="color:#6a6a7a;font-size:12px;margin-top:6px">Начинаешь заново с 1 этажа...</p>
      `, 3000);
    }

    if (res.fled) {
      showOverlay(`<div style="font-size:32px">🏃</div><p style="margin-top:10px;color:#e8e0d0">Ты сбежал!</p>`, 1500);
    }

    await delay(res.death ? 3000 : 2200);
    await renderHub();
  } else {
    combatLocked = false;
    setCombatBtns(true);
    if (res.player) player = res.player;
  }
}

function delay(ms) { return new Promise(r => setTimeout(r, ms)); }

document.getElementById('btn-attack').addEventListener('click', () => doCombatAction('attack'));
document.getElementById('btn-potion').addEventListener('click', () => doCombatAction('potion'));
document.getElementById('btn-flee').addEventListener('click',   () => doCombatAction('flee'));

// ─── Inventory ───────────────────────────────────────────────────────────────
async function renderInventory() {
  const res = await API.inventory();
  const inv = res.inventory;
  const grid = document.getElementById('inv-grid');
  grid.innerHTML = '';

  if (!inv.length) {
    grid.innerHTML = '<p class="empty-msg">Инвентарь пуст</p>';
  } else {
    const typeIcons = { weapon: '🗡', armor: '🛡', potion: '🧪' };
    inv.forEach(item => {
      const el = document.createElement('div');
      el.className = 'inv-item' + (item.equipped ? ' equipped' : '');
      const bonuses = [];
      if (item.atk)    bonuses.push(`+${item.atk}⚔️`);
      if (item.def_)   bonuses.push(`+${item.def_}🛡`);
      if (item.hp_bon) bonuses.push(`+${item.hp_bon}❤️`);
      const rarity = item.rarity || 'common';
      el.innerHTML = `
        <div class="inv-icon">${typeIcons[item.itype] || '📦'}</div>
        <div class="inv-info">
          <div class="inv-name">${item.name}</div>
          <div class="inv-stats">${bonuses.join('  ') || '—'}</div>
          <span class="inv-rarity rarity-${rarity}">${rarity.toUpperCase()}</span>
        </div>
        <div class="inv-equip-tag">${item.equipped ? '✅ Надет' : item.itype === 'potion' ? '' : 'Надеть'}</div>
      `;
      if (item.itype !== 'potion') {
        el.addEventListener('click', async () => {
          haptic('light');
          await API.equip(item.id, item.itype, !!item.equipped);
          await renderInventory();
        });
      }
      grid.appendChild(el);
    });
  }
  showScreen('inventory');
}

document.getElementById('btn-inv-back').addEventListener('click', async () => {
  haptic('light');
  await renderHub();
});

// ─── Stats ───────────────────────────────────────────────────────────────────
function renderStats() {
  if (!player) return;
  const total_atk = player.attack + (player.bonus_atk || 0);
  const total_def = player.defense + (player.bonus_def || 0);
  const classEmojis = { 'Воин': '⚔️', 'Маг': '🔮', 'Лучник': '🏹' };
  document.getElementById('stats-content').innerHTML = `
    <div class="stat-line">
      <span class="stat-key">Герой</span>
      <span class="stat-val">${classEmojis[player.class]} ${player.name}</span>
    </div>
    <div class="stat-line">
      <span class="stat-key">Класс</span>
      <span class="stat-val">${player.class}</span>
    </div>
    <div class="stat-line">
      <span class="stat-key">Уровень</span>
      <span class="stat-val">${player.level}</span>
    </div>
    <div class="stat-line">
      <span class="stat-key">Опыт</span>
      <span class="stat-val">${player.xp} / ${player.xp_needed}</span>
    </div>
    <div class="stat-line">
      <span class="stat-key">❤️ HP</span>
      <span class="stat-val">${player.hp} / ${player.max_hp}</span>
    </div>
    <div class="stat-line">
      <span class="stat-key">⚔️ Атака</span>
      <span class="stat-val">${total_atk}${player.bonus_atk ? ` (+${player.bonus_atk})` : ''}</span>
    </div>
    <div class="stat-line">
      <span class="stat-key">🛡 Защита</span>
      <span class="stat-val">${total_def}${player.bonus_def ? ` (+${player.bonus_def})` : ''}</span>
    </div>
    <div class="stat-line">
      <span class="stat-key">💰 Золото</span>
      <span class="stat-val">${player.gold}</span>
    </div>
    <div class="stat-line">
      <span class="stat-key">🗺 Этаж</span>
      <span class="stat-val">${player.floor}</span>
    </div>
  `;
  showScreen('stats');
}

document.getElementById('btn-stats-back').addEventListener('click', async () => {
  haptic('light');
  await renderHub();
});

// ─── Boot ─────────────────────────────────────────────────────────────────────
async function boot() {
  showScreen('loading');
  await delay(1800);
  try {
    const res = await API.getPlayer();
    if (res.exists) {
      player = res.player;
      await renderHub();
    } else {
      if (USER_NAME && USER_NAME !== 'Герой') {
        document.getElementById('hero-name').value = USER_NAME;
        checkCanStart();
      }
      showScreen('create');
    }
  } catch (e) {
    console.error(e);
    showScreen('create');
  }
}

boot();
