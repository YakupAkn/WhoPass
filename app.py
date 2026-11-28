"""WhoPass web arayüzü (yalnızca yerel: 127.0.0.1)."""
import argparse
import logging
import re
import secrets
import time
import webbrowser
from collections import OrderedDict, deque
from datetime import timedelta
from pathlib import Path

import requests
from markupsafe import escape
from flask import Flask, Response, abort, g, redirect, render_template_string, request, session
from werkzeug.serving import make_server

import core
import kirici
import i18n
from core import WhoPassError

ROOT = Path.cwd()          # taranacak proje klasörü (--dir ile değişir)
IZINLI_HOSTLAR = {"127.0.0.1", "localhost"}
MODLAR = ("tek", "yukle", "yerel", "git", "uret")
MAX_DOSYA = 10
ISTEK_LIMITI = 60          # dakikada en fazla POST

app = Flask(__name__)
app.config.update(
    SECRET_KEY=secrets.token_bytes(32),      # her çalıştırmada yenilenir
    MAX_CONTENT_LENGTH=1024 * 1024,          # toplam yükleme sınırı: 1 MB
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Strict",
    SESSION_COOKIE_NAME="whopass",
    PERMANENT_SESSION_LIFETIME=timedelta(hours=4),
    ACCESS_TOKENS={},                        # tek kullanımlık giriş belirteçleri: belirteç -> son geçerlilik
)
TOKEN_OMRU = 300           # giriş bağlantısı 5 dakika geçerli
_son_istekler: deque = deque()

# Son raporlar (parola içermez), dışa aktarma için bellekte tutulur
_RAPORLAR: "OrderedDict[str, dict]" = OrderedDict()


def lang() -> str:
    return session.get("lang", "tr")


# ---------------------------------------------------------------- güvenlik
def _esit(a: str, b: str) -> bool:
    # compare_digest ASCII dışı str'de TypeError verir; bayt olarak karşılaştır
    return secrets.compare_digest(a.encode("utf-8"), b.encode("utf-8"))


def _belirteci_kullan(k: str) -> bool:
    """Belirteç geçerliyse tüketir (tek kullanımlık). Süresi dolanlar silinir."""
    simdi = time.monotonic()
    tokens = app.config["ACCESS_TOKENS"]
    for tok, son in list(tokens.items()):
        if son < simdi:
            tokens.pop(tok, None)
        elif _esit(k, tok):
            tokens.pop(tok, None)
            return True
    return False


def yeni_giris_adresi(server) -> str:
    """Çalışan sunucu için yeni, tek kullanımlık giriş bağlantısı üretir."""
    token = secrets.token_urlsafe(24)
    app.config["ACCESS_TOKENS"][token] = time.monotonic() + TOKEN_OMRU
    return f"http://127.0.0.1:{server.server_port}/?k={token}"


def _hiz_uygun() -> bool:
    simdi = time.monotonic()
    while _son_istekler and simdi - _son_istekler[0] > 60:
        _son_istekler.popleft()
    if len(_son_istekler) >= ISTEK_LIMITI:
        return False
    _son_istekler.append(simdi)
    return True


@app.before_request
def guvenlik_kontrolleri():
    g.nonce = secrets.token_urlsafe(16)
    L = lang()
    # DNS rebinding koruması: yalnızca yerel host adlarını kabul et
    host = request.host.rsplit(":", 1)[0].strip("[]")
    if host not in IZINLI_HOSTLAR:
        return i18n.t(L, "rej_host", host=escape(host)), 400

    # Başlatma belirteci: yalnızca WhoPass'ın açtığı bağlantıyla giriş yapılabilir.
    # Aynı bilgisayardaki başka kullanıcı/program bu porta bağlanıp kullanamaz.
    if not session.get("auth"):
        k = request.args.get("k", "")
        if request.method == "GET" and request.path == "/" and k and _belirteci_kullan(k):
            session.clear()
            session.permanent = True
            session["auth"] = True
            return redirect("/")            # belirteç adres çubuğunda kalmasın
        return i18n.t(L, "rej_auth"), 403

    if request.method == "POST":
        origin = request.headers.get("Origin")
        if origin and origin.split("://", 1)[-1] != request.host:
            return i18n.t(L, "rej_origin", origin=escape(origin), host=escape(request.host)), 403
        reopen = f'<a href="/">{i18n.t(L, "rej_reopen")}</a>'
        if "csrf" not in session:
            return f'{i18n.t(L, "rej_cookie")} {reopen}', 403
        sent = request.form.get("csrf", "")
        if not sent or not _esit(sent, session["csrf"]):
            return f'{i18n.t(L, "rej_token")} {reopen}', 403
        if not _hiz_uygun():
            return i18n.t(L, "rej_rate"), 429


