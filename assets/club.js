// TomiZ Club pages: sticky join button on phones, and the members' booking form (posts to the site's Make webhook, like the other forms).
(function stick() {
  const bar = document.querySelector('.cl-stick'), hero = document.getElementById('hero-cta'), join = document.getElementById('join'), free = document.getElementById('free');
  if (!bar || !hero || !join || !('IntersectionObserver' in window)) return;
  const seen = new Map();
  const io = new IntersectionObserver(es => {
    es.forEach(e => seen.set(e.target, e.isIntersecting));
    bar.classList.toggle('on', !seen.get(hero) && hero.getBoundingClientRect().bottom < 0 && !seen.get(join) && !(free && seen.get(free)));
  });
  io.observe(hero); io.observe(join); if (free) io.observe(free);
})();

(function book() {
  const form = document.getElementById('book');
  if (!form) return;
  const HOOK = window.TOMIZ_WEBHOOK || '';
  const msg = document.getElementById('book-msg'), btn = form.querySelector('button[type=submit]'), label = btn.textContent;
  const T = {
    name: 'נא למלא שם.',
    phone: 'נא למלא מספר טלפון תקין, למשל ⁦050-1234567⁩.',
    email: 'נא למלא כתובת אימייל תקינה.',
    ok: 'קיבלתי! אחזור אליכם בהקדם 💚',
    off: 'הטופס עוד לא מחובר. אפשר לכתוב לי בוואטסאפ או במייל ⁦office@tomizs.com⁩',
    fail: 'אופס, ההודעה לא נשלחה. נסו שוב, או כתבו לי בוואטסאפ.'
  };
  const checks = {
    name: v => v.trim().length >= 2,
    phone: v => { const d = v.replace(/[٠-٩۰-۹]/g, c => c.charCodeAt(0) & 15).replace(/[^\d+]/g, ''); return /^(?:\+?972|0)(?:5\d|7\d|[23489])\d{7}$/.test(d) || /^(?:\+|00)[1-9]\d{7,14}$/.test(d); },
    email: v => /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v.replace(/[‎‏‪-‮⁦-⁩]/g, '').trim())
  };
  const check = n => {
    const el = form.elements[n], ok = checks[n](el.value);
    el.setAttribute('aria-invalid', !ok);
    document.getElementById(el.getAttribute('aria-describedby')).textContent = ok ? '' : T[n];
    return ok;
  };
  let sending = false;
  const say = (t, cls) => { msg.textContent = t; msg.className = 'clm-msg ' + cls; msg.focus(); };
  form.addEventListener('submit', async e => {
    e.preventDefault();
    if (sending) return;
    const bad = Object.keys(checks).filter(n => !check(n));
    if (bad.length) { form.elements[bad[0]].focus(); return; }
    if (form.website.value) { say(T.ok, 'ok'); form.reset(); return; }
    if (!HOOK) { say(T.off, 'bad'); return; }
    sending = true; btn.disabled = true; btn.textContent = 'שולח...';
    const body = new URLSearchParams({
      name: form.name.value.trim(), phone: form.phone.value.replace(/[‎‏‪-‮⁦-⁩]/g, '').trim(), email: form.email.value.replace(/[‎‏‪-‮⁦-⁩]/g, '').trim(),
      kind: form.kind.value, message: form.message.value.trim(), source: form.dataset.source,
      page: location.pathname, sentAt: new Date().toISOString()
    });
    try {
      await fetch(HOOK, { method: 'POST', mode: 'no-cors', body });
      form.reset(); say(T.ok, 'ok');
    } catch (err) { say(T.fail, 'bad'); }
    sending = false; btn.disabled = false; btn.textContent = label;
  });
})();

