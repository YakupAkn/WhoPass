"""WhoPass tek giriş noktası (WhoPass.exe).

  WhoPass.exe                 menü: web arayüzü ve komut satırı arasında geçiş
  WhoPass.exe web             yalnızca web arayüzü (--dir, --port, --no-browser)
  WhoPass.exe .env            komut satırı (cli.py ile aynı seçenekler)
  WhoPass.exe --git
  WhoPass.exe --version
"""
import sys
import threading
import webbrowser
from pathlib import Path

import cli
import core
import i18n


def _utf8_konsol() -> None:
    """Windows konsolunda Türkçe karakterler bozulmasın."""
    try:
        import ctypes
        ctypes.windll.kernel32.SetConsoleOutputCP(65001)
        ctypes.windll.kernel32.SetConsoleCP(65001)
    except Exception:
        pass
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass


class WebSunucu:
    """Web arayüzünü arka plan iş parçacığında çalıştırır; menü açık kalır."""

    def __init__(self):
        self.server = None
        self.url = ""

    @property
    def calisiyor(self) -> bool:
        return self.server is not None

    @property
    def port(self) -> int:
        return self.server.server_port if self.server else 0

    def ac(self, root: Path) -> str:
        import app                # CLI açılışı hızlı kalsın diye geç içe aktar
        if not self.server:
            self.server, self.url = app.make_web_server(root)
            threading.Thread(target=self.server.serve_forever, daemon=True).start()
        else:                     # giriş bağlantısı tek kullanımlık: her açılışta yenisi
            self.url = app.yeni_giris_adresi(self.server)
        webbrowser.open(self.url)
        return self.url

    def kapat(self) -> None:
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            self.server = None

    def klasor(self, root: Path) -> None:
        if self.server:
            import app
            app.set_root(root)


def _sor(metin: str) -> str:
    try:
        return input(metin).strip().strip('"')
    except EOFError:
        return "0"


def _cli_calistir(args: list, lang: str) -> None:
    try:
        cli.main(args + ["--lang", lang])
    except SystemExit:
        pass


def cli_menu(proje: Path, lang: str, web: WebSunucu) -> None:
    t = lambda k, **kw: i18n.t(lang, k, **kw)  # noqa: E731
    while True:
        print(f"\n== {t('cli_title')} ==  ({proje})")
        print(f"  1) {t('cli_single')}")
        print(f"  2) {t('cli_env')}")
        print(f"  3) {t('cli_git')}")
        print(f"  4) {t('cli_gen_random')}")
        print(f"  5) {t('cli_gen_phrase')}")
        print(f"  6) {t('cli_web')}")
        print(f"  0) {t('cli_back')}")
        secim = _sor(f"{t('menu_prompt')}: ")
        print()
        if secim == "1":
            _cli_calistir(["--password"], lang)
        elif secim == "2":
            dosyalar = core.local_env_files(proje)
            if dosyalar:
                _cli_calistir([str(p) for p in dosyalar], lang)
            else:
                print(t("err_no_env"))
        elif secim == "3":
            _cli_calistir(["--git", str(proje)], lang)
        elif secim == "4":
            _cli_calistir(["--generate", "random"], lang)
        elif secim == "5":
            _cli_calistir(["--generate", "phrase"], lang)
        elif secim == "6":
            _web_ac(web, proje, lang)
        elif secim == "0":
            return
        else:
            print(t("invalid"))
            continue
        if secim in ("1", "2", "3", "4", "5"):
            _sor(f"\n{t('press_enter')}")


def _web_ac(web: WebSunucu, proje: Path, lang: str) -> None:
    url = web.ac(proje)
    print(i18n.t(lang, "web_started"))
    print(url)


def menu(proje: Path) -> int:
    lang, web = "tr", WebSunucu()
    try:
        while True:
            t = lambda k, **kw: i18n.t(lang, k, **kw)  # noqa: E731
            print(f"\n=== WhoPass {core.VERSION} ===")
            print(t("menu_folder", path=proje))
            if web.calisiyor:
                print(t("menu_web_status", port=web.port))
            print(f"  1) {t('menu_web')}")
            print(f"  2) {t('menu_cli')}")
            if web.calisiyor:
                print(f"  3) {t('menu_stop_web')}")
            print(f"  4) {t('menu_folder_change')}")
            print(f"  5) {t('menu_lang')}")
            print(f"  0) {t('menu_quit')}")
            secim = _sor(f"{t('menu_prompt')}: ")
            if secim == "1":
                _web_ac(web, proje, lang)
            elif secim == "2":
                cli_menu(proje, lang, web)
            elif secim == "3" and web.calisiyor:
                web.kapat()
                print(t("web_stopped"))
            elif secim == "4":
                yol = _sor(f"{t('folder_prompt')}: ")
                if yol:
                    p = Path(yol).expanduser()
                    if p.is_dir():
                        proje = p.resolve()
                        web.klasor(proje)
                    else:
                        print(t("folder_invalid"))
            elif secim == "5":
                lang = "en" if lang == "tr" else "tr"
            elif secim == "0":
                return 0
            else:
                print(t("invalid"))
    except KeyboardInterrupt:
        return 0
    finally:
        web.kapat()


def main(argv=None) -> int:
    _utf8_konsol()
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("web", "--web"):
        import app
        return app.web_main(argv[1:])
    if argv:
        return cli.main(argv)
    if not sys.stdin or not sys.stdin.isatty():
        return cli.main([])            # etkileşimsiz (boru/CI): klasördeki .env* dosyalarını tara
    return menu(Path.cwd())


if __name__ == "__main__":
    sys.exit(main())