@app.after_request
def guvenlik_basliklari(resp):
    nonce = getattr(g, "nonce", "")
    resp.headers["Content-Security-Policy"] = (
        "default-src 'none'; "
        f"style-src 'nonce-{nonce}'; script-src 'nonce-{nonce}'; "
        "form-action 'self'; base-uri 'none'; frame-ancestors 'none'"
    )
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    # no-referrer olursa tarayıcılar form gönderirken "Origin: null" yollar
    resp.headers["Referrer-Policy"] = "same-origin"
    resp.headers["Cache-Control"] = "no-store"
    resp.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    resp.headers["Cross-Origin-Opener-Policy"] = "same-origin"
    resp.headers["Cross-Origin-Resource-Policy"] = "same-origin"
    resp.headers["Server"] = "WhoPass"      # sürüm bilgisi sızdırma
    return resp


@app.errorhandler(413)
def cok_buyuk(_):
    return i18n.t(lang(), "rej_big"), 413


@app.errorhandler(400)
@app.errorhandler(403)
def reddedildi(_):
    return i18n.t(lang(), "rej_generic"), 403


# ------------------------------------------------------------------- arayüz
HTML = """<!doctype html>
<html lang="{{ lang }}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>WhoPass</title>
<style nonce="{{ nonce }}">
  :root{
    --bg:#eef1f5; --panel:#ffffff; --ink:#15202b; --mute:#5b6876; --line:#d8dee6;
    --accent:#1d4ed8; --accent-ink:#ffffff;
    --ok:#0b6b4f; --ok-bg:#dff3ea; --bad:#a4161a; --bad-bg:#fde4e2;
    --warn:#8a5300; --warn-bg:#fdf0d5; --skip:#5b6876; --skip-bg:#e7ebf0;
  }
  @media (prefers-color-scheme: dark){
    :root{
      --bg:#0e141b; --panel:#161e28; --ink:#e7edf3; --mute:#97a4b2; --line:#26323f;
      --accent:#6b9bff; --accent-ink:#0b1220;
      --ok:#6fe0b4; --ok-bg:#12372b; --bad:#ff9a96; --bad-bg:#43191a;
      --warn:#f5b455; --warn-bg:#3d2d10; --skip:#97a4b2; --skip-bg:#202b37;
    }
  }
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--ink);
       font:16px/1.5 system-ui,"Segoe UI",Roboto,sans-serif}
  main{max-width:680px;margin:0 auto;padding:40px 20px 64px}
  header{display:flex;justify-content:space-between;align-items:baseline}
  h1{font-size:2.1rem;letter-spacing:-.02em;margin:0 0 4px}
  .dil a{color:var(--mute);text-decoration:none;font-weight:700;font-size:.85rem;padding:2px 6px;border-radius:5px}
  .dil a.act{background:var(--panel);color:var(--ink);box-shadow:0 0 0 1px var(--line)}
  .lead{color:var(--mute);margin:0 0 24px}
  .panel{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:20px}

  .mod{position:absolute;opacity:0;pointer-events:none}
  .seg{display:flex;flex-wrap:wrap;gap:4px;background:var(--bg);padding:4px;border-radius:10px;margin-bottom:18px}
  .seg label{flex:1 1 auto;text-align:center;padding:8px 10px;border-radius:7px;cursor:pointer;
             color:var(--mute);font-size:.88rem;font-weight:600;white-space:nowrap}
  #m-tek:checked ~ .seg label[for=m-tek], #m-yukle:checked ~ .seg label[for=m-yukle],
  #m-yerel:checked ~ .seg label[for=m-yerel], #m-git:checked ~ .seg label[for=m-git],
  #m-uret:checked ~ .seg label[for=m-uret]{background:var(--panel);color:var(--ink);box-shadow:0 0 0 1px var(--line)}
  .mod:focus-visible ~ .seg{outline:2px solid var(--accent);outline-offset:2px}

  .alan{display:none;margin-bottom:16px}
  #m-tek:checked ~ .a-tek, #m-yukle:checked ~ .a-yukle, #m-yerel:checked ~ .a-yerel,
  #m-git:checked ~ .a-git, #m-uret:checked ~ .a-uret{display:block}
  .alan p{margin:0 0 10px;color:var(--mute);font-size:.92rem}
  .satir{display:flex;gap:8px}
  input[type=password],input[type=number],select{width:100%;padding:11px 12px;font:inherit;color:var(--ink);
        background:var(--bg);border:1px solid var(--line);border-radius:8px}
  input[type=file]{width:100%;color:var(--mute);font-size:.92rem;cursor:pointer;padding:8px;
        background:var(--bg);border:1px solid var(--line);border-radius:8px}
  input[type=file]::file-selector-button{margin-right:12px;padding:8px 14px;font:inherit;font-weight:700;
        color:var(--accent-ink);background:var(--accent);border:0;border-radius:6px;cursor:pointer}
  input[type=file]::file-selector-button:hover{filter:brightness(1.08)}
  input:focus-visible,select:focus-visible,button:focus-visible,a:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
  .secenek{display:none;gap:8px;align-items:center;color:var(--mute);font-size:.9rem;margin-bottom:16px}
  #m-yukle:checked ~ .secenek, #m-yerel:checked ~ .secenek, #m-git:checked ~ .secenek{display:flex}
  button{width:100%;padding:12px;font:inherit;font-weight:700;border:0;border-radius:8px;
         background:var(--accent);color:var(--accent-ink);cursor:pointer}
  button:hover{filter:brightness(1.08)}
  .btn-uret{display:none}
  #m-uret:checked ~ .btn-uret{display:block}
  #m-uret:checked ~ .btn-kontrol{display:none}

  .hata{margin-top:16px;padding:12px 14px;border-radius:8px;background:var(--bad-bg);color:var(--bad);font-weight:600}
  .ozet{margin:28px 0 10px;font-weight:700}
  .liste{list-style:none;margin:0;padding:0;background:var(--panel);border:1px solid var(--line);border-radius:14px;overflow:hidden}
  .liste li{padding:12px 16px;border-top:1px solid var(--line)}
  .liste li:first-child{border-top:0}
  .ust{display:flex;justify-content:space-between;gap:12px;align-items:center}
  .ad{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.88rem;overflow-wrap:anywhere}
  .ad small{display:block;color:var(--mute);font-family:system-ui,sans-serif;font-size:.78rem}
  .rozet{flex:none;padding:3px 10px;border-radius:999px;font-size:.82rem;font-weight:700}
  .ok{background:var(--ok-bg);color:var(--ok)}
  .leaked{background:var(--bad-bg);color:var(--bad)}
  .weak,.reused{background:var(--warn-bg);color:var(--warn)}
  .skipped{background:var(--skip-bg);color:var(--skip)}
  .detay{margin-top:6px;color:var(--mute);font-size:.84rem}
  .oneri{margin-top:6px;font-size:.86rem;font-weight:600}
  .olcer{display:inline-flex;gap:2px;vertical-align:middle;margin-right:6px}
  .olcer i{width:14px;height:5px;border-radius:2px;background:var(--line)}
  .olcer.s0 i:nth-child(-n+1), .olcer.s1 i:nth-child(-n+2){background:var(--bad)}
  .olcer.s2 i:nth-child(-n+3){background:var(--warn)}
  .olcer.s3 i:nth-child(-n+4), .olcer.s4 i:nth-child(-n+5){background:var(--ok)}

  .kutu{margin-top:20px;background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:16px 18px}
  .kutu h2{font-size:1rem;margin:0 0 8px}
  .kutu ul{margin:0 0 8px;padding-left:18px;font-size:.9rem}
  .uretim{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:1.05rem;padding:12px;margin:8px 0;
          background:var(--bg);border-radius:8px;overflow-wrap:anywhere;user-select:all}
  .indir{margin-top:12px;display:flex;gap:16px;font-size:.9rem}
  .indir a{color:var(--accent);font-weight:700}
  .not{margin-top:28px;color:var(--mute);font-size:.85rem}

  .btn-ikincil{margin-top:10px;background:transparent;color:var(--accent);box-shadow:inset 0 0 0 1.5px var(--accent)}
  .btn-ikincil:disabled{opacity:.5;cursor:default;filter:none}
  .kirma{margin-top:12px;padding:14px 16px;border:1px solid var(--line);border-radius:10px;background:var(--bg)}
  .kirma[hidden]{display:none}
  .k-ust{display:flex;justify-content:space-between;align-items:center;gap:12px}
  .k-dur{width:auto;padding:4px 12px;font-size:.85rem;background:var(--bad-bg);color:var(--bad)}
  .k-dur[hidden]{display:none}
  .k-bar{height:6px;background:var(--line);border-radius:99px;overflow:hidden;margin:10px 0 8px}
  .k-bar i{display:block;height:100%;width:0;background:var(--accent);transition:width .1s linear}
  .k-say{display:flex;justify-content:space-between;font-variant-numeric:tabular-nums;font-weight:700;font-size:.95rem}
  .k-say span+span{color:var(--mute);font-weight:600}
  .k-faz{color:var(--mute);font-size:.85rem;margin-top:2px;min-height:1.3em}
  .k-tahmin{margin-top:6px;font-size:.85rem;color:var(--mute)}
  .k-tahmin code{font-family:ui-monospace,Menlo,Consolas,monospace;color:var(--ink);background:var(--panel);
        padding:1px 6px;border-radius:4px;overflow-wrap:anywhere}
  .k-sonuc:empty{display:none}
  .k-sonuc{margin-top:12px;padding:12px 14px;border-radius:8px;background:var(--panel);font-size:.92rem}
  .k-sonuc div+div{margin-top:4px}
  .k-kirildi{background:var(--bad-bg);color:var(--bad)}
  .k-orta{background:var(--warn-bg);color:var(--warn)}
  .k-guclu{background:var(--ok-bg);color:var(--ok)}
  .k-buyuk{font-weight:800;font-size:1rem}
  .k-oneri{font-weight:700}
  .k-guc{margin-top:8px!important;font-weight:700}
  .k-detay{font-size:.84rem;opacity:.85}
  .k-not{margin:10px 0 0;color:var(--mute);font-size:.8rem}
</style>
</head>
<body>
<main>
  <header>
    <h1>WhoPass</h1>
    <nav class="dil">
      <a href="/?lang=tr" class="{{ 'act' if lang == 'tr' }}">TR</a>
      <a href="/?lang=en" class="{{ 'act' if lang == 'en' }}">EN</a>
    </nav>
  </header>
  <p class="lead">{{ t('tagline') }}</p>

  <form class="panel" method="post" enctype="multipart/form-data" autocomplete="off">
    <input type="hidden" name="csrf" value="{{ csrf }}">

    {% for m in modlar %}
    <input class="mod" type="radio" name="mod" id="m-{{ m }}" value="{{ m }}" {{ 'checked' if mod == m }}>
    {% endfor %}

    <div class="seg">
      <label for="m-tek">{{ t('tab_single') }}</label>
      <label for="m-yukle">{{ t('tab_upload') }}</label>
      <label for="m-yerel">{{ t('tab_local') }}</label>
      <label for="m-git">{{ t('tab_git') }}</label>
      <label for="m-uret">{{ t('tab_gen') }}</label>
    </div>

    <div class="alan a-tek">
      <input type="password" name="parola" maxlength="256" placeholder="{{ t('ph_password') }}"
             autocomplete="new-password" aria-label="{{ t('ph_password') }}">
      <button type="button" id="kir" class="btn-ikincil">{{ t('crack_btn') }}</button>
      <div id="kirma" class="kirma" hidden aria-live="polite">
        <div class="k-ust"><strong>{{ t('crack_title') }}</strong>
          <button type="button" id="kir-dur" class="k-dur" hidden>{{ t('crack_stop') }}</button></div>
        <div class="k-bar"><i id="k-ilerleme"></i></div>
        <div class="k-say"><span id="k-deneme"></span><span id="k-hiz"></span></div>
        <div class="k-faz" id="k-faz"></div>
        <div class="k-tahmin">{{ t('crack_trying') }} <code id="k-aday"></code></div>
        <div class="k-sonuc" id="k-sonuc"></div>
        <p class="k-not">{{ t('crack_local') }}</p>
      </div>
    </div>
    <div class="alan a-yukle">
      <p>{{ t('hint_upload') }}</p>
      <input type="file" name="env" multiple aria-label=".env">
    </div>
    <div class="alan a-yerel"><p>{{ t('hint_local', path=proje) }}</p></div>
    <div class="alan a-git"><p>{{ t('hint_git', path=proje) }}</p></div>
    <div class="alan a-uret">
      <div class="satir">
        <select name="tur" aria-label="{{ t('tab_gen') }}">
          <option value="random" {{ 'selected' if tur == 'random' }}>{{ t('gen_random') }}</option>
          <option value="phrase" {{ 'selected' if tur == 'phrase' }}>{{ t('gen_phrase') }}</option>
        </select>
        <input type="number" name="uzunluk" min="4" max="64" value="{{ uzunluk }}"
               placeholder="{{ t('gen_length_ph') }}" aria-label="{{ t('gen_length_ph') }}">
      </div>
      <p>{{ t('hint_gen') }}</p>
    </div>

    <label class="secenek">
      <input type="checkbox" name="atla" value="1" {{ 'checked' if atla }}>
      {{ t('opt_skip') }}
    </label>
    <button class="btn-kontrol" type="submit">{{ t('btn_check') }}</button>
    <button class="btn-uret" type="submit">{{ t('btn_generate') }}</button>
  </form>

  {% if hata %}<div class="hata" role="alert">{{ hata }}</div>{% endif %}

  {% if uretilen %}
  <div class="kutu">
    <h2>{{ t('gen_title') }}</h2>
    <div class="uretim">{{ uretilen.password }}</div>
    <div class="detay">
      <span class="olcer s{{ uretilen.score }}" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></span>
      {{ t('s' ~ uretilen.score) }} · {{ t('gen_bits', bits=uretilen.bits) }} ·
      {{ t('crack', time=sure(uretilen.seconds)) }}
    </div>
    <div class="detay">
      <span class="rozet {{ 'leaked' if uretilen.count else 'ok' }}">
        {% if uretilen.count %}{{ t('b_leaked', n=sayi(uretilen.count)) }}{% else %}{{ t('b_ok') }}{% endif %}
      </span>
    </div>
    <div class="detay">{{ t('gen_note') }}</div>
  </div>
  {% endif %}

  {% if rapor %}
    <div class="ozet">{{ ozet }}</div>
    <ul class="liste">
    {% for r in rapor.rows %}
      <li>
        <div class="ust">
          <span class="ad">{{ r.key }}{% if r.source %}<small>{{ r.source }}</small>{% endif %}</span>
          <span class="rozet {{ r.status }}">
            {% if r.status == 'leaked' %}{{ t('b_leaked', n=sayi(r.count)) }}{% else %}{{ t('b_' ~ r.status) }}{% endif %}
          </span>
        </div>
        {% if r.status != 'skipped' %}
        <div class="detay">
          <span class="olcer s{{ r.score }}" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></span>
          {{ t('s' ~ r.score) }} · {{ t('crack', time=sure(r.seconds)) }}
        </div>
        {% if r.issues %}
        <div class="detay">{% for i in r.issues %}{{ t('issue_' ~ i) }}{% if not loop.last %}, {% endif %}{% endfor %}</div>
        {% endif %}
        {% if r.reused_with %}<div class="detay">{{ t('reused_with', keys=r.reused_with|join(', ')) }}</div>{% endif %}
        {% if r.rec %}<div class="oneri">{{ t('rec_' ~ r.rec) }}</div>{% endif %}
        {% endif %}
      </li>
    {% endfor %}
    </ul>

    {% if rapor.git %}
    <div class="kutu">
      <h2>{{ t('git_title') }}</h2>
      <ul>
      {% for f in rapor.git %}
        <li>{{ t('git_file', path=f.path, n=f.commits) }}
            ({{ t('git_tracked') if f.tracked else t('git_removed') }})</li>
      {% endfor %}
      </ul>
      <div class="detay">{{ t('git_advice') }}</div>
    </div>
    {% endif %}

    {% if rapor.rows %}
    <div class="indir">
      <a href="/export/csv">{{ t('export_csv') }}</a>
      <a href="/export/json">{{ t('export_json') }}</a>
    </div>
    {% endif %}
  {% endif %}

  <p class="not">{{ t('privacy') }}</p>
</main>
<script type="application/json" id="kirici-veri">{{ kirici_veri|tojson }}</script>
<script nonce="{{ nonce }}">{{ kirici_js|safe }}</script>
</body>
</html>"""


