// Store: remembers what the buyer went to pay for, and after payment tells Make once so it emails the product.
(function () {
  const S = window.TOMIZ_STORE || {}, PRODUCTS = S.products || {};
  const track = (ev, p) => { if (window.fbq && p) fbq('track', ev, { content_name: p.slug, value: p.price, currency: 'ILS' }); };

  document.querySelectorAll('a[data-buy]').forEach(a => a.addEventListener('click', () => {
    const p = PRODUCTS[a.dataset.buy];
    try { localStorage.setItem('tomiz_store', JSON.stringify({ slug: a.dataset.buy, at: Date.now() })); } catch (e) {}
    track('InitiateCheckout', p);
  }));

  const line = document.getElementById('st-line');
  if (!line) return;
  // /thanks/ (Hyp's one success page) keeps the payment details in this tab only and sends the buyer here with a clean address.
  let d = null;
  try { d = JSON.parse(window.TOMIZ_PAID || sessionStorage.getItem('tomiz_paid') || 'null'); } catch (e) {}
  if (!d || !PRODUCTS[d.slug]) return;
  const p = PRODUCTS[d.slug], q = new URLSearchParams(d.qs), id = q.get('Id') || '', email = (q.get('Fild2') || '').trim();
  const okMail = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email);
  line.textContent = okMail ? '"' + p.name + '" בדרך אליכם במייל.' : 'קניתם את "' + p.name + '". נשאר רק לשלוח לכם אותו.';
  document.getElementById('st-mail').textContent = okMail ? 'הקישור יגיע אל ' + email : 'לא קיבלנו כתובת מייל. כתבו לי בוואטסאפ לאן לשלוח';
  const key = 'tomiz_store_' + id;
  try { if (localStorage.getItem(key)) return; } catch (e) {}
  if (!S.hook || !id || q.get('CCode') !== '0') return;
  const body = new URLSearchParams({
    product: d.slug, hypName: d.by === 'amount' ? '' : p.hyp_name, matchedBy: d.by || 'name', hypId: id, ccode: q.get('CCode') || '', amount: q.get('Amount') || '',
    name: (q.get('Fild1') || '').replace(/\s+/g, ' ').trim(), email: okMail ? email : '', phone: q.get('cell') || '',
    // the full reply is passed on only when Hyp signs it, so that Make can check the signature with Hyp
    signed: q.get('Sign') ? d.qs : '', sentAt: new Date().toISOString()
  });
  fetch(S.hook, { method: 'POST', mode: 'no-cors', body, keepalive: true })
    .then(() => { try { localStorage.setItem(key, '1'); } catch (e) {} track('Purchase', p); })
    .catch(() => {});
})();
