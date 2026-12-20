'use strict';
const $ = id => document.getElementById(id);
const el = (tag, text, cls) => { const e = document.createElement(tag); if (text != null) e.textContent = text; if (cls) e.className = cls; return e; };
const button = (text, cls, onclick) => { const b = el('button', text, cls); b.type = 'button'; b.onclick = onclick; return b; };
const num = (n, d = 0) => n == null ? '–' : n.toLocaleString('tr-TR', { minimumFractionDigits: d, maximumFractionDigits: d });
const TYPES = { tek_parca: 'tek parça', cok_cumle: 'çok cümle', bolumler_arasi: 'bölümler arası', cevapsiz: 'cevapsız' };
const SPLITS = { train: 'eğitim', validation: 'doğrulama', test: 'test' };
const HOME = 'WIKI-KIZKULESI';

let catalog, method, state = {}, opening = 0, openDoc = null;
let job = null;                              // ekrandaki soru: {question, doc, runs: {C3: {search, answer, found, reply}}}
let sources = [], cited = [], measure = null; // ekrandaki yöntemin sonucu
const texts = new Map();

async function api(path, body) {
  const r = await fetch('/api/' + path, body && { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
  const data = await r.json();
  if (!r.ok) throw new Error(data.error || 'İstek başarısız');
  return data;
}

/* ---- üst çubuk ---- */
function drawMethods() {
  $('methods').replaceChildren(...catalog.methods.map(m => {
    const b = button(m.id, null, () => pickMethod(m.id));
    b.title = m.name;
    b.setAttribute('role', 'radio');
    b.setAttribute('aria-label', m.id + ' ' + m.name);
    b.setAttribute('aria-checked', m.id === method);
    b.tabIndex = m.id === method ? 0 : -1;
    return b;
  }));
  drawDetail();
}
function drawDetail() {
  const m = catalog.methods.find(x => x.id === method), n = state.ready?.[method];
  $('detail').textContent = [m.name, m.detail, n && num(n) + ' parça'].filter(Boolean).join(' · ');
}
async function pickMethod(id) {
  if (id === method) return;
  method = id;
  drawMethods();
  $('methods').querySelector('[aria-checked=true]').focus();
  if (job) return show(job);  // aynı soru, yeni yöntem; daha önce sorulduysa kayıttan gelir
  showDoc(openDoc || HOME);
  try { await api('index', { method: id }); } catch (e) { $('status').className = 'status bad'; $('status').textContent = e.message; }
}
$('methods').addEventListener('keydown', e => {
  const step = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
  if (!step) return;
  e.preventDefault();
  const ids = catalog.methods.map(m => m.id);
  pickMethod(ids[(ids.indexOf(method) + step + ids.length) % ids.length]);
});
async function poll() {
  try {
    state = await api('state');
    drawDetail();
    $('status').className = state.error ? 'status bad' : 'status';
    $('status').textContent = state.error || state.busy || (state.llm === 'hazır' ? 'Hazır' : '');
  } catch { $('status').className = 'status bad'; $('status').textContent = 'Sunucu kapalı'; }
  setTimeout(poll, state.busy ? 700 : 2000);
}

/* ---- soru seçme ---- */
function drawExamples() {
  $('examples').hidden = !!job || !!$('scope').value;
  $('examples').replaceChildren(el('p', 'Denemek için'), ...catalog.examples.map(q => button(q, null, () => ask(q))));
  $('dataset').open = !!$('scope').value && !job;
  drawList();
}
function drawList() {
  const word = $('find').value.trim().toLocaleLowerCase('tr'), doc = $('scope').value, title = id => catalog.docs.find(d => d.id === id).title;
  const hits = catalog.questions.filter(q => (!doc || q.doc === doc) && (!word || (q.text + ' ' + title(q.doc)).toLocaleLowerCase('tr').includes(word)));
  $('found').textContent = num(hits.length) + ' soru' + (hits.length > 30 ? ', ilk 30’u listeleniyor' : '');
  $('list').replaceChildren(...hits.slice(0, 30).map(q => {
    const b = button(null, 'pick', () => ask(q.text));
    b.append(el('span', q.text), el('small', title(q.doc) + ' · ' + TYPES[q.type] + ' · ' + SPLITS[q.split]));
    return b;
  }));
}

/* ---- soru ve yanıt ---- */
const colorOf = n => { const i = cited.indexOf(n); return i < 0 ? null : String(i % 6 + 1); };

/* Her yöntemin araması ve yanıtı bir kez istenir; söz (promise) saklandığı için karşılaştırma sürerken
   aynı yönteme geçmek ikinci bir istek başlatmaz. */
function load(j, m) {
  const r = j.runs[m] ??= {}, body = { question: j.question, method: m, doc: j.doc };
  r.search ??= api('search', body).then(x => r.found = x);
  r.answer ??= r.search.then(() => api('answer', body)).then(x => r.reply = x);
  r.answer.catch(() => { delete j.runs[m]; });  // hata olursa yeniden denenebilsin
  return r;
}
function ask(question) {
  question = question.trim();
  if (!question) return $('question').focus();
  job = { question, doc: $('scope').value || null, runs: {} };
  $('question').value = ''; $('question').placeholder = 'Başka bir şey sor';
  $('examples').hidden = true; $('dataset').open = false; $('result').hidden = false;
  $('asked').firstElementChild.textContent = question;
  $('compareTable').replaceChildren(); $('compareGo').hidden = false;
  document.querySelector('.thread').scrollTop = 0;
  return show(job);
}
async function show(j) {
  const m = method, here = () => job === j && method === m, r = load(j, m);
  sources = []; cited = []; measure = null;
  $('meta').textContent = ''; $('measure').hidden = true; drawSources(); markRow();
  if (!r.reply) { $('result').className = 'working'; $('answer').className = 'quiet'; $('answer').textContent = 'Belgeler taranıyor…'; }
  try {
    const found = await r.search;
    if (!here()) return;
    sources = found.sources; measure = found.measure; drawSources();
    if (!r.reply) {
      $('answer').textContent = sources.length + ' parça bulundu, yanıt yazılıyor…';
      if (sources[0]) showDoc(sources[0].doc_id, sources[0].n);
    }
    const reply = await r.answer;
    if (!here()) return;
    cited = reply.cited;
    $('answer').className = ''; $('answer').textContent = reply.answer;
    for (const n of cited) {
      const chip = button('[' + n + ']', 'chip', () => focusSource(n));
      chip.dataset.k = colorOf(n); chip.title = 'Belgede göster';
      $('answer').append(chip);
    }
    $('meta').textContent = [m, sources.length + ' parça okundu', num(found.tokens) + ' token', num(reply.seconds, 1) + ' sn',
      reply.truncated && 'yanıt uzunluk sınırında kesildi', !cited.length && !reply.no_answer && 'model kaynak göstermedi'].filter(Boolean).join(' · ');
    drawSources(); drawMeasure(reply);
    const first = cited[0] ?? sources[0]?.n;
    if (first) showDoc(sources[first - 1].doc_id, first);
  } catch (e) { if (here()) { $('answer').className = 'quiet'; $('answer').textContent = 'Olmadı: ' + e.message; } }
  finally { if (here()) $('result').className = ''; }
}
function sourceRow(s) {
  const b = button(null, 'source', () => focusSource(s.n)), i = el('i', s.n);
  if (colorOf(s.n)) i.dataset.k = colorOf(s.n);
  b.append(i, el('span', s.title), el('small', 'karakter ' + num(s.start) + '–' + num(s.end)));
  return b;
}
function drawSources() {
  const rest = sources.filter(s => !cited.includes(s.n));
  $('cited').replaceChildren(...cited.map(n => sourceRow(sources[n - 1])));
  $('others').hidden = !rest.length;
  $('others').firstElementChild.textContent = cited.length ? 'Modelin okuyup kaynak göstermediği ' + rest.length + ' parça' : 'Modelin okuduğu ' + rest.length + ' parça';
  $('others').lastElementChild.replaceChildren(...rest.map(sourceRow));
}

/* ---- ölçüm: yalnız veri setindeki sorularda ---- */
const abstention = a => a === null ? 'belirsiz' : a ? 'kaçındı' : 'yanıt verdi';
function table(head, rows) {
  const t = el('table'), tr = el('tr');
  head.forEach(h => tr.append(el('th', h)));
  t.append(el('thead')); t.tHead.append(tr);
  t.append(el('tbody')); t.tBodies[0].append(...rows);
  return t;
}
function row(values, cls) { const tr = el('tr', null, cls); tr.append(...values.map(v => el('td', v))); return tr; }

function drawMeasure(reply) {
  const m = measure, box = $('measure');
  box.hidden = !m;
  if (!m) return;
  const parts = [el('h3', 'Ölçüm')];
  parts.push(el('p', 'Veri setinden · ' + TYPES[m.type] + ' · ' + SPLITS[m.split] + ' bölümü', 'meta'));
  if (m.type === 'cevapsiz') {
    parts.push(el('p', 'Bu sorunun yanıtı belgede yok, modelin kaçınması gerekiyor. ' + (reply.abstained === null
      ? 'Yanıt hem kaçınıyor hem bilgi veriyor; kalıp kuralı karar veremedi.' : reply.abstained ? 'Kaçındı.' : 'Kaçınmadı, yanıt verdi.')));
  } else {
    const ref = el('p'); ref.append(el('b', 'Doğru yanıt '), m.reference || '–');
    const total = new Set(m.evidence.map(e => e.start + '-' + e.end)).size;
    const got = el('p', Math.round(m.recall * total) + ' / ' + total + ' kanıt bölümü modele eksiksiz ulaştı. ');
    got.append(button('Kanıtı belgede göster', 'link', () => showDoc(m.doc_id, null, true)));
    parts.push(ref, got);
    const dl = el('dl');
    for (const [name, value, help] of [
      ['Recall@' + m.k, m.recall, 'Tamamı modele giden kanıt bölümlerinin oranı'],
      ['Kapsama', m.coverage, 'Kanıt karakterlerinin modele giden oranı'],
      ['Kesinlik', m.precision, 'Modele giden metnin kanıt olan oranı'],
      ['MRR@10', m.mrr, 'İlk ilgili parça kaçıncı sırada: 1, 1/2, 1/3…'],
      ['nDCG@10', m.ndcg, 'İlk 10 sıralamanın ideale yakınlığı'],
      ['Parçalanma', m.fragmentation, 'Bir kanıt bölümünün kaç parçaya bölündüğü']]) {
      const d = el('div'); d.title = help; d.append(el('dt', name), el('dd', num(value, 2))); dl.append(d);
    }
    parts.push(dl, el('p', job.doc ? 'Yalnız seçili belgede arandı; sonuç tablolarında 12 test belgesinin hepsinde aranmıştı.'
      : 'Burada ' + catalog.docs.length + ' belgede aranıyor, sonuç tablolarında 12 test belgesinde aranmıştı; tek soruluk değerler birebir tutmayabilir.', 'meta'));
  }
  if (m.recorded.length) {
    const d = el('details'), wrap = el('div', null, 'wide');
    d.append(el('summary', 'Nihai koşudaki yanıtlar ve hakem puanları'));
    wrap.append(table(['', 'Yanıt', 'Doğruluk', 'Tamlık', 'Bağlılık'], m.recorded.map(r =>
      row([r.method, r.answer, num(r.judge_correctness), num(r.judge_completeness), num(r.judge_faithfulness)]))));
    d.append(wrap, el('p', 'Puanları Qwen3-8B verdi, 0–2 arası. Yukarıdaki canlı yanıta değil, kayıtlı yanıta ait.', 'meta'));
    parts.push(d);
  }
  box.replaceChildren(...parts);
}

/* ---- karşılaştırma ---- */
$('compareGo').onclick = async () => {
  const j = job;
  $('compareGo').hidden = true;
  j.comparing = true;
  drawCompare(j);
  for (const m of catalog.methods) {
    const r = load(j, m.id);
    for (const step of [r.search, r.answer]) {
      try { await step; } catch (e) { (j.errors ??= {})[m.id] = e.message; break; }
      if (job !== j) return;  // yeni soru soruldu
      drawCompare(j);
    }
  }
  if (job === j) drawCompare(j);
};
function drawCompare(j) {
  const known = Object.values(j.runs).find(r => r.found)?.found.measure, none = known?.type === 'cevapsiz';
  const head = ['Yöntem', ...(!known ? [] : none ? ['Davranış'] : ['Recall', 'MRR', 'nDCG']), 'Parça', 'Token', 'Süre'];
  const t = table(head, catalog.methods.flatMap(m => {
    const r = j.runs[m.id] || {}, f = r.found, a = r.reply, x = f?.measure;
    const scores = !known ? [] : none ? [a ? abstention(a.abstained) : '…'] : [num(x?.recall, 2), num(x?.mrr, 2), num(x?.ndcg, 2)];
    const top = row([null, ...scores, num(f?.sources.length), num(f?.tokens), a ? num(a.seconds, 1) + ' sn' : '…'], 'numbers');
    const pick = button(m.id, 'link', () => pickMethod(m.id));
    pick.title = m.name + ': belgede göster';
    top.firstChild.append(pick);
    top.dataset.m = m.id;
    const text = el('td', a ? a.answer : j.errors?.[m.id] ? 'Olmadı: ' + j.errors[m.id] : f ? 'Yanıt yazılıyor…' : 'Sırada');
    text.colSpan = head.length;
    if (!a) text.className = 'quiet';
    const below = el('tr', null, 'said'); below.append(text);
    return [top, below];
  }));
  const wrap = el('div', null, 'wide'); wrap.append(t);
  $('compareTable').replaceChildren(el('h3', 'Altı yöntem, aynı soru'), wrap,
    el('p', 'Süre yalnız yanıt üretimi. Tek soru yöntemlerin genel başarısını göstermez; onun için Sonuçlar sayfası var.', 'meta'));
  markRow();
}
function markRow() { for (const tr of $('compareTable').querySelectorAll('tr[data-m]')) tr.classList.toggle('on', tr.dataset.m === method); }

/* ---- okuyucu ---- */
/* Sunucudaki konumlar Unicode karakteri sayar, JS dizgeleri UTF-16 birimi: metin karakter dizisine çevrilir.
   PDF'ten gelen satır sonları yalnız ekranda boşluğa döner; her karakter yerinde kaldığı için konumlar kaymaz. */
function toChars(text) {
  const chars = Array.from(text);
  let start = 0;
  for (let i = 0; i < chars.length; i++) {
    if (chars[i] !== '\n') continue;
    const next = chars.slice(i + 1, i + 12).join('');
    let last = i - 1;
    while (last > start && chars[last] === ' ') last--;
    const wrapped = i - start >= 45 && !/[.:;?!]/.test(chars[last]) && /^ *[\p{L}\p{N}("“'’%]/u.test(next)
      && !/^ *(madde\b|\d+[.)]|\(?[a-zçğıöşü\d]+\))/iu.test(next);
    if (wrapped) chars[i] = ' ';
    start = i + 1;
  }
  return chars;
}
async function loadDoc(id) {
  if (!texts.has(id)) { const d = await api('doc?id=' + encodeURIComponent(id)); d.chars = toChars(d.text); texts.set(id, d); }
  return texts.get(id);
}
async function showDoc(id, n, toEvidence) {
  const turn = ++opening;
  let d;
  try { d = await loadDoc(id); } catch (e) { if (turn === opening) $('src').textContent = 'Belge açılamadı: ' + e.message; return; }
  if (turn !== opening) return;
  openDoc = id;
  const here = sources.filter(s => s.doc_id === id), evidence = measure?.doc_id === id ? measure.evidence : [];
  drawTabs();
  $('title').textContent = d.title;
  const link = el('a', new URL(d.source).hostname.replace(/^www\./, ''));
  link.href = d.source; link.target = '_blank'; link.rel = 'noreferrer';
  $('src').replaceChildren(link, ['', num(d.chars.length) + ' karakter', ...(here.length ? [here.length + ' parça işaretli'] : [])].join(' · '));
  if (evidence.length) $('src').append(' · ', el('span', 'doğru kanıt', 'ev'));
  drawWhy(id);
  $('body').replaceChildren(marked(d.chars, here, evidence));
  drawMini(here);
  if (toEvidence) scrollToEl($('body').querySelector('.ev'), true);
  else if (n) focusSource(n, false);
  else $('page').scrollTop = 0;
}
let decisions = null;
async function drawWhy(id) {
  $('why').hidden = true;
  if (method !== 'C6') return;
  try { decisions ??= api('c6'); const c = (await decisions).find(x => x.doc_id === id);
    if (openDoc !== id || method !== 'C6') return;
    $('why').textContent = 'C6 bu belgede ' + c.method + ' ve ' + c.size + ' token seçti. Yöntem: ' + c.why_method + '. Boyut: ' + c.why_size + '.';
    $('why').hidden = false;
  } catch { decisions = null; }
}
function marked(chars, here, evidence) {
  const out = document.createDocumentFragment();
  const cuts = [...new Set([0, chars.length, ...[...here, ...evidence].flatMap(s => [s.start, s.end])])].sort((a, b) => a - b);
  const rank = s => { const i = cited.indexOf(s.n); return i < 0 ? 1000 + s.n : i; };
  for (let i = 0; i < cuts.length - 1; i++) {
    const a = cuts[i], b = cuts[i + 1], piece = chars.slice(a, b).join(''), inside = s => s.start <= a && s.end >= b;
    const cover = here.filter(inside).sort((x, y) => rank(x) - rank(y)), proof = evidence.some(inside);
    if (!cover.length && !proof) { out.append(piece); continue; }
    const m = el(cover.length ? 'mark' : 'span');
    if (cover.length) {
      m.dataset.n = cover.map(s => s.n).join(' ');
      if (colorOf(cover[0].n)) m.dataset.k = colorOf(cover[0].n);
      for (const s of cover) if (s.start === a) m.append(el('sup', s.n));
    }
    if (proof) m.classList.add('ev');
    m.append(piece);
    out.append(m);
  }
  return out;
}
function drawTabs() {
  const groups = new Map();
  for (const s of [...cited.map(n => sources[n - 1]), ...sources]) if (!groups.has(s.doc_id)) groups.set(s.doc_id, s);
  $('docs').replaceChildren(...(groups.size > 1 ? [...groups.values()].slice(0, 5).map(s => {
    const b = button(s.title, null, () => showDoc(s.doc_id, s.n));
    b.setAttribute('aria-pressed', s.doc_id === openDoc);
    return b;
  }) : []));
}
const marksOf = n => [...$('body').querySelectorAll('mark[data-n~="' + n + '"]')];
function drawMini(here) {
  const total = $('page').scrollHeight, base = $('page').getBoundingClientRect().top - $('page').scrollTop;
  const tick = (nodes, onclick) => {
    const top = nodes[0].getBoundingClientRect().top - base, bottom = nodes.at(-1).getBoundingClientRect().bottom - base, i = el('i');
    i.style.top = 100 * top / total + '%'; i.style.height = 100 * (bottom - top) / total + '%';
    i.onclick = onclick;
    return i;
  };
  const order = [...here].sort((a, b) => cited.includes(a.n) - cited.includes(b.n));  // kaynaklar üstte kalsın
  $('mini').replaceChildren(...order.map(s => {
    const i = tick(marksOf(s.n), () => focusSource(s.n));
    if (colorOf(s.n)) i.dataset.k = colorOf(s.n);
    return i;
  }), ...[...$('body').querySelectorAll('.ev')].map(e => { const i = tick([e], () => scrollToEl(e, true)); i.className = 'proof'; return i; }));
}
function scrollToEl(node, flash) {
  if (!node) return;
  const page = $('page');
  page.scrollTop += node.getBoundingClientRect().top - page.getBoundingClientRect().top - 90;
  if (!flash) return;
  node.classList.remove('flash'); void node.offsetWidth; node.classList.add('flash');
  if (innerWidth <= 900) page.scrollIntoView();
}
function focusSource(n, flash = true) {
  const s = sources[n - 1];
  if (!s) return;
  if (s.doc_id !== openDoc) return showDoc(s.doc_id, n);
  scrollToEl(marksOf(n)[0], flash);
}
let resizing;
addEventListener('resize', () => { clearTimeout(resizing); resizing = setTimeout(() => { if (!$('asking').hidden) drawMini(sources.filter(s => s.doc_id === openDoc)); }, 150); });

/* ---- sayfalar ---- */
function route() {
  const results = location.hash === '#sonuclar';
  $('asking').hidden = results; $('tools').hidden = results; $('results').hidden = !results;
  for (const a of document.querySelectorAll('.pages a')) a.toggleAttribute('aria-current', (a.hash === '#sonuclar') === results);
  if (results) drawResults();
}
function reset() {
  job = null; sources = []; cited = []; measure = null;
  $('result').hidden = true; $('result').className = '';
  drawExamples();
}
function openFromResults(id) {
  location.hash = '#soru';
  $('scope').value = ''; method = 'C6';
  drawMethods(); reset(); showDoc(id);
}

/* ---- açılış ---- */
$('ask').onsubmit = e => { e.preventDefault(); ask($('question').value); };
$('question').onkeydown = e => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); $('ask').requestSubmit(); } };
$('find').oninput = drawList;
$('scope').onchange = () => { reset(); showDoc($('scope').value || HOME); };
(async () => {
  catalog = await api('catalog');
  method = catalog.default;
  $('scope').append(new Option('Bütün belgeler (' + catalog.docs.length + ')', ''));
  for (const [key, label] of [['yapisal', 'Yönetmelik ve kanunlar'], ['duz', 'Düz metinler'], ['karma', 'Makaleler ve karışık']]) {
    const g = el('optgroup'); g.label = label;
    g.append(...catalog.docs.filter(d => d.category === key).sort((a, b) => a.title.localeCompare(b.title, 'tr')).map(d => new Option(d.title, d.id)));
    $('scope').append(g);
  }
  drawMethods(); drawExamples(); poll();
  showDoc(HOME);
  addEventListener('hashchange', route); route();
})();
