"""WhoPass çekirdeği: sızıntı kontrolü, güç analizi, tarama, dışa aktarma.

Hiçbir fonksiyon parolanın kendisini döndürmez, loglamaz veya dosyaya yazmaz
(üretici hariç: üretilen parola çağırana verilir).
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import os
import re
import secrets
import string
import subprocess
from functools import lru_cache
from pathlib import Path

import requests
from dotenv import dotenv_values

VERSION = "1.1.1"
API = "https://api.pwnedpasswords.com/range/"
MAX_RESPONSE = 2_000_000  # HIBP yanıtı ~40 KB; bundan büyükse reddet
MAX_ENTRIES = 200        # tek taramada en fazla değer
MAX_LEN = 256            # tek değerin en fazla uzunluğu
MAX_GIT_FILES = 50
MAX_GIT_COMMITS = 200
MAX_GIT_ENTRIES = 1000   # Git taramasında birden çok commit'ten gelen değerler
MAX_FILE_BYTES = 256_000 # tek .env dosyası / Git sürümü için üst sınır
MAX_FILE_LINES = 2_000   # python-dotenv satır sayısıyla karesel yavaşlar
GUESSES_PER_SEC = 1e10   # çevrimdışı, hızlı hash saldırısı varsayımı

# Açıkça herkese açık olan anahtarlar (tarayıcıya giden, yayımlanabilir anahtarlar)
PUBLIC_KEY = re.compile(
    r"(^NEXT_PUBLIC_|^VITE_PUBLIC_|^EXPO_PUBLIC_|_SITE_KEY$|_PUBLISHABLE_KEY$|_PUBLIC_KEY$|_ANON_KEY$)",
    re.IGNORECASE,
)
# Adında bunlardan biri geçen anahtar her zaman sır kabul edilir ve kontrol edilir
SECRET_HINT = re.compile(
    r"(PASS|PWD|SECRET|TOKEN|KEY|CREDENTIAL|AUTH|PRIVATE|SALT|SIGNATURE|COOKIE|SESSION)",
    re.IGNORECASE,
)
# Parola olmayan anahtar adları: yalnızca SON parça tam eşleşirse (SMTP_PORT evet, SUPPORT_TOKEN hayır)
NONSECRET_KEY = re.compile(
    r"(^|_)(HOST|HOSTNAME|PORT|URL|URI|DSN|ENDPOINT|DOMAIN|USER|USERNAME|LOGIN|FROM|EMAIL|"
    r"NAME|REGION|ZONE|ENV|MODE|LEVEL|TIMEOUT|VERSION|PATH|DIR|BUCKET)$",
    re.IGNORECASE,
)
# scheme://kullanıcı:PAROLA@host biçimindeki bağlantı adreslerinden parolayı çıkarır
URL_CREDENTIAL = re.compile(r"^[a-z][a-z0-9+.\-]*://[^:/@\s]*:([^@\s]+)@", re.IGNORECASE)
# Parola olmayan değerler (bayraklar, ortam adları, kısa sayılar)
NONSECRET_VALUE = {
    "true", "false", "yes", "no", "on", "off", "development", "production",
    "staging", "test", "localhost", "debug", "info", "warn", "error",
}

COMMON = {
    "password", "passw0rd", "parola", "sifre", "şifre", "admin", "admin123",
    "administrator", "root", "toor", "changeme", "change_me", "secret",
    "default", "letmein", "welcome", "login", "master", "test", "test123",
    "guest", "user", "qwerty", "qwerty123", "abc123", "iloveyou", "monkey",
    "dragon", "football", "123456", "1234567", "12345678", "123456789",
    "1234567890", "111111", "000000", "123123", "654321", "1q2w3e4r",
    "pass", "pass123", "postgres", "mysql", "redis", "supabase", "smtp",
}

KEYBOARD_ROWS = (
    "qwertyuiop", "asdfghjkl", "zxcvbnm", "1234567890", "qazwsxedc",
    "ertyuıopğü", "asdfghjklşi", "zxcvbnmöç",
)

SYMBOLS = "!@#$%^&*-_=+?"

WORDS = tuple(sorted(set("""
kedi kopek kus balik at inek koyun tavuk horoz ordek kaz tilki kurt ayi aslan kaplan zebra fil
zurafa maymun tavsan fare sincap kartal baykus karga serce leylek yunus balina kaplumbaga kurbaga
yilan kelebek ari karinca orumcek deve geyik guvercin papagan penguen kanguru panda gergedan
elma armut kiraz visne seftali kayisi incir uzum nar limon portakal mandalina muz karpuz kavun
cilek ahududu domates biber patlican kabak havuc sogan sarimsak patates ispanak marul turp
ekmek peynir zeytin bal sut yogurt corba pilav makarna borek simit lokum baklava kahve cay
masa sandalye kapi pencere kitap kalem defter lamba ayna halı perde yastik battaniye saat
anahtar kilit sepet bardak tabak kasik catal bicak tencere tava firin dolap raf cekmece
agac cicek yaprak dal orman dag nehir deniz gol ada plaj kum tas bulut yagmur kar ruzgar
gunes ay yildiz gokyuzu gece sabah aksam ilkbahar yaz sonbahar kis sicak soguk
araba otobus tren ucak gemi bisiklet kopru yol sokak meydan park bahce kule saray kale
kirmizi mavi yesil sari turuncu mor pembe siyah beyaz gri kahverengi
hizli yavas buyuk kucuk uzun kisa genis dar agir hafif temiz taze eski yeni parlak sakin
gulumse umut sevgi dostluk huzur ozgurluk macera ruya melodi senfoni resim heykel
cadir pusula harita bavul fener mum kibrit ip halat zincir cekic testere civi vida
""".split())))


class WhoPassError(Exception):
    """Kullanıcıya gösterilecek, çevrilebilir hata (code + parametreler)."""

    def __init__(self, code: str, **params):
        super().__init__(code)
        self.code = code
        self.params = params


# ------------------------------------------------------------ sızıntı kontrolü
_http = requests.Session()
_http.headers.update({"User-Agent": "WhoPass-local", "Add-Padding": "true"})


@lru_cache(maxsize=256)
def _range(prefix: str) -> str:
    """Yalnızca SHA-1 hash'inin ilk 5 karakteri dışarı gider (k-anonymity)."""
    r = _http.get(API + prefix, timeout=10, stream=True)
    r.raise_for_status()
    buf = bytearray()
    for chunk in r.iter_content(65536):
        buf += chunk
        if len(buf) > MAX_RESPONSE:
            raise requests.RequestException("response too large")
    return buf.decode("ascii", "replace")


