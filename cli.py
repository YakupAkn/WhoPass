"""WhoPass komut satırı.

Örnekler:
  python cli.py .env .env.production        # dosyaları tara (WhoPass.exe ile de aynı)
  python cli.py                             # bulunduğun klasördeki .env* dosyaları
  python cli.py --git                       # Git geçmişini tara
  python cli.py --password                  # tek parolayı gizli sorarak kontrol et
  python cli.py --generate phrase           # parola üret
  python cli.py .env --format json          # CI için rapor

Çıkış kodu: 0 temiz, 1 sızmış parola var (--strict ile zayıf/tekrar da sayılır), 2 hata.
"""
import argparse
import getpass
import sys
from pathlib import Path

import requests

import core
import i18n
from core import WhoPassError


def _print_text(report: dict, lang: str, out=sys.stdout) -> None:
    t = lambda k, **kw: i18n.t(lang, k, **kw)  # noqa: E731
    print(i18n.summary(lang, report), file=out)
    for r in report["rows"]:
        label = (t("b_leaked", n=i18n.fmt_n(lang, r["count"])) if r["status"] == "leaked"
                 else t("b_" + r["status"]))
        src = f"{r['source']}  " if r["source"] else ""
        print(f"  [{label}] {src}{r['key']}", file=out)
        if r["status"] == "skipped":
            continue
        details = [t(f"s{r['score']}"), t("crack", time=i18n.duration(lang, r["seconds"]))]
        details += [t("issue_" + i) for i in r["issues"]]
        print("      " + " · ".join(details), file=out)
        if r["reused_with"]:
            print("      " + t("reused_with", keys=", ".join(r["reused_with"])), file=out)
        if r["rec"]:
            print("      -> " + t("rec_" + r["rec"]), file=out)
    for f in report.get("git") or []:
        state = t("git_tracked") if f["tracked"] else t("git_removed")
        print(f"  git: {t('git_file', path=f['path'], n=f['commits'])} ({state})", file=out)
    if report.get("git"):
        print("  " + t("git_advice"), file=out)


def _build_sources(args):
    if args.git is not None:
        return core.git_collect(Path(args.git))
    if args.password:
        pw = getpass.getpass("Parola / Password: ")
        if not pw:
            raise WhoPassError("enter_password")
        return [("", {i18n.t(args.lang, "entered"): pw[:core.MAX_LEN]})], None
    paths = [Path(p) for p in args.files] or core.local_env_files(Path.cwd())
    if not paths:
        raise WhoPassError("no_env")
    sources = []
    for p in paths:
        if not p.is_file():
            raise FileNotFoundError(p)
        sources.append((p.name, core.read_env_file(p)))
    return sources, None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="whopass", description="WhoPass parola sızıntı kontrolü")
    ap.add_argument("files", nargs="*", help=".env dosyaları (boşsa klasördeki .env*)")
    ap.add_argument("--git", nargs="?", const=".", metavar="DIR", help="Git geçmişini tara")
    ap.add_argument("--password", action="store_true", help="tek parolayı gizli sor")
    ap.add_argument("--generate", nargs="?", const="random", choices=["random", "phrase"])
    ap.add_argument("--length", type=int, help="üretilecek parola/ifade uzunluğu")
    ap.add_argument("--format", choices=["text", "json", "csv"], default="text")
    ap.add_argument("--lang", choices=list(i18n.LANGS), default="tr")
    ap.add_argument("--no-skip", action="store_true", help="HOST/PORT/URL gibi anahtarları da kontrol et")
    ap.add_argument("--version", action="version", version=f"WhoPass {core.VERSION}")
    ap.add_argument("--strict", action="store_true", help="zayıf ve tekrar eden değerlerde de hata kodu dön")
    args = ap.parse_args(argv)

    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

    t = lambda k, **kw: i18n.t(args.lang, k, **kw)  # noqa: E731
    try:
        if args.generate:
            fn = core.generate_passphrase if args.generate == "phrase" else core.generate_password
            gen = fn(args.length) if args.length else fn()
            count = core.pwned_count(gen["password"])
            score = core.score_for(min(core.analyze(gen["password"])["bits"], gen["bits"]))
            print(gen["password"])                       # yalnızca parola stdout'a
            print(f"{t('gen_bits', bits=gen['bits'])} · {t('s' + str(score))} · "
                  + (t("b_leaked", n=i18n.fmt_n(args.lang, count)) if count else t("b_ok")),
                  file=sys.stderr)
            return 1 if count else 0

        sources, git_files = _build_sources(args)
        limit = core.MAX_GIT_ENTRIES if args.git is not None else core.MAX_ENTRIES
        report = core.scan(sources, skip=not args.no_skip and not args.password, max_entries=limit)
        report["git"] = git_files
        if not report["rows"] and not git_files:
            raise WhoPassError("nothing")
    except WhoPassError as e:
        print(t("err_" + e.code, **e.params), file=sys.stderr)
        return 2
    except FileNotFoundError as e:
        print(f"Dosya bulunamadı / File not found: {e}", file=sys.stderr)
        return 2
    except UnicodeDecodeError:
        print(t("err_decode"), file=sys.stderr)
        return 2
    except requests.RequestException:
        print(t("err_network"), file=sys.stderr)
        return 2

    if args.format == "json":
        print(core.to_json(report))
    elif args.format == "csv":
        print(core.to_csv(report), end="")
    else:
        _print_text(report, args.lang)

    c = report["counts"]
    bad = c["leaked"] + (c["weak"] + c["reused"] if args.strict else 0)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
