"""WhoPass tek giriş noktası (WhoPass.exe).

  WhoPass.exe                 uygulama penceresi: web arayüzü ve komut satırı buradan açılır
  WhoPass.exe menu            eski metin menüsü (terminalde)
  WhoPass.exe cli-menu        yalnızca komut satırı menüsü (--dir, --lang)
  WhoPass.exe web             yalnızca web arayüzü (--dir, --port, --no-browser)
  WhoPass.exe .env            komut satırı (cli.py ile aynı seçenekler)
  WhoPass.exe --git
  WhoPass.exe --version
"""
import os
import subprocess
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

    def yeni_baglanti(self) -> str:
        """Tarayıcıyı açmadan yeni, tek kullanımlık giriş bağlantısı üretir."""
        import app
        self.url = app.yeni_giris_adresi(self.server)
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


def cli_menu(proje: Path, lang: str, web: WebSunucu = None) -> None:
    """web None ise menü uygulama penceresinden ayrı bir konsolda çalışıyordur."""
    t = lambda k, **kw: i18n.t(lang, k, **kw)  # noqa: E731
    while True:
        print(f"\n== {t('cli_title')} ==  ({proje})")
        print(f"  1) {t('cli_single')}")
        print(f"  2) {t('cli_env')}")
        print(f"  3) {t('cli_git')}")
        print(f"  4) {t('cli_gen_random')}")
        print(f"  5) {t('cli_gen_phrase')}")
        if web is not None:
            print(f"  6) {t('cli_web')}")
        print(f"  0) {t('cli_back') if web is not None else t('cli_close')}")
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
        elif secim == "6" and web is not None:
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


def _secenekler(argv: list) -> tuple:
    """cli-menu / gui için --dir ve --lang seçeneklerini okur."""
    proje, lang = Path.cwd(), "tr"
    it = iter(argv)
    for a in it:
        if a == "--dir":
            p = Path(next(it, ".")).expanduser()
            proje = p.resolve() if p.is_dir() else proje
        elif a == "--lang":
            lang = next(it, "tr")
    return proje, (lang if lang in i18n.LANGS else "tr")


def _konsol_yalniz_bizim() -> bool:
    """Windows: konsol penceresi yalnızca bu program için mi açıldı (çift tıklama)?"""
    try:
        import ctypes
        liste = (ctypes.c_uint * 8)()
        adet = ctypes.windll.kernel32.GetConsoleProcessList(liste, 8)
    except Exception:
        return False
    # Tek dosya exe'de önyükleyici de aynı konsola bağlıdır.
    tek_dosya = getattr(sys, "frozen", False) and \
        Path(getattr(sys, "_MEIPASS", "")).resolve() != Path(sys.executable).resolve().parent
    return adet <= (2 if tek_dosya else 1)


def _konsolu_gizle() -> None:
    try:
        import ctypes
        hwnd = ctypes.windll.kernel32.GetConsoleWindow()
        if hwnd:
            ctypes.windll.user32.ShowWindow(hwnd, 0)
    except Exception:
        pass


def _kendi_komutum() -> list:
    if getattr(sys, "frozen", False):
        return [sys.executable]
    return [sys.executable, str(Path(__file__).resolve())]


def _pencere(proje: Path, lang: str) -> int:
    """Uygulama penceresini açar; açılamazsa (tkinter/ekran yok) metin menüsüne döner."""
    try:
        import gui
        pencere = gui.WhoPassPencere(proje, lang, WebSunucu())
    except Exception:
        if sys.stdin and sys.stdin.isatty():
            return menu(proje)
        return cli.main([])
    return pencere.calistir()


def uygulamayi_baslat() -> int:
    proje = Path.cwd()
    if os.name == "nt":
        if _konsol_yalniz_bizim():          # Başlat menüsü / çift tıklama: konsolu gizle
            _konsolu_gizle()
            return _pencere(proje, "tr")
        # Terminalden çalıştırıldı: pencereyi ayrı süreçte aç, terminali hemen geri ver.
        bayrak = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
        subprocess.Popen(_kendi_komutum() + ["gui", "--dir", str(proje)], creationflags=bayrak,
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, close_fds=True)
        print(i18n.t("tr", "gui_started"))
        return 0
    return _pencere(proje, "tr")


def main(argv=None) -> int:
    _utf8_konsol()
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("web", "--web"):
        import app
        return app.web_main(argv[1:])
    if argv and argv[0] == "gui":
        return _pencere(*_secenekler(argv[1:]))
    if argv and argv[0] == "menu":
        return menu(_secenekler(argv[1:])[0])
    if argv and argv[0] == "cli-menu":
        proje, lang = _secenekler(argv[1:])
        try:
            cli_menu(proje, lang)
        except KeyboardInterrupt:
            pass
        return 0
    if argv:
        return cli.main(argv)
    if not sys.stdin or not sys.stdin.isatty():
        return cli.main([])            # etkileşimsiz (boru/CI): klasördeki .env* dosyalarını tara
    return uygulamayi_baslat()


if __name__ == "__main__":
    sys.exit(main())
