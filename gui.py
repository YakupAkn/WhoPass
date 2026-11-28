"""WhoPass masaüstü penceresi (başlatıcı).

Pencere açık kaldığı sürece:
  - web arayüzü arka planda açılıp kapatılabilir,
  - komut satırı ayrı bir konsol penceresinde istenildiği kadar açılabilir,
  - proje klasörü ve dil değiştirilebilir.
Komut satırı pencereleri ayrı süreçlerdir; kapatılmaları bu pencereyi etkilemez.
"""
import os
import shutil
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import core
import i18n

# Renkler
BG = "#f6f7fb"
CARD = "#ffffff"
INK = "#1d2333"
MUTED = "#6b7285"
LINE = "#e3e6ee"
ACCENT = "#2f5bea"
ACCENT_DARK = "#2349c4"
OK = "#1f9d55"
OFF = "#b5bac7"


def kaynak(rel: str) -> Path:
    """PyInstaller paketinde ve kaynak kodda aynı şekilde çalışan dosya yolu."""
    return Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)) / rel


def cli_komutu(proje: Path, lang: str) -> list:
    if getattr(sys, "frozen", False):
        base = [sys.executable]
    else:
        base = [sys.executable, str(Path(__file__).resolve().with_name("whopass.py"))]
    return base + ["cli-menu", "--dir", str(proje), "--lang", lang]


def yeni_konsolda_ac(komut: list) -> None:
    """Komutu yeni bir terminal penceresinde başlatır."""
    if os.name == "nt":
        subprocess.Popen(komut, creationflags=subprocess.CREATE_NEW_CONSOLE, close_fds=True)
        return
    if sys.platform == "darwin":
        betik = " ".join(f"'{c}'" for c in komut)
        subprocess.Popen(["osascript", "-e", f'tell app "Terminal" to do script "{betik}"'])
        return
    for term in ("x-terminal-emulator", "gnome-terminal", "konsole", "xterm"):
        if shutil.which(term):
            arg = ["--"] if term == "gnome-terminal" else ["-e"]
            subprocess.Popen([term, *arg, *komut])
            return
    raise OSError("terminal bulunamadı")