// scroll reveal: cards rise in as they enter the screen. Armed only below the first screen, so nothing visible starts hidden.
(function reveal() {
  if (!('IntersectionObserver' in window) || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const els = [...document.querySelectorAll('.reveal, .cl-ev, .clm-card, .clm-off, .cl-steps li, .cl-faq details')];
  const below = els.filter(el => el.getBoundingClientRect().top > innerHeight);
  if (!below.length) return;
  document.documentElement.classList.add('js-reveal');
  below.forEach(el => { el.classList.add('reveal', 'pre'); });
  const io = new IntersectionObserver(es => es.forEach(e => {
    if (!e.isIntersecting) return;
    const sibs = [...e.target.parentElement.children].filter(c => c.classList.contains('pre'));
    e.target.style.transitionDelay = Math.min(sibs.indexOf(e.target), 4) * 90 + 'ms';
    e.target.classList.remove('pre'); io.unobserve(e.target);
  }), { rootMargin: '0px 0px -8% 0px' });
  below.forEach(el => io.observe(el));
})();

// Campaign tracking: keep src / utm_* from the landing address, report checkout starts and purchases to the Meta pixel.
(function track() {
  const KEYS = ['src', 'utm_source', 'utm_medium', 'utm_campaign', 'utm_content', 'utm_term'];
  const CFG = window.TOMIZ_CLUB || {};
  const store = {
    get() { try { return JSON.parse(localStorage.getItem('tomiz_club_src') || '{}'); } catch (e) { return {}; } },
    set(v) { try { localStorage.setItem('tomiz_club_src', JSON.stringify(v)); } catch (e) {} }
  };
  const QS = window.TOMIZ_QS || location.search; // /club/thanks/ cleans Hyp's reply off the address (src/hyp-return.html)
  const q = new URLSearchParams(QS), found = {};
  KEYS.forEach(k => { if (q.get(k)) found[k] = q.get(k).slice(0, 80); });
  if (Object.keys(found).length) store.set(Object.assign(found, { at: Date.now() }));
  const src = store.get();
  const fb = (...a) => { if (typeof window.fbq === 'function') window.fbq(...a); };
  const extra = { content_name: 'tomiz-club', source: src.src || src.utm_source || 'direct', campaign: src.utm_campaign || '' };

  document.querySelectorAll('a.cl-btn[href]').forEach(a => {
    const href = a.getAttribute('href');
    if (!/^https?:/.test(href) || /wa\.me|calendar|\/club\//.test(href)) return; // only the payment link
    if (CFG.pass_params) {
      const u = new URL(href);
      KEYS.forEach(k => { if (src[k] && !u.searchParams.has(k)) u.searchParams.set(k, src[k]); });
      a.href = u.toString();
    }
    a.addEventListener('click', () => fb('track', 'InitiateCheckout', Object.assign({ value: CFG.price || 69, currency: 'ILS' }, extra)));
  });

  if (document.querySelector('[data-page="thanks"]')) {
    // Hyp sends the buyer here with the payment details in the address (Id, CCode=0 for approved, name, email...).
    // Pass them to Make once per transaction: it adds the member and sends the welcome email.
    const id = q.get('Id');
    if (CFG.join_hook && id && q.get('CCode') === '0') {
      let done = '';
      try { done = localStorage.getItem('tomiz_club_join') || ''; } catch (e) {}
      if (done !== id) {
        const body = new URLSearchParams(QS);
        body.set('qs', QS.slice(1, 1500));
        body.set('src', src.src || src.utm_source || 'direct');
        if (src.utm_campaign) body.set('campaign', src.utm_campaign);
        body.set('page', location.pathname);
        fetch(CFG.join_hook, { method: 'POST', mode: 'no-cors', body, keepalive: true })
          .then(() => { try { localStorage.setItem('tomiz_club_join', id); } catch (e) {} })
          .catch(() => {});
      }
    }
    let sent = 0;
    try { sent = +localStorage.getItem('tomiz_club_purchase') || 0; } catch (e) {}
    if (Date.now() - sent > 25 * 864e5) { // one Purchase per browser per month, so refreshes don't double count
      fb('track', 'Purchase', Object.assign({ value: CFG.price || 69, currency: 'ILS' }, extra));
      try { localStorage.setItem('tomiz_club_purchase', String(Date.now())); } catch (e) {}
    }
  }
})();

// Free first session (9.12): sign-up posts to the site's Make webhook (marked by source), then /club/free/thanks/.
// The Meta Lead event fires once, on the thanks page, only after a successful send (flag in sessionStorage).
(function freeSession() {
  // The club waitlist reuses this form: data-hook="site" sends to the site's general lead webhook, data-thanks / data-lead set the
  // thanks page and the Lead event name, and no session date is sent.
  const FLAG = 'tomiz-club-free-lead';
  const lead = name => window.fbq && fbq('track', 'Lead', { content_name: name || 'club-free-2026-12-09' });
  if (document.querySelector('[data-page="free-thanks"]')) {
    let had = ''; try { had = sessionStorage.getItem(FLAG) || ''; sessionStorage.removeItem(FLAG); } catch (e) {}
    if (had) lead(had === '1' ? '' : had);
    return;
  }
  const form = document.getElementById('free-reg');
  if (!form) return;
  const SITE = form.dataset.hook === 'site', THANKS = form.dataset.thanks || '/club/free/thanks/', NAME = form.dataset.lead || '';
  const HOOK = SITE ? (window.TOMIZ_WEBHOOK || '') : ((window.TOMIZ_CLUB && window.TOMIZ_CLUB.free_hook) || window.TOMIZ_WEBHOOK || '');
  const note = document.getElementById('free-note'), btn = form.querySelector('button[type=submit]'), label = btn.textContent;
  const T = {
    name: 'נא למלא שם מלא.',
    phone: 'נא למלא מספר טלפון תקין, למשל ⁦050-1234567⁩.',
    email: 'נא למלא כתובת אימייל תקינה, למשל ⁦name@gmail.com⁩.',
    consent: SITE ? 'כדי שנעדכן אתכם כשההרשמה נפתחת צריך לאשר קבלת עדכונים.' : 'כדי לקבל את הקישור למפגש צריך לאשר קבלת עדכונים.',
    off: 'ההרשמה עוד לא מחוברת. אפשר לכתוב לי בוואטסאפ או במייל ⁦office@tomizs.com⁩',
    fail: 'אופס, ההרשמה לא נשלחה. בדקו את החיבור לאינטרנט ונסו שוב, או כתבו לי בוואטסאפ.'
  };
  const checks = {
    name: v => v.trim().length >= 2,
    phone: v => { const d = v.replace(/[٠-٩۰-۹]/g, c => c.charCodeAt(0) & 15).replace(/[^\d+]/g, ''); return /^(?:\+?972|0)(?:5\d|7\d|[23489])\d{7}$/.test(d) || /^(?:\+|00)[1-9]\d{7,14}$/.test(d); },
    email: v => /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v.replace(/[‎‏‪-‮⁦-⁩]/g, '').trim())
  };
  const check = n => {
    const el = form.elements[n], ok = checks[n](el.value);
    el.setAttribute('aria-invalid', !ok);
    document.getElementById(el.getAttribute('aria-describedby')).textContent = ok ? '' : T[n];
    return ok;
  };
  const checkConsent = () => {
    const ok = form.marketing.checked;
    form.marketing.setAttribute('aria-invalid', !ok);
    document.getElementById('f-ok-err').textContent = ok ? '' : T.consent;
    return ok;
  };
  let tried = false, sending = false;
  Object.keys(checks).forEach(n => form.elements[n].addEventListener('blur', () => { if (tried || form.elements[n].value) check(n); }));
  form.marketing.addEventListener('change', () => { if (tried) checkConsent(); });
  form.addEventListener('submit', async e => {
    e.preventDefault();
    if (sending) return;
    tried = true; note.textContent = '';
    const bad = Object.keys(checks).filter(n => !check(n));
    const okC = checkConsent();
    if (bad.length) { form.elements[bad[0]].focus(); return; }
    if (!okC) { form.marketing.focus(); return; }
    if (form.website.value) { location.href = THANKS; return; }
    if (!HOOK) { note.textContent = T.off; note.focus(); return; }
    sending = true; btn.disabled = true; btn.textContent = SITE ? 'שולחים...' : 'שומרים לכם מקום...';
    const utm = {};
    new URLSearchParams(location.search).forEach((v, k) => { if (k.startsWith('utm_') || k === 'src') utm[k] = v; });
    const body = new URLSearchParams({
      name: form.name.value.trim(), phone: form.phone.value.replace(/[‎‏‪-‮⁦-⁩]/g, '').trim(), email: form.email.value.replace(/[‎‏‪-‮⁦-⁩]/g, '').trim(),
      marketingConsent: form.marketing.checked, source: form.dataset.source,
      page: location.pathname, sentAt: new Date().toISOString(), ...utm
    });
    if (!SITE) body.set('session', '2026-12-09T10:00+02:00');
    const ctrl = new AbortController(), timer = setTimeout(() => ctrl.abort(), 15000);
    try {
      await fetch(HOOK, { method: 'POST', mode: 'no-cors', body, signal: ctrl.signal });
    } catch (err) {
      clearTimeout(timer);
      // Some in-app browsers (Instagram/Facebook) drop fetch: try a beacon before giving up.
      let beacon = false; try { beacon = !!(navigator.sendBeacon && navigator.sendBeacon(HOOK, body)); } catch (e) {}
      if (!beacon) {
        sending = false; btn.disabled = false; btn.textContent = label;
        note.textContent = T.fail; note.focus(); return;
      }
    }
    clearTimeout(timer);
    let stored = false; try { sessionStorage.setItem(FLAG, NAME || '1'); stored = true; } catch (e) {}
    if (!stored) lead(NAME);
    location.href = THANKS;
  });
  document.querySelectorAll('a[href="#free"], a[href="#join"]').forEach(a => a.addEventListener('click', () =>
    setTimeout(() => form.elements.name.focus({ preventScroll: true }), 450)));
})();
