/* Phone shell: responsive units, orientation classes and touch affordances. */
(function (g) {
  'use strict';
  const doc = g.document;
  if (!doc) return;

  const VIEWPORT = 'width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no,viewport-fit=cover';
  const MODES = ['auto', 'on', 'off'];
  const MODE_NAME = {auto: 'Tự động', on: 'Bật', off: 'Tắt'};
  const KIND = {npc: 'Nói chuyện', building: 'Vào', exit: 'Ra ngoài', portal: 'Đi tiếp', anchor: 'Chạm điểm neo', shrine: 'Nghỉ ngơi', 'boss-gate': 'Vào hang', clue: 'Xem dấu vết'};
  let pad = null, toggle = null, raf = 0, lastActive = null, navReady = false;

  const mm = q => !!(g.matchMedia && g.matchMedia(q).matches);
  const prefs = () => (g.VTNPrefs && g.VTNPrefs.get()) || {};

  function detect() {
    const nav = g.navigator || {};
    const touch = nav.maxTouchPoints > 0 || 'ontouchstart' in g || mm('(pointer: coarse)');
    if (!touch) return false;
    const sw = Number(g.screen?.width) || 0, sh = Number(g.screen?.height) || 0;
    const iw = Number(g.innerWidth) || 0, ih = Number(g.innerHeight) || 0;
    const physicalShort = sw && sh ? Math.min(sw, sh) : Infinity;
    const viewportShort = Math.min(iw, ih);
    const mobileUA = /Android|iPhone|iPad|iPod|Mobile/i.test(nav.userAgent || '') || !!g.innerWidth && !!g.outerWidth && g.outerWidth <= 600;
    return physicalShort <= 600 || (mobileUA && viewportShort <= 600);
  }

  function active() {
    const mode = prefs().phoneMode || 'auto';
    return mode === 'on' || (mode !== 'off' && detect());
  }

  function setViewport() {
    const meta = doc.querySelector('meta[name="viewport"]');
    if (meta) meta.setAttribute('content', VIEWPORT);
  }

  function updateUnits() {
    const root = doc.documentElement, body = doc.body;
    if (!root || !body) return;
    const width = Math.max(1, Number(g.innerWidth) || root.clientWidth || 1);
    const height = Math.max(1, Number(g.innerHeight) || root.clientHeight || 1);
    const landscape = width > height;
    const designEdge = landscape ? height : width;
    const u = Math.max(.82, Math.min(1.35, designEdge / 390));
    root.style.setProperty('--u', String(u));
    root.style.setProperty('--vw100', width + 'px');
    root.style.setProperty('--vh100', height + 'px');
    root.style.setProperty('--safe-t', 'env(safe-area-inset-top, 0px)');
    root.style.setProperty('--safe-r', 'env(safe-area-inset-right, 0px)');
    root.style.setProperty('--safe-b', 'env(safe-area-inset-bottom, 0px)');
    root.style.setProperty('--safe-l', 'env(safe-area-inset-left, 0px)');
    root.classList.toggle('phone', body.classList.contains('phone'));
    root.classList.toggle('phone-portrait', !landscape && body.classList.contains('phone'));
    root.classList.toggle('phone-landscape', landscape && body.classList.contains('phone'));
    body.classList.toggle('phone-portrait', !landscape && body.classList.contains('phone'));
    body.classList.toggle('phone-landscape', landscape && body.classList.contains('phone'));
  }

  function buildPad() {
    if (pad) return;
    pad = doc.createElement('div');
    pad.id = 'phone-pad';
    pad.innerHTML = '<div class="pp-zoom"><button type="button" data-pp="out" aria-label="Thu nhỏ bản đồ">−</button><button type="button" data-pp="in" aria-label="Phóng to bản đồ">+</button></div>' +
      '<button type="button" id="pp-act" data-pp="act" hidden><b></b><small></small></button>';
    doc.body.appendChild(pad);
    pad.addEventListener('pointerdown', e => {
      const button = e.target.closest('[data-pp]');
      if (!button) return;
      e.preventDefault(); e.stopPropagation();
      const kind = button.dataset.pp;
      if (kind === 'in') g.VTNPrefs?.stepRange?.(-1);
      else if (kind === 'out') g.VTNPrefs?.stepRange?.(1);
      else if (kind === 'act') g.VTNGame?.act?.('interact');
    });
  }

  function buildDock() {
    const aside = doc.querySelector('#game-ui>main>aside');
    if (!aside || doc.getElementById('phone-dock-toggle')) return;
    const button = doc.createElement('button');
    button.id = 'phone-dock-toggle'; button.type = 'button';
    aside.insertBefore(button, aside.firstChild);
    let stored = null;
    try { stored = g.localStorage.getItem('vtn4-dock'); } catch { /* storage may be blocked */ }
    let collapsed = stored === null ? true : stored === '1';
    const paint = () => {
      const shell = doc.getElementById('game-ui');
      if (shell) shell.classList.toggle('phone-dock-open', !collapsed);
      button.innerHTML = '<span>Nhiệm vụ</span><i>' + (collapsed ? '▸' : '▾') + '</i>';
      button.setAttribute('aria-expanded', String(!collapsed));
    };
    button.addEventListener('click', e => {
      e.stopPropagation(); collapsed = !collapsed;
      try { g.localStorage.setItem('vtn4-dock', collapsed ? '1' : '0'); } catch { /* ignore */ }
      paint();
    });
    paint();
  }

  function prepareNav() {
    const nav = doc.getElementById('nav');
    if (!nav || navReady) return;
    const extra = nav.querySelector(':scope>.nav-extra');
    const more = nav.querySelector(':scope>.nav-more');
    const atlas = (extra || nav).querySelector('[data-act="atlas"]');
    if (!extra || !more || !atlas) return;
    nav.insertBefore(atlas, more);
    navReady = true;
  }

  function buildToggle() {
    if (toggle) return;
    toggle = doc.createElement('button');
    toggle.id = 'phone-toggle'; toggle.type = 'button';
    doc.body.appendChild(toggle);
    toggle.addEventListener('click', () => {
      const current = MODES.indexOf(prefs().phoneMode || 'auto');
      g.VTNPrefs?.set?.({phoneMode: MODES[(current + 1) % MODES.length]});
    });
  }

  function paintToggle() {
    if (!toggle) return;
    const mode = prefs().phoneMode || 'auto';
    const touchy = !!(g.navigator && g.navigator.maxTouchPoints > 0) || 'ontouchstart' in g;
    toggle.hidden = !(doc.body.classList.contains('title-mode') && (touchy || mode !== 'auto'));
    toggle.innerHTML = '<span>Chế độ điện thoại</span><b>' + MODE_NAME[mode] + (mode === 'auto' ? (detect() ? ' · đang bật' : ' · đang tắt') : '') + '</b>';
    toggle.setAttribute('aria-label', 'Chế độ điện thoại: ' + MODE_NAME[mode] + '. Chạm để đổi.');
  }

  const overlayOpen = () => !!doc.getElementById('overlay')?.classList.contains('open') || !!doc.getElementById('story-overlay')?.classList.contains('is-active');
  const playing = () => doc.body.classList.contains('phone') && !doc.body.classList.contains('title-mode') && !!g.VTNGame?.nearbyPoint;

  function tick() {
    paintToggle();
    prepareNav();
    if (!pad) return;
    const on = playing() && prefs().padButtons !== false && !overlayOpen() && doc.body.dataset.screen !== 'battle';
    pad.classList.toggle('on', on);
    const action = pad.querySelector('#pp-act');
    if (!on) { action.hidden = true; return; }
    let point = null;
    try { point = g.VTNGame.nearbyPoint(); } catch { point = null; }
    action.hidden = !point;
    if (point) {
      action.querySelector('b').textContent = KIND[point.type] || 'Tương tác';
      action.querySelector('small').textContent = point.name || '';
    }
  }

  function refresh() {
    if (!doc.body) return;
    setViewport();
    const on = active();
    doc.body.classList.toggle('phone', on);
    doc.documentElement.classList.toggle('phone', on);
    doc.documentElement.dataset.phone = on ? '1' : '0';
    doc.body.style.setProperty('--ps', String(prefs().phoneText || 1));
    updateUnits();
    if (on !== lastActive) {
      lastActive = on;
      if (on) { buildDock(); buildPad(); }
    }
    buildToggle();
    tick();
  }

  function scheduleRefresh() {
    if (raf) return;
    raf = g.requestAnimationFrame(() => { raf = 0; refresh(); });
  }

  function watchCreation() {
    const content = doc.getElementById('content');
    if (!content) return;
    const update = () => doc.body.classList.toggle('creating', !!content.querySelector('.creation-shell,.creation-layout'));
    new MutationObserver(update).observe(content, {childList: true, subtree: true});
    update();
  }

  function init() {
    setViewport(); refresh(); watchCreation();
    g.addEventListener('resize', scheduleRefresh, {passive: true});
    g.addEventListener('orientationchange', scheduleRefresh, {passive: true});
    g.visualViewport?.addEventListener('resize', scheduleRefresh, {passive: true});
    g.VTNPrefs?.onChange?.((v, patch) => { if ('phoneMode' in patch || 'phoneText' in patch || 'padButtons' in patch) scheduleRefresh(); });
    doc.addEventListener('gesturestart', e => { if (doc.body.classList.contains('phone')) e.preventDefault(); }, {passive: false});
  }
  if (doc.readyState === 'loading') doc.addEventListener('DOMContentLoaded', init); else init();
  g.VTNPhone = {active, detect, refresh, updateUnits, inspect: () => ({on: doc.body.classList.contains('phone'), pad: !!pad, rotateShown: false, actVisible: pad ? !pad.querySelector('#pp-act').hidden : false, viewport: doc.querySelector('meta[name="viewport"]')?.getAttribute('content'), u: getComputedStyle(doc.documentElement).getPropertyValue('--u').trim()})};
})(window);