def pwned_count(password: str) -> int:
    h = hashlib.sha1(password.encode("utf-8")).hexdigest().upper()
    prefix, suffix = h[:5], h[5:]
    for line in _range(prefix).splitlines():
        tail, _, count = line.partition(":")
        if tail == suffix:
            try:
                return int(count)
            except ValueError:      # bozuk satır: yok say
                continue
    return 0


# ---------------------------------------------------------------- güç analizi
def _lower(p: str) -> str:
    # str.lower() 'İ' gibi harflerde uzunluğu değiştirir; indeksleri korumak için
    return "".join(c.lower() if len(c.lower()) == 1 else c for c in p)


def _pattern_mask(p: str):
    """Tahmin edilebilir kalıplara ait karakterleri işaretler."""
    n, low = len(p), _lower(p)
    mask = [False] * n
    flags = set()

    run = 1
    for i in range(1, n):
        if p[i] == p[i - 1]:
            mask[i] = True
            run += 1
            if run >= 3:
                flags.add("repeat")
        else:
            run = 1

    i = 0
    while i < n - 2:
        d = ord(low[i + 1]) - ord(low[i])
        if d in (1, -1):
            j = i + 1
            while j < n - 1 and ord(low[j + 1]) - ord(low[j]) == d:
                j += 1
            if j - i + 1 >= 3:
                flags.add("sequence")
                for k in range(i + 1, j + 1):
                    mask[k] = True
            i = j
        else:
            i += 1

    for row in KEYBOARD_ROWS:
        for seq in (row, row[::-1]):
            for s in range(len(seq) - 3):
                chunk = seq[s:s + 4]
                start = low.find(chunk)
                while start != -1:
                    flags.add("keyboard")
                    for k in range(start + 1, start + 4):
                        mask[k] = True
                    start = low.find(chunk, start + 1)
    return mask, flags


def _pool_size(p: str) -> int:
    pool = 0
    if any(c in string.ascii_lowercase for c in p):
        pool += 26
    if any(c in string.ascii_uppercase for c in p):
        pool += 26
    if any(c in string.digits for c in p):
        pool += 10
    if any(c in string.punctuation or c == " " for c in p):
        pool += 33
    if any(ord(c) > 127 for c in p):
        pool += 30
    return max(pool, 1)


def is_common(p: str) -> bool:
    low = _lower(p)
    base = re.sub(r"[\d\W_]+$", "", low)
    return low in COMMON or (len(base) >= 3 and base in COMMON)


def score_for(bits: float) -> int:
    return 0 if bits < 28 else 1 if bits < 36 else 2 if bits < 60 else 3 if bits < 80 else 4


