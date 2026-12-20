'use strict';
/* Sonuçlar sayfası: docs/final altındaki tablolar ve C6 kararları. Hiçbir sayı burada elle yazılmaz. */
const METRICS = { recall_at_k: 'Recall', coverage_at_k: 'kapsama', precision_at_k: 'kesinlik', mrr_at_10: 'MRR@10', ndcg_at_10: 'nDCG@10',
  boundary_fragmentation: 'kanıtın bölündüğü parça sayısı', judge_correctness: 'doğruluk', judge_completeness: 'tamlık', judge_faithfulness: 'bağlılık' };
const CATEGORIES = { yapisal: 'Yönetmelik ve kanunlar', duz: 'Düz metinler', karma: 'Makaleler ve karışık' };
const COLUMNS = [['Recall@20', 'recall_at_k', 3], ['MRR@10', 'mrr_at_10', 3], ['nDCG@10', 'ndcg_at_10', 3], ['Bağlam token', 'mean_context_tokens', 0],
  ['Doğruluk', 'mean_judge_correctness', 2], ['Tamlık', 'mean_judge_completeness', 2], ['Bağlılık', 'mean_judge_faithfulness', 2],
  ['Doğru kaçınma', 'correct_abstention_rate', '%'], ['Yanlış kaçınma', 'false_abstention_rate', '%']];
const cell = (v, d) => v == null ? '–' : d === '%' ? '%' + num(100 * v, 1) : num(v, d);
const nameOf = id => catalog.methods.find(m => m.id === id).name;
let drawn = false;

async function drawResults() {
  if (drawn) return;
  drawn = true;
  const box = $('results');
  box.replaceChildren(el('p', 'Yükleniyor…', 'meta'));
  let r;
  try { r = await api('results'); } catch (e) { drawn = false; box.replaceChildren(el('p', 'Sonuçlar açılamadı: ' + e.message)); return; }
  const s = r.summary[0];
  box.replaceChildren(
    el('h1', 'Nihai sonuçlar'),
    el('p', '12 test belgesi, ' + num(s.questions) + ' soru: ' + num(s.answerable_questions) + ' cevaplı, ' + num(s.unanswerable_questions)
      + ' cevapsız. Ayarlar doğrulama kümesinde seçildi, test kümesinde değiştirilmedi.', 'lead'),
    charts(r), verdict(r), mainTable(r), ablations(r), c6Section());
}

/* Nokta ortalama, çizgi %95 güven aralığı. Yöntemler arasında renk farkı yok: adlarını satır etiketi taşır. */
function charts(r) {
  const box = el('div', null, 'charts');
  for (const [metric, title, lo, hi, step, d] of [
    ['recall_at_k', 'Modele ulaşan kanıt: Recall@20', 0.8, 1, 0.05, 2],
    ['judge_correctness', 'Yanıtın doğruluğu: hakem puanı, 0–2', 1, 2, 0.25, 2]])
    box.append(chart(r.bootstrap.filter(x => x.metric === metric), title, lo, hi, step, d));
  return box;
}
function chart(rows, title, lo, hi, step, d) {
  const NS = 'http://www.w3.org/2000/svg', W = 520, L = 36, R = 14, H = 34, TOP = 8;
  const svg = (tag, attrs, text) => { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (text != null) e.textContent = text; return e; };
  const x = v => L + (v - lo) / (hi - lo) * (W - L - R), bottom = TOP + rows.length * H;
  const root = svg('svg', { viewBox: `0 0 ${W} ${bottom + 26}`, role: 'img', 'aria-label': title + '. Değerler alttaki tabloda.' });
  for (let i = 0; lo + i * step <= hi + 1e-9; i++) {
    const v = lo + i * step;
    root.append(svg('line', { x1: x(v), x2: x(v), y1: TOP, y2: bottom, class: 'grid' }), svg('text', { x: x(v), y: bottom + 18, 'text-anchor': 'middle' }, num(v, d)));
  }
  const tip = el('p', 'Nokta ortalama, çizgi %95 güven aralığı. Bir satırın üstüne gel.', 'meta');
  const rest = tip.textContent;
  rows.forEach((q, i) => {
    const y = TOP + i * H + H / 2, g = svg('g', { class: 'r', tabindex: 0 });
    const line = nameOf(q.method) + ' (' + q.method + '): ' + num(q.mean, 3) + ', aralık ' + num(q.ci_low, 3) + '–' + num(q.ci_high, 3);
    g.setAttribute('aria-label', line);
    g.append(svg('rect', { x: 0, y: y - H / 2 + 3, width: W, height: H - 6, class: 'hit' }),
      svg('text', { x: 4, y: y + 4.5, class: 'who' }, q.method),
      svg('line', { x1: x(q.ci_low), x2: x(q.ci_high), y1: y, y2: y, class: 'ci' }),
      svg('circle', { cx: x(q.mean), cy: y, r: 5, class: 'dot' }));
    g.onmouseenter = g.onfocus = () => { tip.textContent = line; };
    g.onmouseleave = g.onblur = () => { tip.textContent = rest; };
    root.append(g);
  });
  const fig = el('figure');
  fig.append(el('figcaption', title), root, tip);
  return fig;
}
function verdict(r) {
  const found = r.significant.map(p => p.method_a + ' ile ' + p.method_b + ' arasında ' + (METRICS[p.metric] || p.metric) + ' (fark ' + num(p.mean_difference, 2) + ', p = ' + num(p.p_holm, 3) + ')');
  return el('p', r.pairs + ' yöntem çifti karşılaştırıldı. Çoklu test düzeltmesinden sonra ' + (found.length
    ? 'anlamlı kalan ' + (found.length === 1 ? 'tek fark: ' : 'farklar: ') + found.join('; ') + '. Diğer farklar bu kadar az belgeyle rastlantıdan ayrılamıyor.'
    : 'anlamlı fark kalmadı.'), 'lead');
}
function section(title, ...rest) { const s = el('section'); s.append(el('h2', title), ...rest); return s; }
function scroll(t) { const w = el('div', null, 'wide'); w.append(t); return w; }