def _guvenli_ad(ad: str) -> str:
    return re.sub(r"[^\w.\-]", "_", ad)[:80] or "upload.env"


def _kaydet_rapor(rapor: dict) -> None:
    token = secrets.token_urlsafe(16)
    _RAPORLAR[token] = rapor
    while len(_RAPORLAR) > 8:
        _RAPORLAR.popitem(last=False)
    session["report"] = token


def _kaynaklar(mod: str):
    """Seçilen moda göre (kaynaklar, git_dosyaları, atla) döndürür."""
    L = lang()
    if mod == "yerel":
        dosyalar = core.local_env_files(ROOT)
        if not dosyalar:
            raise WhoPassError("no_env")
        return [(p.name, core.read_env_file(p)) for p in dosyalar], None, core.MAX_ENTRIES
    if mod == "yukle":
        dosyalar = [f for f in request.files.getlist("env") if f.filename]
        if not dosyalar:
            raise WhoPassError("pick_file")
        if len(dosyalar) > MAX_DOSYA:
            raise WhoPassError("too_many_files", n=MAX_DOSYA)
        return [(_guvenli_ad(f.filename), core.parse_env(f.read().decode("utf-8-sig")))
                for f in dosyalar], None, core.MAX_ENTRIES
    if mod == "git":
        kaynaklar, dosyalar = core.git_collect(ROOT)
        return kaynaklar, dosyalar, core.MAX_GIT_ENTRIES
    parola = request.form.get("parola", "")
    if not parola:
        raise WhoPassError("enter_password")
    return [("", {i18n.t(L, "entered"): parola[:core.MAX_LEN]})], None, core.MAX_ENTRIES