class WhoPassPencere:
    def __init__(self, proje: Path, lang: str = "tr", web=None):
        if web is None:                  # gui.py doğrudan çalıştırıldığında
            from whopass import WebSunucu
            web = WebSunucu()
        self.proje = proje
        self.lang = lang
        self.web = web

        self.root = tk.Tk()
        self.root.title(f"WhoPass {core.VERSION}")
        self.root.configure(bg=BG)
        self.root.minsize(460, 0)
        self.root.resizable(True, False)
        ico = kaynak("assets/whopass.ico")
        if os.name == "nt" and ico.exists():
            try:
                self.root.iconbitmap(default=str(ico))
            except tk.TclError:
                pass
        self.root.protocol("WM_DELETE_WINDOW", self.cikis)
        self._stil()
        self._kur()
        self.yenile()

    # ---------- görünüm ----------
    def t(self, key: str, **kw) -> str:
        return i18n.t(self.lang, key, **kw)

    def _stil(self) -> None:
        s = ttk.Style(self.root)
        s.theme_use("clam")
        base = ("Segoe UI", 10) if os.name == "nt" else ("Helvetica", 10)
        fam = base[0]
        s.configure(".", background=BG, foreground=INK, font=base)
        s.configure("Card.TFrame", background=CARD)
        s.configure("Card.TLabel", background=CARD, foreground=INK)
        s.configure("Muted.TLabel", background=CARD, foreground=MUTED, font=(fam, 9))
        s.configure("Head.TLabel", background=CARD, foreground=INK, font=(fam, 11, "bold"))
        s.configure("Title.TLabel", background=BG, foreground=INK, font=(fam, 20, "bold"))
        s.configure("Ver.TLabel", background=BG, foreground=MUTED, font=(fam, 10))
        s.configure("Tag.TLabel", background=BG, foreground=MUTED, font=(fam, 10))
        s.configure("Accent.TButton", background=ACCENT, foreground="#ffffff",
                    bordercolor=ACCENT, focusthickness=0, padding=(14, 8), font=(fam, 10, "bold"))
        s.map("Accent.TButton", background=[("active", ACCENT_DARK), ("disabled", OFF)])
        s.configure("TButton", background=CARD, foreground=INK, bordercolor=LINE,
                    focusthickness=0, padding=(12, 7))
        s.map("TButton", background=[("active", "#eef1f8")], foreground=[("disabled", OFF)])
        s.configure("Link.TButton", background=BG, foreground=MUTED, bordercolor=BG,
                    padding=(6, 4), font=(fam, 9))
        s.map("Link.TButton", background=[("active", BG)], foreground=[("active", ACCENT)])

    def _kart(self, parent) -> ttk.Frame:
        dis = tk.Frame(parent, bg=LINE, padx=1, pady=1)       # ince kenarlık
        dis.pack(fill="x", pady=(0, 12))
        ic = ttk.Frame(dis, style="Card.TFrame", padding=(16, 14))
        ic.pack(fill="both", expand=True)
        return ic

    def _kur(self) -> None:
        govde = ttk.Frame(self.root, padding=(20, 18, 20, 12))
        govde.pack(fill="both", expand=True)

        bas = ttk.Frame(govde)
        bas.pack(fill="x", pady=(0, 14))
        ttk.Label(bas, text="WhoPass", style="Title.TLabel").pack(side="left")
        ttk.Label(bas, text=f"  {core.VERSION}", style="Ver.TLabel").pack(side="left", pady=(8, 0))
        self.lbl_tag = ttk.Label(govde, style="Tag.TLabel", wraplength=420, justify="left")
        self.lbl_tag.pack(fill="x", pady=(0, 14))

        # Proje klasörü
        k = self._kart(govde)
        self.lbl_klasor_bas = ttk.Label(k, style="Head.TLabel")
        self.lbl_klasor_bas.grid(row=0, column=0, sticky="w")
        self.btn_klasor = ttk.Button(k, command=self.klasor_sec)
        self.btn_klasor.grid(row=0, column=1, rowspan=2, sticky="e")
        self.lbl_klasor = ttk.Label(k, style="Muted.TLabel", wraplength=300, justify="left")
        self.lbl_klasor.grid(row=1, column=0, sticky="w", pady=(4, 0))
        k.columnconfigure(0, weight=1)

        # Web arayüzü
        w = self._kart(govde)
        self.lbl_web_bas = ttk.Label(w, style="Head.TLabel")
        self.lbl_web_bas.grid(row=0, column=0, columnspan=3, sticky="w")
        durum = ttk.Frame(w, style="Card.TFrame")
        durum.grid(row=1, column=0, columnspan=3, sticky="w", pady=(6, 12))
        self.nokta = tk.Canvas(durum, width=10, height=10, bg=CARD, highlightthickness=0)
        self.nokta_id = self.nokta.create_oval(1, 1, 9, 9, fill=OFF, outline="")
        self.nokta.pack(side="left", padx=(0, 8))
        self.lbl_web_durum = ttk.Label(durum, style="Muted.TLabel")
        self.lbl_web_durum.pack(side="left")
        self.btn_web = ttk.Button(w, style="Accent.TButton", command=self.web_ac)
        self.btn_web.grid(row=2, column=0, sticky="w")
        self.btn_web_kapat = ttk.Button(w, command=self.web_kapat)
        self.btn_web_kapat.grid(row=2, column=1, sticky="w", padx=(8, 0))
        self.btn_kopyala = ttk.Button(w, command=self.baglanti_kopyala)
        self.btn_kopyala.grid(row=2, column=2, sticky="w", padx=(8, 0))

        # Komut satırı
        c = self._kart(govde)
        self.lbl_cli_bas = ttk.Label(c, style="Head.TLabel")
        self.lbl_cli_bas.grid(row=0, column=0, sticky="w")
        self.lbl_cli_ipucu = ttk.Label(c, style="Muted.TLabel", wraplength=400, justify="left")
        self.lbl_cli_ipucu.grid(row=1, column=0, sticky="w", pady=(4, 12))
        self.btn_cli = ttk.Button(c, command=self.cli_ac)
        self.btn_cli.grid(row=2, column=0, sticky="w")

        # Alt satır
        alt = ttk.Frame(govde)
        alt.pack(fill="x")
        self.lbl_bilgi = ttk.Label(alt, style="Tag.TLabel")
        self.lbl_bilgi.pack(side="left")
        self.btn_cikis = ttk.Button(alt, style="Link.TButton", command=self.cikis)
        self.btn_cikis.pack(side="right")
        self.btn_dil = ttk.Button(alt, style="Link.TButton", command=self.dil_degistir)
        self.btn_dil.pack(side="right")

    def yenile(self) -> None:
        """Metinleri ve durumları günceller."""
        t = self.t
        self.lbl_tag.config(text=t("tagline"))
        self.lbl_klasor_bas.config(text=t("gui_folder"))
        self.lbl_klasor.config(text=str(self.proje))
        self.btn_klasor.config(text=t("gui_change"))
        self.lbl_web_bas.config(text=t("gui_web_title"))
        self.btn_web.config(text=t("gui_web_open"))
        self.btn_web_kapat.config(text=t("gui_web_stop"))
        self.btn_kopyala.config(text=t("gui_copy_link"))
        self.lbl_cli_bas.config(text=t("gui_cli_title"))
        self.lbl_cli_ipucu.config(text=t("gui_cli_hint"))
        self.btn_cli.config(text=t("gui_cli_open"))
        self.btn_dil.config(text=t("gui_lang"))
        self.btn_cikis.config(text=t("menu_quit"))
        acik = self.web.calisiyor
        self.nokta.itemconfig(self.nokta_id, fill=OK if acik else OFF)
        self.lbl_web_durum.config(text=t("gui_web_on", port=self.web.port) if acik else t("gui_web_off"))
        self.btn_web_kapat.state(["!disabled"] if acik else ["disabled"])
        self.btn_kopyala.state(["!disabled"] if acik else ["disabled"])

    def bilgi(self, metin: str) -> None:
        self.lbl_bilgi.config(text=metin)
        self.root.after(4000, lambda: self.lbl_bilgi.config(text=""))

    # ---------- eylemler ----------
    def klasor_sec(self) -> None:
        yol = filedialog.askdirectory(initialdir=str(self.proje), title=self.t("gui_folder"))
        if yol:
            self.proje = Path(yol).resolve()
            self.web.klasor(self.proje)
            self.yenile()

    def web_ac(self) -> None:
        try:
            self.web.ac(self.proje)
        except Exception:
            messagebox.showerror("WhoPass", self.t("gui_web_fail"))
            return
        self.yenile()
        self.bilgi(self.t("gui_web_opened"))

    def web_kapat(self) -> None:
        self.web.kapat()
        self.yenile()
        self.bilgi(self.t("web_stopped"))

    def baglanti_kopyala(self) -> None:
        if not self.web.calisiyor:
            return
        url = self.web.yeni_baglanti()
        self.root.clipboard_clear()
        self.root.clipboard_append(url)
        self.bilgi(self.t("gui_link_copied"))

    def cli_ac(self) -> None:
        try:
            yeni_konsolda_ac(cli_komutu(self.proje, self.lang))
        except Exception:
            messagebox.showerror("WhoPass", self.t("gui_cli_fail"))
            return
        self.bilgi(self.t("gui_cli_opened"))

    def dil_degistir(self) -> None:
        self.lang = "en" if self.lang == "tr" else "tr"
        self.yenile()

    def cikis(self) -> None:
        if self.web.calisiyor and not messagebox.askyesno("WhoPass", self.t("gui_quit_confirm")):
            return
        self.web.kapat()
        self.root.destroy()

    def calistir(self) -> int:
        self.root.mainloop()
        return 0


def main(proje: Path = None, lang: str = "tr") -> int:
    return WhoPassPencere(proje or Path.cwd(), lang).calistir()


if __name__ == "__main__":
    sys.exit(main())