def crack_seconds(bits: float) -> float:
    return 2 ** (min(bits, 1000.0) - 1) / GUESSES_PER_SEC


def analyze(p: str) -> dict:
    """Parola gücü: entropi (bit), skor 0-4, tahmini kırılma süresi, sorunlar."""
    n = len(p)
    mask, issues = _pattern_mask(p)
    common = is_common(p)
    bits = (mask.count(False) * math.log2(_pool_size(p))) + mask.count(True) * 1.0
    if common:
        bits = min(bits, 10.0)
        issues.add("common")
    if n < 12:
        issues.add("short")
    if n < 16 and sum(
        any(f(c) for c in p)
        for f in (str.islower, str.isupper, str.isdigit, lambda c: not c.isalnum())
    ) == 1:
        issues.add("single_class")
    bits = min(bits, 1000.0)
    score = score_for(bits)
    order = ["common", "short", "single_class", "repeat", "sequence", "keyboard"]
    return {
        "length": n,
        "bits": round(bits, 1),
        "score": score,
        "seconds": crack_seconds(bits),
        "issues": [i for i in order if i in issues],
        "weak": common or score <= 1,
    }


# ----------------------------------------------------------------- üretici
def generate_password(length: int = 20) -> dict:
    length = max(12, min(int(length), 64))
    alphabet = string.ascii_letters + string.digits + SYMBOLS
    while True:
        p = "".join(secrets.choice(alphabet) for _ in range(length))
        if (any(c.islower() for c in p) and any(c.isupper() for c in p)
                and any(c.isdigit() for c in p) and any(c in SYMBOLS for c in p)):
            return {"password": p, "bits": round(length * math.log2(len(alphabet)), 1)}


def generate_passphrase(words: int = 8) -> dict:
    words = max(4, min(int(words), 10))
    parts = [secrets.choice(WORDS) for _ in range(words)]
    p = "-".join(parts) + "-" + str(secrets.randbelow(100)).zfill(2)
    return {"password": p, "bits": round(words * math.log2(len(WORDS)) + math.log2(100), 1)}


# -------------------------------------------------------------------- tarama
STATUS_ORDER = {"leaked": 0, "weak": 1, "reused": 2, "ok": 3, "skipped": 4}
RECOMMENDATION = {"leaked": "rotate", "weak": "strengthen", "reused": "unique"}


def parse_env(text: str) -> dict:
    if len(text) > MAX_FILE_BYTES or text.count("\n") > MAX_FILE_LINES:
        raise WhoPassError("file_too_big", n=MAX_FILE_LINES)
    # interpolate=False: ${AWS_SECRET} gibi ifadeler bilgisayarın ortam değişkenleriyle doldurulmasın
    values = dotenv_values(stream=io.StringIO(text), interpolate=False)
    return {k: v[:MAX_LEN] for k, v in values.items() if v}


def _url_password(value: str):
    m = URL_CREDENTIAL.match(value)
    return m.group(1) if m else None


def _skippable(key: str, value: str) -> bool:
    if _url_password(value):            # postgres://user:parola@host -> parolayı kontrol et
        return False
    if value.lower() in NONSECRET_VALUE:
        return True
    if PUBLIC_KEY.search(key):
        return True
    if SECRET_HINT.search(key):
        return False
    return bool(NONSECRET_KEY.search(key))


def _checked_value(value: str) -> str:
    """Bağlantı adresiyse yalnızca içindeki parola kontrol edilir."""
    return _url_password(value) or value


def scan(sources, skip: bool = True, lookup=None, max_entries: int = MAX_ENTRIES) -> dict:
    """sources: [(kaynak_adı, {anahtar: değer})]. Rapor parola içermez."""
    lookup = lookup or pwned_count
    items = [(s, k, _checked_value(v[:MAX_LEN])) for s, env in sources for k, v in env.items() if v]
    if len(items) > max_entries:
        raise WhoPassError("max_entries", n=max_entries)

    keys_by_value: dict[str, set] = {}
    for _, k, v in items:
        if not (skip and _skippable(k, v)):
            keys_by_value.setdefault(v, set()).add(k)

    leaks: dict[str, int] = {}
    rows = []
    for source, key, value in items:
        row = {"source": source, "key": key, "status": "skipped", "count": 0,
               "bits": 0, "score": 0, "seconds": 0, "issues": [],
               "reused_with": [], "rec": None}
        if not (skip and _skippable(key, value)):
            if value not in leaks:
                leaks[value] = lookup(value)
            a = analyze(value)
            others = sorted(keys_by_value[value] - {key})
            status = ("leaked" if leaks[value] else "weak" if a["weak"]
                      else "reused" if others else "ok")
            row.update(status=status, count=leaks[value], bits=a["bits"],
                       score=a["score"], seconds=a["seconds"], issues=a["issues"],
                       reused_with=others, rec=RECOMMENDATION.get(status))
        rows.append(row)

    rows.sort(key=lambda r: STATUS_ORDER[r["status"]])
    counts = {s: sum(1 for r in rows if r["status"] == s) for s in STATUS_ORDER}
    return {"rows": rows, "counts": counts, "total": len(rows), "git": None}