def _kirici_veri(L: str) -> dict:
    """Canlı kırma betiğinin ihtiyaç duyduğu metinler ve listeler (parola içermez)."""
    tt = lambda k: i18n.t(L, k)  # noqa: E731
    return {
        "lang": L, "sure": 10,
        "common": sorted(core.COMMON), "words": list(core.WORDS),
        "keyboard": list(core.KEYBOARD_ROWS),
        "t": {k: tt("crack_" + k) for k in (
            "empty", "tries", "rate", "phase_common", "phase_words", "phase_brute",
            "found", "found_how", "found_adv", "notfound", "here", "gpu", "strength", "next", "model_said")},
        "sets": {k: tt("set_" + k) for k in ("d", "l", "ld", "a", "an", "all")},
        "s": [tt(f"s{i}") for i in range(5)],
        "issues": {k: tt("issue_" + k) for k in (
            "common", "short", "single_class", "repeat", "sequence", "keyboard")},
        "dur": {k: tt("dur_" + k) for k in (
            "instant", "seconds", "minutes", "hours", "days", "years", "kyears", "myears", "forever")},
    }


def _uret():
    tur = request.form.get("tur", "random")
    try:
        n = int(request.form.get("uzunluk", ""))
    except ValueError:
        n = None
    for _ in range(5):                       # sızmış çıkarsa yeniden üret
        if tur == "phrase":
            gen = core.generate_passphrase(n if n else 8)
        else:
            gen = core.generate_password(n if n else 20)
        count = core.pwned_count(gen["password"])
        if not count:
            break
    # Kelime ifadelerinde karakter bazlı tahmin şişer; üreticinin gerçek entropisi esas alınır
    bits = min(core.analyze(gen["password"])["bits"], gen["bits"])
    gen.update(count=count, score=core.score_for(bits), seconds=core.crack_seconds(bits))
    return gen