function mainTable(r) {
  const head = ['Yöntem', ...COLUMNS.map(c => c[0])], place = el('div'), tabs = el('div', null, 'methods');
  const line = q => { const tr = row([q.method + ' ', ...COLUMNS.map(([, key, d]) => cell(q[key], d))]); tr.firstChild.append(el('small', nameOf(q.method))); return tr; };
  const grouped = (rows, key, names) => Object.keys(names).flatMap(g => {
    const own = rows.filter(q => q[key] === g), title = el('tr', null, 'group'), td = el('td', names[g] + ', ' + num(own[0].questions) + ' soru');
    td.colSpan = head.length; title.append(td);
    return [title, ...own.map(line)];
  });
  const views = { 'Hepsi': () => r.summary.map(line), 'Belge türü': () => grouped(r.by_category, 'category', CATEGORIES),
    'Soru türü': () => grouped(r.by_question_type, 'question_type', TYPES) };
  const pick = name => {
    tabs.replaceChildren(...Object.keys(views).map(v => { const b = button(v, null, () => pick(v)); b.setAttribute('aria-pressed', v === name); return b; }));
    place.replaceChildren(scroll(table(head, views[name]())));
  };
  pick('Hepsi');
  return section('Yöntemler', tabs, place,
    el('p', 'Doğruluk, tamlık ve bağlılık Qwen3-8B hakeminin 0–2 arası puanı; insan puanı değil. Kaçınma, “Belgede bu bilgi yok” deme oranı.', 'meta'));
}
function ablations(r) {
  const [head, ...rows] = r.ablations;
  const tr = x => x.replace(/(\d)\.(\d)/g, '$1,$2');
  return section('C6’nın parçaları tek tek kapatılınca', scroll(table(head, rows.map(x => row(x.map(tr))))),
    el('p', 'Recall farkı, parça kapalıyken eksi tam C6. Bu koşularda yalnız erişim ölçüldü, yanıt üretilmedi.', 'meta'));
}
function c6Section() {
  const place = el('div'); place.append(el('p', 'Kararlar okunuyor…', 'meta'));
  (decisions ??= api('c6')).then(list => {
    const count = key => Object.entries(Object.groupBy(list, x => x[key])).sort((a, b) => b[1].length - a[1].length).map(([k, v]) => [k, v.length]);
    const rows = list.map(c => {
      const tr = row([null, CATEGORIES[c.category], c.method, c.size, c.why_method, c.why_size]);
      tr.firstChild.append(button(c.title, 'link', () => openFromResults(c.doc_id)));
      return tr;
    });
    place.replaceChildren(
      el('p', list.length + ' belgede yöntem: ' + count('method').map(([k, n]) => k + ' ' + n + ' kez').join(', ') + '. Boyut: ' + count('size').map(([k, n]) => k + ' token ' + n + ' kez').join(', ') + '.', 'lead'),
      scroll(table(['Belge', 'Tür', 'Yöntem', 'Token', 'Yöntem nedeni', 'Boyut nedeni'], rows)));
  }).catch(e => { decisions = null; place.replaceChildren(el('p', 'Kararlar okunamadı: ' + e.message)); });
  return section('C6 hangi belgede ne seçti', place);
}