# ------------------------------------------------------------- dosya / git
_EXAMPLE_SUFFIXES = (".example", ".sample", ".template", ".dist", ".defaults")
_ENV_PATH = re.compile(r"(^|/)\.env(\.[^/]+)?$")
_HASH = re.compile(r"[0-9a-f]{40}")


def is_env_path(path: str) -> bool:
    return bool(_ENV_PATH.search(path)) and not path.lower().endswith(_EXAMPLE_SUFFIXES)


def local_env_files(root: Path) -> list[Path]:
    """Proje klasöründeki .env, .env.local, .env.production... dosyaları."""
    root = Path(root)
    return sorted(
        p for p in root.glob(".env*")
        if p.is_file() and not p.is_symlink() and is_env_path(p.name)
    )


def read_env_file(path: Path) -> dict:
    path = Path(path)
    if path.stat().st_size > MAX_FILE_BYTES:
        raise WhoPassError("file_too_big", n=MAX_FILE_LINES)
    return parse_env(path.read_text(encoding="utf-8-sig"))


def _git(root: Path, *args: str, timeout: int = 30) -> str:
    # Güvensiz bir depodaki yapılandırmanın komut çalıştırmasını engelle
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_OPTIONAL_LOCKS": "0"}
    out = subprocess.run(
        ["git", "--no-pager", "-C", str(root), "-c", "core.quotepath=off",
         "-c", "core.fsmonitor=false", "-c", "core.pager=cat", *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=timeout, check=True, env=env,
    )
    return out.stdout


def git_collect(root: Path):
    """Git geçmişinde commit edilmiş .env dosyalarını ve içindeki değerleri toplar."""
    root = Path(root)
    try:
        _git(root, "rev-parse", "--is-inside-work-tree")
    except FileNotFoundError:
        raise WhoPassError("git_missing")
    except subprocess.CalledProcessError:
        raise WhoPassError("not_repo")
    except subprocess.TimeoutExpired:
        raise WhoPassError("git_failed")

    try:
        names = _git(root, "log", "--all", "--name-only", "--pretty=format:", "-z").split("\0")
        paths = sorted({n.strip("\n") for n in names if is_env_path(n.strip("\n"))})
        paths = paths[:MAX_GIT_FILES]
        tracked = set(_git(root, "ls-files", "-z").split("\0"))
        sources, files = [], []
        for path in paths:
            log = _git(root, "log", "--all", "--format=%H", "--", path).split()
            commits = [c for c in log if _HASH.fullmatch(c)][:MAX_GIT_COMMITS]
            seen = set()
            for c in commits:
                text = None
                for rev in (f"{c}:{path}", f"{c}^:{path}"):   # silindiyse bir önceki hali
                    try:
                        text = _git(root, "show", rev)
                        break
                    except subprocess.CalledProcessError:
                        continue
                if text is None:
                    continue
                try:
                    parsed = parse_env(text)
                except WhoPassError:            # aşırı büyük sürüm: atla, taramayı durdurma
                    continue
                new = {k: v for k, v in parsed.items() if (k, v) not in seen}
                seen.update(new.items())
                if new:
                    sources.append((f"{path} @ {c[:7]}", new))
            files.append({"path": path, "commits": len(commits), "tracked": path in tracked})
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        raise WhoPassError("git_failed")
    return sources, files


# ------------------------------------------------------------ dışa aktarma
CSV_COLUMNS = ["source", "key", "status", "leak_count", "strength_bits",
               "strength_score", "issues", "reused_with", "recommendation"]


def to_json(report: dict) -> str:
    return json.dumps(report, ensure_ascii=False, indent=2, default=list)


def _csv_safe(text: str) -> str:
    """Excel formül enjeksiyonunu önler."""
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


def to_csv(report: dict) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(CSV_COLUMNS)
    for r in report["rows"]:
        w.writerow([
            _csv_safe(r["source"]), _csv_safe(r["key"]), r["status"], r["count"],
            r["bits"], r["score"], ";".join(r["issues"]),
            _csv_safe(";".join(r["reused_with"])), r["rec"] or "",
        ])
    return buf.getvalue()