@app.route("/", methods=["GET", "POST"])
def index():
    if request.args.get("lang") in i18n.LANGS:
        session["lang"] = request.args["lang"]
    session.permanent = True
    session.setdefault("csrf", secrets.token_urlsafe(32))
    L = lang()
    rapor, hata, uretilen = None, None, None
    mod = request.form.get("mod", "tek")
    if mod not in MODLAR:
        mod = "tek"
    atla = bool(request.form.get("atla")) if request.method == "POST" else True
    tur = request.form.get("tur", "random")
    uzunluk = request.form.get("uzunluk", "")

    if request.method == "POST":
        try:
            if mod == "uret":
                uretilen = _uret()
            else:
                kaynaklar, git_dosyalari, sinir = _kaynaklar(mod)
                rapor = core.scan(kaynaklar, skip=atla and mod != "tek", max_entries=sinir)
                rapor["git"] = git_dosyalari
                if not rapor["rows"] and not git_dosyalari:
                    rapor, hata = None, i18n.t(L, "err_nothing")
                elif rapor["rows"]:
                    _kaydet_rapor(rapor)
        except WhoPassError as e:
            hata = i18n.t(L, "err_" + e.code, **e.params)
        except UnicodeDecodeError:
            hata = i18n.t(L, "err_decode")
        except requests.RequestException:
            hata = i18n.t(L, "err_network")
        except Exception:
            app.logger.exception("Beklenmeyen hata")   # parola içermez
            hata = i18n.t(L, "err_unexpected")

    return render_template_string(
        HTML, lang=L, nonce=g.nonce, csrf=session["csrf"], modlar=MODLAR,
        mod=mod, atla=atla, tur=tur, uzunluk=uzunluk, proje=str(ROOT),
        rapor=rapor, hata=hata, uretilen=uretilen,
        ozet=i18n.summary(L, rapor) if rapor and rapor["rows"] else "",
        t=lambda key, **kw: i18n.t(L, key, **kw),
        sure=lambda s: i18n.duration(L, s),
        sayi=lambda n: i18n.fmt_n(L, n),
        kirici_veri=_kirici_veri(L), kirici_js=kirici.KIRICI_JS,
    )


