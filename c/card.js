// A postcard that travels inside its own link.
//
// https://post.hopperlace.tech/c/<picture>/#1<message>e
// The part after # is the sender's message, names, stamp and date. Browsers
// never send that part to a website, so no server sees it. It always starts
// with a version number and ends in "e", which shows if a link was cut short.
{
  const $ = id => document.getElementById(id);
  const here = JSON.parse($('card-data').textContent);
  const MAX = { message: 280, name: 40 };
  const STAMPS = [
    ['ONE PENNY', '✦', '#7d2d21', '#f3e2d4'], ['TWO PENCE', '❦', '#5f5140', '#efe6d0'], ['THREE PENCE', '☘', '#5c6b4f', '#e8ecd9'],
    ['SIXPENCE', '⚓', '#41586b', '#dfe7ee'], ['TWO CENTS', '✶', '#6b4a2f', '#f5ead8'], ['TWO CENTS', '☼', '#46362b', '#eee5d2'], ['TWO CENTS', '⚜', '#564768', '#ece6ef'],
  ];
  const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  const clean = (v, max) => typeof v === 'string' ? [...v.replace(/[\u0000-\u0009\u000b-\u001f\u007f\u202a-\u202e\u2066-\u2069]/g, '')].slice(0, max).join('').trim() : '';

  const pack = n => {
    const bytes = new TextEncoder().encode(JSON.stringify([n.message, n.to, n.from, n.stamp, n.date]));
    return '1' + btoa(String.fromCharCode(...bytes)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '') + 'e';
  };
  // null: no message in the link. false: there was one, but it arrived damaged.
  const unpack = hash => {
    if (!hash) return null;
    try {
      const m = /^1([\w-]+)e$/.exec(hash);
      const raw = atob(m[1].replace(/-/g, '+').replace(/_/g, '/'));
      const [message, to, from, stamp, date] = JSON.parse(new TextDecoder('utf-8', { fatal: true }).decode(Uint8Array.from(raw, c => c.charCodeAt(0))));
      const note = { message: clean(message, MAX.message), to: clean(to, MAX.name), from: clean(from, MAX.name), stamp: STAMPS[stamp] ? stamp : 0, date: /^\d{4}-\d\d-\d\d$/.test(date) ? date : '' };
      return note.message ? note : false;
    } catch { return false; }
  };

  const stampView = i => {
    const [face, glyph, ink, paper] = STAMPS[i], s = el('span', 'stamp');
    s.style.setProperty('--si', ink); s.style.setProperty('--sp', paper);
    s.append(el('i', '', glyph + '\ufe0e'), face); return s;
  };
  const MONTHS = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC'];
  const card = $('card'), stage = $('stage');

  function drawPicture(c) {
    $('front').src = '/cards/' + c.id + '-small.jpg';
    $('front').alt = c.title;
    stage.style.setProperty('--ar', c.ar);
    stage.classList.toggle('tall', c.ar < 1);
  }
  function drawBack(n) {
    const msg = $('msg'), addr = $('addr');
    msg.replaceChildren(el('span', '', (n.to ? 'Dear ' + n.to + ',\n' : '') + n.message), el('span', 'from', n.from));
    const corner = el('span', 'corner'); corner.append(stampView(n.stamp));
    if (n.date) { const [y, m, d] = n.date.split('-'); corner.append(el('span', 'mark', MONTHS[m - 1] + ' ' + +d + '\n' + y)); }
    addr.replaceChildren(corner, el('span', 'to', n.to || 'You'));
    fit();
  }
  // Long messages get smaller handwriting, as they would on a real card.
  function fit() {
    const msg = $('msg');
    for (let size = Math.max(26, Math.min(38, Math.round(card.clientWidth / 15))); size >= 11; size--) { msg.style.fontSize = size + 'px'; if (msg.scrollHeight <= msg.clientHeight + 1) break; }
  }
  const turn = over => { card.classList.toggle('over', over); card.setAttribute('aria-label', over ? 'The back of the postcard. Turn it over to see the picture.' : 'The picture side of the postcard. Turn it over to read the message.'); };
  new ResizeObserver(fit).observe(card);
  document.fonts?.ready.then(fit);

  // ---- reading
  const note = unpack(location.hash.slice(1));
  drawPicture(here);
  if (note) {
    document.title = 'A postcard for you';
    $('title').textContent = note.from ? 'A postcard from ' + note.from : 'You’ve got a postcard';
    drawBack(note);
  } else {
    $('title').textContent = note === false ? 'This card’s message got lost in the post' : here.title;
    $('sub').textContent = note === false ? 'Part of the link is missing. Ask for it again, or send a card of your own.' : 'Write on the back and send it to someone.';
    $('turn').hidden = true; $('reply').hidden = false; $('reply').textContent = 'Write a postcard';
    card.disabled = true;
  }
  const read = () => { const over = !card.classList.contains('over'); turn(over); if (over) { $('turn').hidden = true; $('reply').hidden = false; $('nudge').hidden = false; } };
  card.onclick = () => { if (!card.disabled) read(); };
  $('turn').onclick = () => { read(); };

  // ---- writing
  let picked = here, stamp = 0;
  const today = () => { const d = new Date(); return [d.getFullYear(), String(d.getMonth() + 1).padStart(2, '0'), String(d.getDate()).padStart(2, '0')].join('-'); };
  const draft = () => ({ message: clean($('message').value, MAX.message), to: clean($('to').value, MAX.name), from: clean($('from').value, MAX.name), stamp, date: today() });
  const refresh = () => { const n = draft(); drawBack({ ...n, message: n.message || 'Your message goes here…' }); $('send').disabled = !n.message; $('done').textContent = ''; $('copy').hidden = true; };
  const choose = (wrap, button) => { for (const b of wrap.children) b.setAttribute('aria-pressed', b === button); };

  function addPicture(c, on) {
    const b = el('button'), img = el('img'); b.type = 'button'; b.setAttribute('aria-label', c.title); b.setAttribute('aria-pressed', !!on);
    img.src = '/cards/' + c.id + '-small.jpg'; img.alt = ''; img.loading = 'lazy'; b.append(img);
    b.onclick = () => { picked = c; choose($('pics'), b); drawPicture(c); turn(false); refresh(); };
    $('pics').append(b);
  }
  async function morePictures() {
    try {
      const feed = await (await fetch('/cards.json')).json(), shapes = await (await fetch('/c/shapes.json')).json();
      const { anchor, order } = feed.schedule, day = Math.max(0, Math.floor((Date.now() - Date.parse(anchor + 'T00:00:00Z')) / 864e5));
      const byId = new Map(feed.items.map(i => [i.id, i]));
      for (let k = 0, n = 0; n < 11 && k < order.length; k++) {
        const i = byId.get(order[(day + k) % order.length]);
        if (!i || i.id === here.id || !shapes[i.id]) continue;
        addPicture({ id: i.id, title: i.title, ar: shapes[i.id] }); n++;
      }
    } catch { /* this card's own picture is enough to write on */ }
  }
  $('reply').onclick = () => {
    const back = !!note;
    $('title').textContent = back && note.from ? 'Write back to ' + note.from : back ? 'Write back' : 'Write a postcard';
    $('sub').textContent = ''; $('go').hidden = true; $('about').hidden = true; $('write').hidden = false;
    $('to').value = back ? note.from : ''; $('from').value = back ? note.to : '';
    addPicture(here, true); morePictures();
    STAMPS.forEach((s, i) => { const b = el('button'); b.type = 'button'; b.setAttribute('aria-label', 'Stamp ' + (i + 1) + ', ' + s[0].toLowerCase()); b.setAttribute('aria-pressed', i === 0); b.append(stampView(i)); b.onclick = () => { stamp = i; choose($('stamps'), b); turn(true); refresh(); }; $('stamps').append(b); });
    card.disabled = false; card.onclick = () => turn(!card.classList.contains('over'));
    refresh(); turn(true); window.scrollTo({ top: 0 });
  };
  for (const id of ['message', 'to', 'from']) { $(id).oninput = () => { turn(true); refresh(); }; }
  const link = () => location.origin + '/c/' + picked.id + '/#' + pack(draft());
  const copy = async () => { try { await navigator.clipboard.writeText(link()); $('done').textContent = 'Link copied. Paste it into a message.'; $('nudge-sent').hidden = false; } catch { $('done').textContent = 'Press and hold this link to copy it: ' + link(); } };
  $('copy').onclick = copy;
  $('write').onsubmit = async e => {
    e.preventDefault();
    if (!draft().message) return;
    $('copy').hidden = false;
    if (!navigator.share) return copy();
    try { await navigator.share({ url: link() }); $('done').textContent = 'Off it goes!'; $('nudge-sent').hidden = false; }
    catch (err) { if (err.name !== 'AbortError') copy(); }
  };
  // The message lives in the address after "#", so scroll without touching the address.
  for (const id of ['nudge', 'nudge-sent']) $(id).onclick = e => { e.preventDefault(); $('app').scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion:reduce)').matches ? 'auto' : 'smooth' }); };
  window.addEventListener('hashchange', () => location.reload());
}
