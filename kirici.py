"""Canlı kırma denemesi: tarayıcıda çalışan JavaScript.

Parola sunucuya gönderilmez; yazılan değer yalnızca sayfadaki betikte, bellekte tutulur.
Saldırı sırası gerçek araçlara benzer: önce yaygın parolalar ve değişkenleri, sonra
kelime kalıpları, en son küçük olasılık uzaylarından başlayarak kaba kuvvet.
Güç tahmini core.analyze ile aynı modeli kullanır (bkz. analizEt).
"""

KIRICI_JS = r"""
(() => {
"use strict";
const J = JSON.parse(document.getElementById("kirici-veri").textContent);
const $ = (id) => document.getElementById(id);
const giris = document.querySelector('input[name="parola"]');
const btn = $("kir"), dur = $("kir-dur"), panel = $("kirma");
if (!giris || !btn) return;

const SURE_MS = J.sure * 1000;
const NF = new Intl.NumberFormat(J.lang === "tr" ? "tr-TR" : "en-US");
const say = (n) => NF.format(Math.round(n));
const yaz = (sablon, deg) => sablon.replace(/\{(\w+)\}/g, (_, k) => (k in deg ? deg[k] : ""));

// ------------------------------------------------ core.analyze ile aynı model
const PUNCT = "!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~";
const kucult = (cs) => cs.map((c) => { const l = c.toLowerCase(); return Array.from(l).length === 1 ? l : c; });
const kod = (c) => c.codePointAt(0);

function kalipMaskesi(cs) {
  const n = cs.length, low = kucult(cs), mask = new Array(n).fill(false), flags = new Set();
  let run = 1;
  for (let i = 1; i < n; i++) {
    if (cs[i] === cs[i - 1]) { mask[i] = true; run++; if (run >= 3) flags.add("repeat"); }
    else run = 1;
  }
  let i = 0;
  while (i < n - 2) {
    const d = kod(low[i + 1]) - kod(low[i]);
    if (d === 1 || d === -1) {
      let j = i + 1;
      while (j < n - 1 && kod(low[j + 1]) - kod(low[j]) === d) j++;
      if (j - i + 1 >= 3) { flags.add("sequence"); for (let k = i + 1; k <= j; k++) mask[k] = true; }
      i = j;
    } else i++;
  }
  for (const row of J.keyboard) {
    const r = Array.from(row);
    for (const seq of [r, r.slice().reverse()]) {
      for (let s = 0; s < seq.length - 3; s++) {
        const ch = seq.slice(s, s + 4);
        for (let st = 0; st + 4 <= n; st++) {
          if (low[st] === ch[0] && low[st + 1] === ch[1] && low[st + 2] === ch[2] && low[st + 3] === ch[3]) {
            flags.add("keyboard");
            for (let k = st + 1; k < st + 4; k++) mask[k] = true;
          }
        }
      }
    }
  }
  return [mask, flags];
}

function havuz(cs) {
  let p = 0;
  if (cs.some((c) => c >= "a" && c <= "z")) p += 26;
  if (cs.some((c) => c >= "A" && c <= "Z")) p += 26;
  if (cs.some((c) => c >= "0" && c <= "9")) p += 10;
  if (cs.some((c) => PUNCT.includes(c) || c === " ")) p += 33;
  if (cs.some((c) => kod(c) > 127)) p += 30;
  return Math.max(p, 1);
}

function yaygin(cs) {
  const low = kucult(cs).join("");
  const base = low.replace(/(?:\p{Nd}|[^\p{L}\p{N}\p{M}]|_)+$/u, "");
  return J.common.includes(low) || (Array.from(base).length >= 3 && J.common.includes(base));
}

function analizEt(pw) {
  const cs = Array.from(pw), n = cs.length;
  const [mask, issues] = kalipMaskesi(cs);
  const ortak = yaygin(cs);
  const t = mask.filter(Boolean).length;
  let bits = (n - t) * Math.log2(havuz(cs)) + t;
  if (ortak) { bits = Math.min(bits, 10); issues.add("common"); }
  if (n < 12) issues.add("short");
  const sinif = [/\p{Ll}/u, /\p{Lu}/u, /\p{Nd}/u, /[^\p{L}\p{N}]/u].filter((re) => cs.some((c) => re.test(c))).length;
  if (n < 16 && sinif === 1) issues.add("single_class");
  bits = Math.min(bits, 1000);
  const score = bits < 28 ? 0 : bits < 36 ? 1 : bits < 60 ? 2 : bits < 80 ? 3 : 4;
  const sira = ["common", "short", "single_class", "repeat", "sequence", "keyboard"];
  return { bits, score, seconds: Math.pow(2, bits - 1) / 1e10, issues: sira.filter((s) => issues.has(s)) };
}

function sure(s) {
  const D = J.dur;
  if (!isFinite(s)) return D.forever;
  if (s < 1) return D.instant;
  if (s < 60) return yaz(D.seconds, { n: Math.floor(s) });
  if (s < 3600) return yaz(D.minutes, { n: Math.floor(s / 60) });
  if (s < 86400) return yaz(D.hours, { n: Math.floor(s / 3600) });
  const y = s / 31557600;
  if (y < 1) return yaz(D.days, { n: Math.floor(s / 86400) });
  if (y < 1e3) return yaz(D.years, { n: Math.floor(y) });
  if (y < 1e6) return yaz(D.kyears, { n: Math.floor(y / 1e3) });
  if (y < 1e9) return yaz(D.myears, { n: Math.floor(y / 1e6) });
  return D.forever;
}

// ------------------------------------------------------------ saldırı aşamaları
const EKLER = ["", "!", "1", "12", "123", "1234", "12345", "123!", "!!", "?", ".", "*"];
for (let i = 0; i < 100; i++) EKLER.push(String(i), String(i).padStart(2, "0") + "!");
for (let y = 1950; y <= 2035; y++) EKLER.push(String(y), y + "!");
const LEET = [
  { a: "@", e: "3", i: "1", o: "0", s: "$" },
  { a: "4", e: "3", i: "!", o: "0", s: "5" },
];
const buyukIlk = (w) => (w ? w[0].toUpperCase() + w.slice(1) : w);
const leet = (w, m) => w.replace(/[aeios]/g, (c) => m[c]);

function* bicimler(w) {
  const set = new Set([w, buyukIlk(w), w.toUpperCase(), leet(w, LEET[0]), leet(w, LEET[1]), buyukIlk(leet(w, LEET[0]))]);
  yield* set;
}
function* yayginAsama() {
  for (const w of J.common) for (const b of bicimler(w)) for (const e of EKLER) yield b + e;
}
function* kelimeAsama() {
  for (const w of J.words) for (const b of bicimler(w)) for (const e of EKLER) yield b + e;
  const ayr = ["", "-", "_", "."], son = ["", "1", "123", "!"];
  for (const a of J.words) for (const b of J.words) for (const s of ayr) for (const e of son) {
    yield a + s + b + e;
    yield buyukIlk(a) + s + buyukIlk(b) + e;
  }
}

const rng = (a, z) => Array.from({ length: z.charCodeAt(0) - a.charCodeAt(0) + 1 }, (_, i) => String.fromCharCode(a.charCodeAt(0) + i)).join("");
const KUMELER = {
  d: rng("0", "9"), l: rng("a", "z"),
  ld: rng("a", "z") + rng("0", "9"),
  a: rng("a", "z") + rng("A", "Z"),
  an: rng("a", "z") + rng("A", "Z") + rng("0", "9"),
  all: rng(" ", "~"),
};
const SINIR = { d: 12, l: 8, ld: 7, a: 6, an: 6, all: 5 };
const MASKELER = [];
for (const [k, maxL] of Object.entries(SINIR))
  for (let L = 1; L <= maxL; L++) MASKELER.push({ k, L, boyut: Math.pow(KUMELER[k].length, L) });
MASKELER.sort((x, y) => x.boyut - y.boyut);

// ------------------------------------------------------------------ motor
let calisiyor = false, durdur = false;

function goster(alan, metin) { $(alan).textContent = metin; }

function baslat() {
  const pw = giris.value;
  panel.hidden = false;
  $("k-sonuc").className = "k-sonuc";
  goster("k-sonuc", "");
  if (!pw) { goster("k-sonuc", J.t.empty); return; }

  const hedef = Array.from(pw).map(kod), hedefStr = pw;
  let deneme = 0, bulundu = null;
  const t0 = performance.now();
  const asamalar = [
    { ad: J.t.phase_common, gen: yayginAsama() },
    { ad: J.t.phase_words, gen: kelimeAsama() },
    ...MASKELER.map((m) => ({ ad: yaz(J.t.phase_brute, { len: m.L, set: J.sets[m.k] }), mask: m })),
  ];
  let ai = 0, aday = "", od = null;

  calisiyor = true; durdur = false;
  btn.disabled = true; dur.hidden = false;

  function dilim() {
    const bitis = performance.now() + 40;
    outer:
    while (ai < asamalar.length) {
      const A = asamalar[ai];
      if (A.gen) {
        for (let k = 0; k < 4096; k++) {
          const r = A.gen.next();
          if (r.done) { ai++; continue outer; }
          deneme++;
          if (r.value === hedefStr) { bulundu = A.ad; break outer; }
          aday = r.value;
        }
      } else {
        if (!od) {
          const cs = Array.from(KUMELER[A.mask.k]).map(kod);
          od = { cs, n: cs.length, L: A.mask.L, idx: new Int32Array(A.mask.L) };
        }
        const { cs, n, L, idx } = od, ayni = L === hedef.length;
        for (let k = 0; k < 262144; k++) {
          deneme++;
          if (ayni) {
            let j = 0;
            while (j < L && cs[idx[j]] === hedef[j]) j++;
            if (j === L) { bulundu = A.ad; break outer; }
          }
          let p = L - 1;
          while (p >= 0) { if (++idx[p] < n) break; idx[p] = 0; p--; }
          if (p < 0) { od = null; ai++; continue outer; }
        }
        aday = String.fromCodePoint(...Array.from(idx, (x) => cs[x]));
      }
      if (performance.now() >= bitis) break;
    }
    const gecen = (performance.now() - t0) / 1000;
    goster("k-deneme", yaz(J.t.tries, { n: say(deneme) }));
    goster("k-hiz", yaz(J.t.rate, { n: say(deneme / Math.max(gecen, 0.001)) }));
    goster("k-faz", ai < asamalar.length ? asamalar[ai].ad : "");
    $("k-ilerleme").style.width = Math.min(100, (gecen * 1000 / SURE_MS) * 100) + "%";

    if (bulundu) return bitir(true, gecen, deneme, bulundu, pw);
    if (durdur || gecen * 1000 >= SURE_MS || ai >= asamalar.length) return bitir(false, gecen, deneme, null, pw);
    goster("k-aday", aday);
    setTimeout(dilim, 0);
  }
  setTimeout(dilim, 0);
}

function bitir(kirildi, gecen, deneme, yontem, pw) {
  calisiyor = false;
  btn.disabled = false; dur.hidden = true;
  goster("k-aday", "••••••");
  const s = $("k-sonuc");
  s.textContent = "";
  const satir = (metin, sinif) => { const d = document.createElement("div"); d.textContent = metin; if (sinif) d.className = sinif; s.appendChild(d); };
  const a = analizEt(pw);
  const sn = new Intl.NumberFormat(J.lang === "tr" ? "tr-TR" : "en-US",
    { minimumFractionDigits: gecen < 10 ? 2 : 1, maximumFractionDigits: gecen < 10 ? 2 : 1 }).format(gecen);
  const modelSkor = a.score;
  if (kirildi) a.score = 0;          // saniyeler içinde kırılan parola, model ne derse desin çok zayıftır
  if (kirildi) {
    s.className = "k-sonuc k-kirildi";
    $("k-ilerleme").style.width = "100%";
    satir(yaz(J.t.found, { sec: sn, n: say(deneme) }), "k-buyuk");
    satir(yaz(J.t.found_how, { phase: yontem }));
    satir(J.t.found_adv, "k-oneri");
  } else {
    const hiz = deneme / Math.max(gecen, 0.001);
    const uzay = Math.pow(havuz(Array.from(pw)), Array.from(pw).length);
    s.className = "k-sonuc " + (a.score >= 3 ? "k-guclu" : "k-orta");
    satir(yaz(J.t.notfound, { sec: sn, n: say(deneme) }), "k-buyuk");
    satir(yaz(J.t.here, { time: sure(uzay / hiz / 2) }));
    satir(yaz(J.t.gpu, { time: sure(a.seconds) }));
  }
  const g = document.createElement("div");
  g.className = "k-guc";
  const m = document.createElement("span");
  m.className = "olcer s" + a.score;
  for (let i = 0; i < 5; i++) m.appendChild(document.createElement("i"));
  g.appendChild(m);
  g.appendChild(document.createTextNode(yaz(J.t.strength, { label: J.s[a.score] })));
  s.appendChild(g);
  if (kirildi && modelSkor > 0) satir(yaz(J.t.model_said, { label: J.s[modelSkor] }), "k-detay");
  if (a.issues.length) satir(a.issues.map((i) => J.issues[i]).join(", "), "k-detay");
  satir(J.t.next, "k-detay");
}

btn.addEventListener("click", () => { if (!calisiyor) baslat(); });
dur.addEventListener("click", () => { durdur = true; });
})();
"""