@app.route("/export/<fmt>")
def export(fmt):
    rapor = _RAPORLAR.get(session.get("report", ""))
    if fmt not in ("csv", "json") or rapor is None:
        abort(404)
    if fmt == "csv":
        body, mime = "\ufeff" + core.to_csv(rapor), "text/csv; charset=utf-8"
    else:
        body, mime = core.to_json(rapor), "application/json; charset=utf-8"
    return Response(body, mimetype=mime.split(";")[0], headers={
        "Content-Type": mime,
        "Content-Disposition": f'attachment; filename="whopass-report.{fmt}"',
    })


def set_root(root) -> None:
    global ROOT
    ROOT = Path(root).resolve()


def make_web_server(root=None, port: int = 5000):
    """Yeni rastgele belirteçle sunucu oluşturur. (sunucu, tarayıcıda açılacak adres)."""
    if root is not None:
        set_root(root)
    app.config["ACCESS_TOKENS"].clear()
    logging.getLogger("werkzeug").setLevel(logging.WARNING)   # istek adreslerini loglama
    try:
        server = make_server("127.0.0.1", port, app, threaded=True)
    except OSError:                                          # port dolu: boş bir port seç
        server = make_server("127.0.0.1", 0, app, threaded=True)
    return server, yeni_giris_adresi(server)


def web_main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="whopass web", description="WhoPass web arayüzü")
    ap.add_argument("--dir", help="taranacak proje klasörü (varsayılan: geçerli klasör)")
    ap.add_argument("--port", type=int, default=5000)
    ap.add_argument("--no-browser", action="store_true", help="tarayıcıyı otomatik açma")
    ap.add_argument("--lang", choices=list(i18n.LANGS), default="tr")
    args = ap.parse_args(argv)
    root = Path(args.dir) if args.dir else Path.cwd()
    if not root.is_dir():
        print(i18n.t(args.lang, "folder_invalid"))
        return 2
    server, url = make_web_server(root, args.port)
    print(i18n.t(args.lang, "web_started"), flush=True)
    print(url, flush=True)
    print(i18n.t(args.lang, "web_hint_stop"), flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(web_main())
