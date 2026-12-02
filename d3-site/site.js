// AvrupaPRO behaviour on top of USWDS (accordion, header nav, combo box and footer come from uswds.min.js).
(() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches, phone = () => matchMedia('(max-width: 63.99em)').matches;
  const eur = (n) => n.toLocaleString('tr-TR') + ' €';
  const norm = (s) => s.toLocaleLowerCase('tr-TR').replace(/\s+/g, ' ').trim();
  const esc = (t) => String(t).replace(/[&<>"]/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[ch]));
  const data = JSON.parse($('#site-data')?.textContent || '{}');
  const tagHtml = (c, t) => `<span class="usa-tag ap-tag${c ? ' ap-tag--' + c : ''}">${t}</span>`;
  const answerBox = (x, extra = '') => `<div class="usa-summary-box ap-answer" role="region" aria-label="Cevap"><div class="usa-summary-box__body"><h3 class="usa-summary-box__heading">${x.q}</h3>
    <div class="usa-summary-box__text"><p class="margin-y-0">${x.a}</p><div class="ap-tags">${x.f.map(([c, t]) => tagHtml(c, t)).join('')}</div>${extra}<small>Bilgiler avrupapro.com SSS ve örnek ilanlarından.</small></div></div></div>`;
  const scrollNear = (el) => { if (phone()) el.scrollIntoView({ block: 'nearest', behavior: reduce ? 'auto' : 'smooth' }); };

  // Home hero quick check: job tile switches the background video; job + question shows the answer.
  const hero = $('[data-vh]');
  if (hero) {
    const v = $('[data-video]', hero), form = $('[data-qc]', hero), ans = $('[data-ans]', hero), fill = $('[data-fill]', hero);
    // No pause control by design; with reduced motion the video stays on its poster frame.
    // Phones get the 960 px cut (about 40% lighter); data saver keeps the poster only.
    const paused = reduce || !!(navigator.connection && navigator.connection.saveData), sfx = phone() ? '' : '-w';
    const setVideo = (k) => { v.poster = `${data.img}v/${k}-w.webp`; if (paused) return; v.src = `${data.img}v/${k}${sfx}.mp4`; v.play().catch(() => {}); };
    form.addEventListener('change', (e) => {
      const j = form.job.value, q = form.q.value, job = data.hero[j];
      if (e.target.name === 'job' && job) setVideo(job.v);
      fill.style.width = j && q ? '100%' : j || q ? '50%' : '0';
      if (j === 'x') { ans.innerHTML = `<div class="usa-alert usa-alert--info usa-alert--slim ap-answer"><div class="usa-alert__body"><p class="usa-alert__text">Diğer meslekler için <a class="usa-link" href="${data.jobsHub}">tüm meslekler</a> sayfasına bak ya da ücretsiz göç analizinde birlikte değerlendirelim.</p></div></div>`; return; }
      if (!job || !q) { ans.innerHTML = ''; return; }
      ans.innerHTML = answerBox(job.qa[q], `<p class="margin-y-1"><a class="usa-link" href="${job.url}">${job.t} için yol haritasının tamamı</a></p>`);
      if (e.target.name === 'q') scrollNear(ans);
    });
    setVideo(data.hero[0].v);
  }

  // Step-by-step navigation: first step open, "Göster/Gizle" per step and a show-all control.
  $$('[data-sbs]').forEach((w) => {
    const tgs = $$('.ap-tg', w), all = $('[data-all]', w), isOpen = (b) => b.getAttribute('aria-expanded') === 'true';
    const set = (b, open) => { b.setAttribute('aria-expanded', open); $('#' + b.getAttribute('aria-controls')).hidden = !open; $('.ap-tg__l', b).textContent = open ? 'Gizle' : 'Göster'; };
    const sync = () => { all.textContent = tgs.every(isOpen) ? 'Tüm adımları gizle' : 'Tüm adımları göster'; };
    tgs.forEach((b, i) => { set(b, i === 0); b.addEventListener('click', () => { set(b, !isOpen(b)); sync(); if (isOpen(b)) w.dispatchEvent(new CustomEvent('ap:step', { detail: i, bubbles: true })); }); });
    w.openStep = (i) => { if (!isOpen(tgs[i])) { set(tgs[i], true); sync(); } };
    all.addEventListener('click', () => { const open = !tgs.every(isOpen); tgs.forEach((b) => set(b, open)); sync(); });
    sync();
  });

  // ---------- Real maps: MapLibre GL + OpenFreeMap tiles (OpenStreetMap data). Every map keeps an SVG fallback.
  // MapLibre (~800 KB) loads only when a map is about to scroll into view, and never on phones or with data saver:
  // there the pre-drawn map image stays.
  const STYLE = 'https://tiles.openfreemap.org/styles/liberty', GL_JS = 'https://cdnjs.cloudflare.com/ajax/libs/maplibre-gl/4.7.1/maplibre-gl.js', rad = Math.PI / 180;
  const liveOK = !/[?&]static\b/.test(location.search) && !phone() && !(navigator.connection && navigator.connection.saveData);
  let GL = null, glP = null;
  const loadGL = () => glP || (glP = fetch(STYLE, { method: 'HEAD' }).then((r) => r.ok && new Promise((res) => {
    const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = data.glcss; document.head.append(l);
    const s = document.createElement('script'); s.src = GL_JS; s.onload = () => { GL = window.maplibregl; res(!!GL); }; s.onerror = () => res(false); document.head.append(s);
  })).catch(() => false));
  const nearView = (el) => new Promise((res) => {
    if (!('IntersectionObserver' in window)) { res(); return; }
    const io = new IntersectionObserver((es) => { if (es.some((e) => e.isIntersecting)) { io.disconnect(); res(); } }, { rootMargin: '400px' }); io.observe(el);
  });
  // Turkish place names where OpenStreetMap has them (name:tr), otherwise the international or local name.
  const trLabels = (m) => m.getStyle().layers.forEach((l) => { const tf = l.type === 'symbol' && m.getLayoutProperty(l.id, 'text-field');
    if (tf && JSON.stringify(tf).includes('name')) m.setLayoutProperty(l.id, 'text-field', ['coalesce', ['get', 'name:tr'], ['get', 'name_int'], ['get', 'name']]); });
  const glMap = (el, opts) => (el && liveOK ? nearView(el).then(loadGL) : Promise.resolve(false)).then((ok0) => new Promise((res) => {
    if (!ok0 || !el) { res(null); return; }
    let ok = false, m;
    try {
      m = new GL.Map({ container: el, style: STYLE, attributionControl: { compact: true }, fadeDuration: 0, ...opts });
      m.on('load', () => { ok = true; trLabels(m); el.querySelector('.maplibregl-ctrl-attrib')?.classList.remove('maplibregl-compact-show'); el.closest('[data-glwrap]')?.classList.add('is-live'); m.resize(); res(m); });
    } catch (e) { res(null); return; }
    setTimeout(() => { if (!ok) { try { m.remove(); } catch (e) { /* ignore */ } res(null); } }, 9000);
  }));
  const icon = (n) => `<svg class="usa-icon" aria-hidden="true" focusable="false"><use href="${data.sprite}#${n}"></use></svg>`;

  // Job board (Indeed/StepStone pattern): search, city, sort, sector chips; list, map pins and the detail pane stay in sync.
  $$('[data-jb]').forEach((m) => {
    const J = data.jobs || {}, list = $('[data-jblist]', m), rows = $$('.ap-jr', m), pins = $$('.ap-pin', m), detail = $('[data-jbdetail]', m), side = detail.parentElement;
    const q = $('[data-jbq]', m), city = $('[data-jbc]', m), sort = $('[data-jbs]', m), chips = $$('.ap-chip', m), count = $('[data-jbcount]', m), empty = $('[data-jbempty]', m);
    let gm = null, curK = null, all = false;
    const LIM = 3, more = $('[data-jbmore]', m);
    more?.addEventListener('click', () => { all = true; apply(); });
    const cam = $('[data-static="jobs"] [data-cam]', m), reset = $('[data-reset]', m), mimg = cam && $('img', cam), JW = Number(mimg?.getAttribute('width')) || 1, JH = Number(mimg?.getAttribute('height')) || 1;
    const zoomTo = (px, s) => {
      if (!cam) return;
      const box = cam.parentElement.getBoundingClientRect(), k = box.width / JW;
      let tx = box.width / 2 - px[0] * k * s, ty = box.height / 2 - px[1] * k * s;
      tx = Math.min(0, Math.max(box.width - JW * k * s, tx)); ty = Math.min(0, Math.max(box.height - JH * k * s, ty));
      cam.style.transform = s === 1 ? '' : `translate(${tx}px, ${ty}px) scale(${s})`; cam.style.setProperty('--inv', 1 / s);
      if (reset) reset.hidden = s === 1;
    };
    reset?.addEventListener('click', () => zoomTo([0, 0], 1));
    const sel = (k, fly) => {
      curK = k;
      rows.forEach((r) => { const on = r.dataset.j === k; r.classList.toggle('is-on', on); $('button', r).setAttribute('aria-pressed', on); });
      pins.forEach((b) => b.classList.toggle('is-on', b.dataset.j === k));
      const j = J[k]; if (!j) { detail.innerHTML = ''; return; }
      detail.innerHTML = `<div class="ap-jd__top">${j.img ? `<img src="${j.img}" alt="">` : ''}<div><span class="ap-jd__src">Örnek ilan · avrupapro.com</span><h3>${j.adt}</h3><p class="ap-jd__m">${icon('location_on')} ${j.city} · ${j.type}</p></div></div>
        <dl class="ap-jd__facts"><div><dt>Ücret aralığı</dt><dd>${j.wage}</dd></div><div><dt>Denklik</dt><dd>${tagHtml(j.rb ? 'rb' : 'nrb', j.rb ? 'Şart' : 'Zorunlu değil')}</dd></div><div><dt>Almanca</dt><dd>Başlamak için şart değil</dd></div></dl>
        <p class="ap-jd__ad">${j.ad}</p>${j.req ? `<p class="ap-jd__req">${icon('info')} ${j.req}</p>` : ''}
        <div class="ap-jd__act"><a class="usa-button" href="${data.cta}">${j.t} için görüşme iste</a><a class="usa-button usa-button--outline" href="${j.url}">${j.t} yol haritası</a></div>`;
      // Phones: open the detail right under the chosen row (like a job app); desktop keeps it in the side column.
      const row = rows.find((r) => r.dataset.j === k);
      if (phone() && row) row.after(detail); else if (detail.parentElement !== side) side.append(detail);
      if (gm && fly) gm.flyTo(Object.assign({ center: j.ll, zoom: 6.4, speed: 0.9 }, reduce ? { duration: 0 } : {}));
      else if (fly) zoomTo(j.px, 1.9);
    };
    const hov = (k, on) => { pins.forEach((b) => b.classList.toggle('is-hov', on && b.dataset.j === k)); rows.forEach((r) => r.classList.toggle('is-hov', on && r.dataset.j === k)); };
    const bindPin = (b) => { b.addEventListener('click', () => { sel(b.dataset.j, true); const r = rows.find((x) => x.dataset.j === b.dataset.j); if (r && !phone()) r.scrollIntoView({ block: 'nearest' }); });
      b.addEventListener('mouseenter', () => hov(b.dataset.j, true)); b.addEventListener('mouseleave', () => hov(b.dataset.j, false)); };
    rows.forEach((r) => { $('button', r).addEventListener('click', () => sel(r.dataset.j, true));
      r.addEventListener('mouseenter', () => hov(r.dataset.j, true)); r.addEventListener('mouseleave', () => hov(r.dataset.j, false)); });
    pins.forEach(bindPin);
    const apply = () => {
      const term = norm(q.value), c = city.value, secs = chips.filter((x) => x.dataset.sector && x.getAttribute('aria-pressed') === 'true').map((x) => x.dataset.sector);
      const nrb = chips.find((x) => 'nrb' in x.dataset)?.getAttribute('aria-pressed') === 'true';
      const ok = (el) => (!term || norm(el.dataset.q || J[el.dataset.j].t + ' ' + J[el.dataset.j].adt).includes(term)) && (!c || el.dataset.city === c) && (!secs.length || secs.includes(el.dataset.sector)) && (!nrb || el.dataset.rb === '0');
      let n = 0;
      rows.forEach((r) => { const on = ok(r); r.hidden = !on; if (on) n++; });
      pins.forEach((b) => { b.hidden = !ok(rows.find((r) => r.dataset.j === b.dataset.j)); });
      const by = sort.value === 'city' ? (a, b) => a.dataset.city.localeCompare(b.dataset.city, 'tr') : (a, b) => Number(b.dataset.wage) - Number(a.dataset.wage);
      [...rows].sort(by).forEach((r) => list.append(r));
      count.innerHTML = `<b>${n}</b> örnek ilan`; empty.hidden = n > 0; detail.hidden = n === 0;
      const vis = [...list.children].filter((r) => r.classList.contains('ap-jr') && !r.hidden);   // in the sorted order
      vis.forEach((r, i) => r.classList.toggle('is-more', phone() && !all && i >= LIM));
      if (more) { more.hidden = !phone() || all || vis.length <= LIM; more.textContent = `Tüm ilanları göster (${vis.length})`; }
      if (!vis.find((r) => r.dataset.j === curK)) sel(phone() ? undefined : vis[0]?.dataset.j, false);
      if (gm && vis.length) { const ll = vis.map((r) => J[r.dataset.j].ll), lo = ll.map((x) => x[0]), la = ll.map((x) => x[1]);
        gm.fitBounds([[Math.min(...lo) - 1, Math.min(...la) - 0.8], [Math.max(...lo) + 1, Math.max(...la) + 0.8]], { padding: 30, maxZoom: 6.5, duration: reduce ? 0 : 900 }); }
      else if (vis.length === 1) zoomTo(J[vis[0].dataset.j].px, 1.9); else zoomTo([0, 0], 1);
    };
    q.addEventListener('input', apply); city.addEventListener('change', apply); sort.addEventListener('change', apply);
    chips.forEach((x) => x.addEventListener('click', () => { x.setAttribute('aria-pressed', x.getAttribute('aria-pressed') !== 'true'); apply(); }));
    apply();
    glMap($('[data-gl="jobs"]', m), { bounds: [[5.6, 47.1], [15.3, 55.1]], fitBoundsOptions: { padding: 20 }, cooperativeGestures: true, dragRotate: false,
      locale: { 'CooperativeGesturesHandler.WindowsHelpText': 'Yakınlaştırmak için Ctrl + kaydır', 'CooperativeGesturesHandler.MacHelpText': 'Yakınlaştırmak için ⌘ + kaydır', 'CooperativeGesturesHandler.MobileHelpText': 'Haritayı iki parmakla kaydır' } })
      .then((map) => {
        if (!map) return; gm = map;
        map.addControl(new GL.NavigationControl({ showCompass: false }), 'top-right');
        Object.entries(J).forEach(([k, j]) => {
          const wrap = document.createElement('div'); wrap.className = 'ap-gpin';
          wrap.innerHTML = `<button type="button" class="ap-pin ap-pin--gl" data-j="${k}" aria-label="${j.city}: ${j.t}, ${j.wage}"><span>${j.wage}</span></button>`;
          const b = wrap.firstElementChild; b.hidden = !!rows.find((r) => r.dataset.j === k)?.hidden; pins.push(b); bindPin(b);
          new GL.Marker({ element: wrap, anchor: 'bottom' }).setLngLat(j.ll).addTo(map);
        });
        if (curK) sel(curK, false);
      });
  });

  // Profession page mini map: the sample job's city on a real street map.
  $$('[data-gl="mini"]').forEach((el) => {
    const ll = el.dataset.ll.split(',').map(Number);
    glMap(el, { center: ll, zoom: 10.2, interactive: false }).then((map) => {
      if (!map) return; const d = document.createElement('div'); d.className = 'ap-gdot'; new GL.Marker({ element: d }).setLngLat(ll).addTo(map);
    });
  });

  // TR > DE journey: a plane flies Ankara > central Germany along a great circle; steps (click, dots or scroll) move it.
  const jm = $('[data-jmap]');
  if (jm) {
    const A = [32.86, 39.93], G = [9.49, 51.31];
    const v3 = ([lo, la]) => [Math.cos(la * rad) * Math.cos(lo * rad), Math.cos(la * rad) * Math.sin(lo * rad), Math.sin(la * rad)];
    const a = v3(A), b = v3(G), om = Math.acos(a[0] * b[0] + a[1] * b[1] + a[2] * b[2]);
    const arc = Array.from({ length: 121 }, (_, i) => { const t = i / 120, s1 = Math.sin((1 - t) * om) / Math.sin(om), s2 = Math.sin(t * om) / Math.sin(om);
      const v = [0, 1, 2].map((k) => s1 * a[k] + s2 * b[k]); return [Math.atan2(v[1], v[0]) / rad, Math.atan2(v[2], Math.hypot(v[0], v[1])) / rad]; });
    const at = (u) => { const f = Math.max(0, Math.min(1, u)) * (arc.length - 1), i = Math.floor(f), r = f - i, p0 = arc[i], p1 = arc[Math.min(i + 1, arc.length - 1)]; return [p0[0] + (p1[0] - p0[0]) * r, p0[1] + (p1[1] - p0[1]) * r]; };
    const bear = (p, q) => { const y = Math.sin((q[0] - p[0]) * rad) * Math.cos(q[1] * rad), x = Math.cos(p[1] * rad) * Math.sin(q[1] * rad) - Math.sin(p[1] * rad) * Math.cos(q[1] * rad) * Math.cos((q[0] - p[0]) * rad); return Math.atan2(y, x) / rad; };
    const caps = $$('[data-asset]', jm), dots = $$('[data-go]', jm), sbs = $('[data-sbs]'), items = $$('.ap-sbs > li'), N = dots.length - 1;
    const route = $('[data-route]', jm), mk = $('[data-marker]', jm), L = route.getTotalLength(), camEl = $('[data-cam]', jm), box = camEl.parentElement;
    const P = data.journey.arc, Z0 = data.journey.zoom, cities = $('[data-cities]', jm);
    route.style.strokeDasharray = L;
    let t = 0, anim, glm = null, plane = null, cur = 0, lock = 0, zNow = 0;
    const zoomFor = (i) => (jm.clientWidth < 420 ? -0.6 : 0) + (i === 0 ? 4.6 : i === N ? 4.9 : 3.9);
    const pxAt = (u) => { const f = Math.max(0, Math.min(1, u)) * (P.length - 1), i = Math.floor(f), r = f - i, a0 = P[i], a1 = P[Math.min(i + 1, P.length - 1)]; return [a0[0] + (a1[0] - a0[0]) * r, a0[1] + (a1[1] - a0[1]) * r]; };
    // Static camera: keep the plane centred, scale = 2^(zoom - render zoom), clamp so the image always covers the box.
    const imgPlace = (u, z) => {
      const p = pxAt(u), q = u > 0.99 ? pxAt(u - 0.01) : p, r = u > 0.99 ? p : pxAt(u + 0.01);
      mk.setAttribute('transform', `translate(${p[0]} ${p[1]}) rotate(${Math.atan2(r[1] - q[1], r[0] - q[0]) / rad + 90})`);
      route.style.strokeDashoffset = L * (1 - u);
      const W = box.clientWidth, H = box.clientHeight, s = Math.max(Math.pow(2, z - Z0), W / data.journey.w, H / data.journey.h);
      const tx = Math.min(0, Math.max(W - data.journey.w * s, W / 2 - p[0] * s)), ty = Math.min(0, Math.max(H - data.journey.h * s, H / 2 - p[1] * s));
      camEl.style.transform = `translate(${tx}px, ${ty}px) scale(${s})`;
    };
    const place = (u, z) => { t = u; zNow = z; if (glm) glPlace(u); else imgPlace(u, z); };
    const go = (i) => {
      cur = i;
      caps.forEach((c, k) => c.classList.toggle('is-on', k === i));
      dots.forEach((d, k) => { d.classList.toggle('is-on', k <= i); d.setAttribute('aria-current', k === i ? 'step' : 'false'); });
      items.forEach((li, k) => li.classList.toggle('is-active', k === i));
      if (glm) { glm.easeTo({ center: at(i / N), zoom: zoomFor(i), duration: reduce ? 0 : 1600 }); glm.setPaintProperty('cities', 'circle-opacity', i === N ? 1 : 0); glm.setPaintProperty('cities', 'circle-stroke-opacity', i === N ? 1 : 0); }
      cities?.classList.toggle('is-on', i === N);
      const from = t, to = i / N, zf = zNow || zoomFor(0), zt = zoomFor(i); cancelAnimationFrame(anim);
      if (reduce) { place(to, zt); return; }
      // Zoom out a little mid-flight and back in at the end, like a flight tracker.
      const t0 = performance.now(), D = 1600, ease = (x) => (x < 0.5 ? 2 * x * x : 1 - Math.pow(-2 * x + 2, 2) / 2), dip = Math.abs(to - from) > 0.3 ? 0.35 : 0;
      const tick = (now) => { const k = Math.min(1, (now - t0) / D), e = ease(k); place(from + (to - from) * e, zf + (zt - zf) * e - dip * Math.sin(Math.PI * k)); if (k < 1) anim = requestAnimationFrame(tick); };
      anim = requestAnimationFrame(tick);
    };
    // A click wins over the scroll observer for a moment (opening a step shifts the layout under the observer).
    dots.forEach((d) => d.addEventListener('click', () => { const i = Number(d.dataset.go); lock = performance.now(); sbs?.openStep?.(i); go(i); }));
    sbs?.addEventListener('ap:step', (e) => { lock = performance.now(); go(e.detail); });
    if (!reduce && 'IntersectionObserver' in window) {
      const io = new IntersectionObserver((es) => es.forEach((en) => { if (en.isIntersecting && !phone() && performance.now() - lock > 1800) { const i = items.indexOf(en.target); if (i > -1 && i !== cur) go(i); } }), { rootMargin: '-35% 0px -55% 0px' });
      items.forEach((li) => io.observe(li));
    }
    place(0, zoomFor(0)); addEventListener('resize', () => { if (!glm) imgPlace(t, zNow); });
    glMap($('[data-gl="journey"]', jm), { center: at(0), zoom: zoomFor(0), interactive: false }).then((map) => {
      if (!map) return; glm = map;
      map.addSource('route', { type: 'geojson', data: { type: 'Feature', geometry: { type: 'LineString', coordinates: arc } } });
      map.addSource('done', { type: 'geojson', data: { type: 'Feature', geometry: { type: 'LineString', coordinates: [A, A] } } });
      map.addSource('cities', { type: 'geojson', data: { type: 'FeatureCollection', features: Object.values(data.jobs || {}).map((j) => ({ type: 'Feature', geometry: { type: 'Point', coordinates: j.ll } })) } });
      map.addLayer({ id: 'route', type: 'line', source: 'route', paint: { 'line-color': '#22252b', 'line-opacity': 0.55, 'line-width': 2, 'line-dasharray': [2, 2] } });
      map.addLayer({ id: 'done', type: 'line', source: 'done', layout: { 'line-cap': 'round' }, paint: { 'line-color': '#d9302b', 'line-width': 4.5 } });
      map.addLayer({ id: 'cities', type: 'circle', source: 'cities', paint: { 'circle-radius': 5, 'circle-color': '#d9302b', 'circle-stroke-color': '#fff', 'circle-stroke-width': 2, 'circle-opacity': 0, 'circle-stroke-opacity': 0, 'circle-opacity-transition': { duration: 600 }, 'circle-stroke-opacity-transition': { duration: 600 } } });
      const o = document.createElement('div'); o.className = 'ap-glcity'; o.textContent = 'Ankara ofisi'; new GL.Marker({ element: o, anchor: 'left', offset: [-6, 0] }).setLngLat(A).addTo(map);
      const pe = document.createElement('div'); pe.className = 'ap-plane'; pe.innerHTML = icon('flight');
      plane = new GL.Marker({ element: pe, rotationAlignment: 'map' }).setLngLat(at(t)).addTo(map);
      glPlace(t); map.jumpTo({ center: at(cur / N), zoom: zoomFor(cur) });
    });
  }

  // Quote builder: goal shortcuts tick packages; the summary lists each ticked package as a removable line item with an animated total. "Bilmiyorum" keeps recognition as a 1.000-1.200 € range.
  $$('[data-quote]').forEach((qz) => {
    const sws = $$('input[data-k]', qz), rbWrap = $('[data-rbwrap]', qz), presets = $$('[data-preset]', qz);
    const totEl = $('[data-qtot]', qz), leg = $('[data-qleg]', qz), empty = $('[data-qempty]', qz), cnt = $('[data-qcount]', qz);
    const fmt = (lo, hi) => (lo === hi ? eur(Math.round(lo)) : `${eur(Math.round(lo)).replace(' €', '')}-${eur(Math.round(hi))}`);
    let shown = [0, 0], anim;
    const rbVal = () => $('[data-rbwrap] input:checked', qz)?.value || 'x';
    const price = (sw) => {
      if (sw.dataset.k !== 'denklik') { const v = Number(sw.dataset.p); return [v, v]; }
      const r = rbVal(); return r === 'rb' ? [1200, 1200] : r === 'nrb' ? [1000, 1000] : [1000, 1200];
    };
    const nameOf = (sw) => {
      if (sw.dataset.k !== 'denklik') return sw.dataset.t;
      const r = rbVal(); return r === 'rb' ? 'Mesleki denklik (düzenlenmiş)' : r === 'nrb' ? 'Mesleki denklik (düzenlenmemiş)' : 'Mesleki denklik';
    };
    const count = (to) => {
      cancelAnimationFrame(anim);
      const from = shown.slice(), t0 = performance.now(), D = reduce ? 0 : 450;
      const tick = (now) => {
        const k = D ? Math.min(1, (now - t0) / D) : 1, e = 1 - Math.pow(1 - k, 3);
        shown = [from[0] + (to[0] - from[0]) * e, from[1] + (to[1] - from[1]) * e];
        totEl.textContent = fmt(shown[0], shown[1]);
        if (k < 1) anim = requestAnimationFrame(tick); else shown = to.slice();
      };
      anim = requestAnimationFrame(tick);
    };
    const render = () => {
      const on = sws.filter((x) => x.checked); let lo = 0, hi = 0;
      on.forEach((x) => { const [a, b] = price(x); lo += a; hi += b; });
      if (rbWrap) rbWrap.hidden = !sws.find((x) => x.dataset.k === 'denklik')?.checked;
      leg.innerHTML = on.map((x) => { const [a, b] = price(x), im = $('.ap-qi__img', x.closest('.ap-qi')); return `<li>${im ? `<img src="${im.getAttribute('src')}" alt="">` : '<i></i>'}<span>${nameOf(x)}</span><b>${fmt(a, b)}</b><button type="button" class="ap-rc__rm" data-rm="${x.dataset.k}" aria-label="${nameOf(x)} paketini çıkar">×</button></li>`; }).join('');
      empty.hidden = on.length > 0; if (cnt) cnt.textContent = on.length ? `${on.length} paket` : '';
      $$('.ap-qi', qz).forEach((row) => row.classList.toggle('is-on', !!$('input[data-k]', row)?.checked));
      count([lo, hi]);
    };
    const markPreset = (key) => presets.forEach((b) => b.setAttribute('aria-checked', b.dataset.pk === key));
    presets.forEach((b) => b.addEventListener('click', () => {
      const sel = JSON.parse(b.dataset.preset);
      sws.forEach((x) => { x.checked = x.dataset.k in sel; });
      if (sel.denklik) { const r = $(`[data-rbwrap] input[value="${sel.denklik}"]`, qz); if (r) r.checked = true; }
      markPreset(b.dataset.pk); render();
    }));
    qz.addEventListener('change', (e) => { if (e.target.matches('input[data-k]')) markPreset(''); render(); });
    leg.addEventListener('click', (e) => {
      const b = e.target.closest('[data-rm]'); if (!b) return;
      const sw = sws.find((x) => x.dataset.k === b.dataset.rm); if (sw) sw.checked = false; markPreset(''); render();
    });
    render();
  });

  // SSS page: live search over questions and answers; topic sections hide when nothing in them matches.
  const fq = $('[data-fqq]');
  if (fq) {
    const items = $$('[data-fq]'), secs = $$('.ap-fqs'), cnt = $('[data-fqcount]'), none = $('[data-fqempty]');
    fq.addEventListener('input', () => {
      const t = norm(fq.value); let n = 0;
      items.forEach((it) => { const on = !t || it.dataset.fq.includes(t); it.hidden = !on; if (on) n++; });
      secs.forEach((s) => { s.hidden = !$$('[data-fq]', s).some((it) => !it.hidden); });
      none.hidden = n > 0; cnt.textContent = t ? `${n} soru bulundu` : '';
    });
  }

  // Recognition checker: the USWDS combo box updates the select and fires "change".
  const chk = $('[data-check]');
  if (chk) {
    const sel = $('[data-meslek]', chk), out = $('[data-check-out]', chk), sig = $('[data-sig]', chk), cta = chk.dataset.cta;
    const alert = (type, h, body) => `<div class="usa-alert usa-alert--${type} ap-answer"><div class="usa-alert__body"><h3 class="usa-alert__heading">${h}</h3><p class="usa-alert__text">${body}</p><a class="usa-button margin-top-2" href="${cta}">Ücretsiz göç analizi iste</a></div></div>`;
    const RB = alert('warning', 'Denklik şart', `Sağlık, eğitim, hukuk ve imza yetkisi gerektiren mühendislik ya da mimarlık gibi düzenlenmiş mesleklerde Almanya’da çalışmak için denklik şart. <b>Uygun paket:</b> Mesleki denklik (düzenlenmiş meslek), ${eur(1200)}.`);
    const NRB = alert('success', 'Denklik zorunlu değil', `Düzenlenmemiş mesleklerde denklik zorunlu değil, ama işe alımda büyük avantaj sağlar. <b>Uygun paket:</b> Mesleki denklik (düzenlenmemiş meslek), ${eur(1000)}.`);
    const run = () => {
      const [c] = (sel.value || '').split('|');
      sig.hidden = c !== 'sig';
      if (!c) { out.innerHTML = ''; return; }
      if (c === 'x') { out.innerHTML = alert('info', 'Listede yok mu?', 'Sorun değil: ücretsiz göç analizinde mesleğini birlikte değerlendiririz.'); return; }
      if (c === 'sig') { const r = $('input[name=sig]:checked', chk)?.value; out.innerHTML = !r ? '' : r === 'evet' ? RB : r === 'hayir' ? NRB : alert('info', 'Birlikte netleştirelim', 'İmza yetkisi gerekip gerekmediğini ön görüşmede birlikte netleştirelim.'); return; }
      out.innerHTML = c === 'rb' ? RB : NRB;
    };
    chk.addEventListener('change', run);
  }

  // Readiness checklist (Fırsat Kartı): ticks move the dot from Türkiye to Almanya.
  const rdy = $('[data-ready]');
  if (rdy) {
    const boxes = $$('input', rdy), bar = $('[data-ready-bar]', rdy), txt = $('[data-ready-txt]', rdy);
    const upd = () => { const n = boxes.filter((b) => b.checked).length; bar.style.width = (n / boxes.length * 100) + '%';
      txt.textContent = n === boxes.length ? 'Hepsi hazır: ön görüşmede başvuru stratejini birlikte çıkaralım.' : `${boxes.length} konudan ${n} tanesi hazır.`; };
    rdy.addEventListener('change', upd); upd();
  }

  // Per-job question tiles on profession pages
  $$('[data-jobqa]').forEach((f) => {
    const out = $('[data-jobqa-out]', f), qa = JSON.parse(f.dataset.jobqa);
    f.addEventListener('change', () => { out.innerHTML = answerBox(qa[Number($('input:checked', f).value)]); scrollNear(out); });
  });

  // Help centre: type-ahead suggestions, category chips with counts, "show all".
  $$('[data-hc]').forEach((hc) => {
    const q = $('[data-hcq]', hc), sug = $('[data-hcsug]', hc), chips = $$('.ap-chip', hc), heads = $$('.usa-accordion__heading', hc), empty = $('[data-hcempty]', hc), more = $('[data-hcmore]', hc);
    let limit = Number(hc.dataset.limit) || 0, cat = '';
    const body = (h) => $('#' + $('button', h).getAttribute('aria-controls'));
    const open = (h) => { const b = $('button', h); b.setAttribute('aria-expanded', 'true'); body(h).hidden = false; };
    const apply = () => {
      const term = norm(q.value); let n = 0;
      heads.forEach((h) => { const hit = (!cat || h.dataset.cat === cat) && (!term || norm(h.textContent + ' ' + body(h).textContent).includes(term));
        const show = hit && (!limit || term || cat || n < limit); h.hidden = !show; if (!show) body(h).hidden = true; else if (term) open(h); if (show) n++; });
      empty.hidden = n > 0; if (more) more.hidden = !limit || !!term || !!cat;
      // suggestions: question titles that match what was typed
      // titles that match first, then answers that mention the term
      const hits = term ? [...heads.filter((h) => norm(h.textContent).includes(term)), ...heads.filter((h) => !norm(h.textContent).includes(term) && norm(body(h).textContent).includes(term))].slice(0, 5) : [];
      sug.innerHTML = hits.map((h) => `<li role="option"><button type="button" data-to="${h.id}">${h.textContent.trim()}</button></li>`).join('');
      sug.hidden = !hits.length; q.setAttribute('aria-expanded', hits.length > 0);
    };
    q.addEventListener('input', apply);
    q.addEventListener('keydown', (e) => { if (e.key === 'Escape') { sug.hidden = true; q.setAttribute('aria-expanded', 'false'); } });
    sug.addEventListener('click', (e) => { const b = e.target.closest('[data-to]'); if (!b) return; const h = $('#' + b.dataset.to, hc); sug.hidden = true;
      heads.forEach((x) => { if (x !== h) { $('button', x).setAttribute('aria-expanded', 'false'); body(x).hidden = true; } }); h.hidden = false; open(h);
      h.scrollIntoView({ block: 'center', behavior: reduce ? 'auto' : 'smooth' }); $('button', h).focus({ preventScroll: true }); });
    chips.forEach((c) => c.addEventListener('click', () => { chips.forEach((x) => x.setAttribute('aria-pressed', x === c)); cat = c.dataset.cat; apply(); }));
    more?.addEventListener('click', () => { limit = 0; apply(); });
    document.addEventListener('click', (e) => { if (!hc.contains(e.target)) sug.hidden = true; });
    apply();
  });

  // About page: the route draws itself once the map is on screen.
  $$('[data-draw]').forEach((f) => {
    if (reduce || !('IntersectionObserver' in window)) { f.classList.add('is-drawn'); return; }
    const io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { f.classList.add('is-drawn'); io.disconnect(); } }), { threshold: 0.4 });
    io.observe(f);
  });

  // Webinar registration (mockup: nothing is sent)
  $$('[data-evform]').forEach((f) => f.addEventListener('submit', (e) => {
    e.preventDefault();
    const ok = $('#ev-ad', f).value.trim() && /\S+@\S+\.\S+/.test($('#ev-mail', f).value) && $('#ev-kvkk', f).checked;
    $('[data-everr]', f).hidden = !!ok; f.classList.toggle('usa-form-group--error', !ok);
    if (!ok) return;
    f.hidden = true; const done = $('[data-evok]', f.parentElement); done.hidden = false; done.focus();
  }));

  // Free analysis wizard: one question per screen, USWDS step indicator, check answers with "Değiştir", confirmation.
  const wz = $('[data-wizard]');
  if (wz) {
    const steps = $$('[data-step]', wz), next = $('[data-next]', wz), prev = $('[data-prev]', wz), review = $('[data-review]', wz), intro = $('[data-intro]');
    const ind = $('[data-wz-steps]'), segs = $$('.usa-step-indicator__segment', ind), curN = $('[data-wz-cur]'), title = $('[data-wz-title]');
    const Q = steps.length - 1; let i = 0, fromCheck = false;
    const labels = { meslek: 'Meslek', hedef: 'Hedef', almanca: 'Almanca', iletisim: 'İletişim', kontrol: 'Kontrol' };
    const val = (s) => {
      const k = s.dataset.step;
      if (k === 'meslek') return $('#w-meslek').value;
      if (k === 'hedef') return $$('input:checked', s).map((x) => x.value).join(', ');
      if (k === 'almanca') return $('input:checked', s)?.value || '';
      if (k === 'iletisim') { const ad = $('#w-ad').value.trim(), tel = $('#w-tel').value.trim(), mail = $('#w-mail').value.trim(); return ad && (tel || mail) ? [ad, tel, mail].filter(Boolean).join(', ') : ''; }
      return 'ok';
    };
    const show = (k) => {
      i = k; steps.forEach((s, n) => { s.hidden = n !== k; });
      segs.forEach((s, n) => { s.classList.toggle('usa-step-indicator__segment--complete', n < k); s.classList.toggle('usa-step-indicator__segment--current', n === k); n === k ? s.setAttribute('aria-current', 'true') : s.removeAttribute('aria-current'); });
      curN.textContent = k + 1; title.textContent = labels[steps[k].dataset.step]; intro.hidden = k !== 0;
      prev.hidden = k === 0; next.textContent = k === Q ? 'Gönder' : 'Devam et';
      if (k === Q) review.innerHTML = steps.slice(0, Q).map((s, n) => `<tr><th scope="row">${labels[s.dataset.step]}</th><td>${esc(val(s))}</td><td class="text-right"><button type="button" class="usa-button usa-button--unstyled" data-go="${n}">Değiştir<span class="usa-sr-only"> ${labels[s.dataset.step]}</span></button></td></tr>`).join('');
      ind.scrollIntoView({ block: 'start', behavior: reduce ? 'auto' : 'smooth' });
    };
    next.addEventListener('click', () => {
      const s = steps[i], err = $('[data-err]', s);
      if (i < Q && !val(s)) { err.hidden = false; s.classList.add('usa-form-group--error'); $('input', s)?.focus(); return; }
      if (err) { err.hidden = true; s.classList.remove('usa-form-group--error'); }
      if (i === Q) { wz.hidden = true; ind.hidden = true; const d = $('[data-done]'); d.hidden = false; d.focus(); return; }
      show(fromCheck ? Q : i + 1); if (i === Q) fromCheck = false;
    });
    prev.addEventListener('click', () => show(Math.max(0, i - 1)));
    review.addEventListener('click', (e) => { const b = e.target.closest('[data-go]'); if (b) { fromCheck = true; show(Number(b.dataset.go)); } });
  }

  // Floating CTA: hidden at the top of the page and while the hero, the price calculator (it has its own sticky bar) or the footer is on screen.
  const fab = $('[data-fab]');
  if (fab) {
    const seen = new Set(), blockers = $$('[data-vh], [data-quote], .usa-footer');
    const sync = () => fab.classList.toggle('is-on', scrollY > 300 && seen.size === 0);
    if ('IntersectionObserver' in window) {
      const io = new IntersectionObserver((es) => { es.forEach((e) => (e.isIntersecting ? seen.add(e.target) : seen.delete(e.target))); sync(); });
      blockers.forEach((el) => io.observe(el));
    }
    addEventListener('scroll', sync, { passive: true });
    sync();
  }
})();
