"""WhoPass metinleri (TR / EN) ve biçimlendiriciler."""

LANGS = ("tr", "en")

STR = {
    "tr": {
        "tagline": "Parolanın veri sızıntılarında geçip geçmediğini kontrol et.",
        "tab_single": "Tek parola", "tab_upload": ".env yükle", "tab_local": "Proje .env",
        "tab_git": "Git geçmişi", "tab_gen": "Parola üret",
        "ph_password": "Parolayı yaz",
        "hint_upload": "Bir ya da birkaç dosya seç (.env, .env.local, .env.production). Dosyalar kaydedilmez.",
        "hint_local": "Şu klasördeki tüm .env dosyaları okunur: {path}",
        "hint_git": "Şu projenin Git geçmişindeki .env dosyaları ve değerleri taranır: {path}",
        "menu_folder": "Proje klasörü: {path}", "menu_web": "Web arayüzünü aç",
        "menu_web_status": "Web arayüzü çalışıyor (127.0.0.1:{port})",
        "menu_cli": "Komut satırı modu", "menu_stop_web": "Web sunucusunu kapat",
        "menu_folder_change": "Proje klasörünü değiştir", "menu_lang": "Switch to English",
        "menu_quit": "Çıkış", "menu_prompt": "Seçim", "invalid": "Geçersiz seçim.",
        "cli_title": "Komut satırı modu", "cli_single": "Tek parola kontrol et",
        "cli_env": "Klasördeki .env dosyalarını tara", "cli_git": "Git geçmişini tara",
        "cli_gen_random": "Rastgele parola üret", "cli_gen_phrase": "Kelime ifadesi üret",
        "cli_web": "Web arayüzünü aç", "cli_back": "Ana menüye dön",
        "press_enter": "Devam etmek için Enter'a bas...",
        "folder_prompt": "Yeni proje klasörü (boş bırakırsan değişmez)",
        "folder_invalid": "Klasör bulunamadı.",
        "web_started": "Web arayüzü açıldı. Tarayıcı açılmazsa bu bağlantıyı kullan:",
        "web_hint_stop": "Durdurmak için Ctrl+C.",
        "web_stopped": "Web sunucusu kapatıldı.",
        "cli_close": "Pencereyi kapat",
        "gui_folder": "Proje klasörü", "gui_change": "Değiştir…",
        "gui_web_title": "Web arayüzü", "gui_web_off": "Kapalı",
        "gui_web_on": "Çalışıyor · 127.0.0.1:{port}",
        "gui_web_open": "Tarayıcıda aç", "gui_web_stop": "Kapat",
        "gui_copy_link": "Bağlantıyı kopyala",
        "gui_link_copied": "Yeni giriş bağlantısı kopyalandı (5 dk geçerli, tek kullanımlık).",
        "gui_web_opened": "Web arayüzü tarayıcıda açıldı.",
        "gui_web_fail": "Web arayüzü başlatılamadı.",
        "gui_cli_title": "Komut satırı",
        "gui_cli_hint": "Ayrı bir pencerede açılır. Kapatınca bu pencere açık kalır, istediğin kadar yeniden açabilirsin.",
        "gui_cli_open": "Komut satırını aç", "gui_cli_opened": "Komut satırı yeni pencerede açıldı.",
        "gui_cli_fail": "Komut satırı penceresi açılamadı.",
        "gui_lang": "English",
        "gui_quit_confirm": "Web sunucusu da kapanacak. Çıkılsın mı?",
        "gui_started": "WhoPass penceresi açıldı. Eski metin menüsü için: WhoPass menu",
        "rej_auth": "Reddedildi: bu sayfa WhoPass'ın açtığı bağlantıyla açılmalı. "
                    "Uygulamayı yeniden başlat ve açılan bağlantıyı kullan.",
        "rej_rate": "Çok fazla istek. Biraz bekleyip tekrar dene.",
        "hint_gen": "Uzunluk boşsa: rastgele 20 karakter, ifade 8 kelime.",
        "gen_random": "Rastgele parola", "gen_phrase": "Kelime ifadesi", "gen_length_ph": "Uzunluk",
        "opt_skip": "Parola olmayan anahtarları atla (HOST, PORT, URL, USER…)",
        "btn_check": "Kontrol et", "btn_generate": "Üret ve kontrol et",
        "sum_head": "{total} anahtar:", "sum_leaked": "{n} sızmış", "sum_weak": "{n} zayıf",
        "sum_reused": "{n} tekrar", "sum_ok": "{n} temiz", "sum_skipped": "{n} atlandı",
        "b_leaked": "{n} kez sızmış", "b_weak": "zayıf", "b_reused": "tekrar",
        "b_ok": "temiz", "b_skipped": "atlandı",
        "s0": "Çok zayıf", "s1": "Zayıf", "s2": "Orta", "s3": "Güçlü", "s4": "Çok güçlü",
        "crack": "tahmini kırılma süresi: {time}",
        "dur_instant": "anında", "dur_seconds": "{n} saniye", "dur_minutes": "{n} dakika",
        "dur_hours": "{n} saat", "dur_days": "{n} gün", "dur_years": "{n} yıl",
        "dur_kyears": "{n} bin yıl", "dur_myears": "{n} milyon yıl",
        "dur_forever": "milyarlarca yıl",
        "issue_short": "12 karakterden kısa", "issue_common": "çok yaygın bir parola",
        "issue_repeat": "tekrarlayan karakterler", "issue_sequence": "ardışık karakterler",
        "issue_keyboard": "klavye dizilimi", "issue_single_class": "tek tür karakter",
        "reused_with": "Aynı değer şunlarda da var: {keys}",
        "rec_rotate": "Bu anahtarı hemen döndür ve yeniden oluştur.",
        "rec_strengthen": "Daha uzun, rastgele bir değerle değiştir.",
        "rec_unique": "Her anahtar için ayrı bir değer kullan.",
        "entered": "girilen parola",
        "gen_title": "Üretilen parola",
        "gen_bits": "entropi: ~{bits} bit",
        "gen_note": "Bu parola yalnızca bu ekranda gösterilir, kaydedilmez.",
        "git_title": "Git geçmişinde .env dosyası bulundu",
        "git_file": "{path}: {n} commit'te", "git_tracked": "şu an da takip ediliyor",
        "git_removed": "sonradan silinmiş ama geçmişte duruyor",
        "git_advice": "Bu dosyalardaki tüm sırları döndür, dosyayı .gitignore'a ekle ve "
                      "geçmişten temizle (git filter-repo veya BFG).",
        "export_csv": "CSV indir", "export_json": "JSON indir",
        "privacy": "Parolanın kendisi hiçbir yere gönderilmez. Yalnızca SHA-1 hash'inin ilk 5 "
                   "karakteri Have I Been Pwned'a iletilir (k-anonymity). Parolalar kaydedilmez "
                   "ve raporlara yazılmaz.",
        "err_pick_file": "Bir .env dosyası seç.",
        "err_enter_password": "Bir parola yaz.",
        "err_no_env": "Proje klasöründe .env dosyası bulunamadı.",
        "err_max_entries": "En fazla {n} değer kontrol edilebilir.",
        "err_too_many_files": "En fazla {n} dosya seçilebilir.",
        "err_decode": "Dosya UTF-8 olarak okunamadı.",
        "err_network": "Sızıntı servisine ulaşılamadı. Bağlantını kontrol edip tekrar dene.",
        "err_unexpected": "Beklenmeyen bir hata oluştu.",
        "err_nothing": "Kontrol edilecek değer bulunamadı.",
        "err_git_missing": "Git bulunamadı. Git kurulu ve PATH içinde olmalı.",
        "err_not_repo": "Proje klasörü bir Git deposu değil.",
        "err_git_failed": "Git geçmişi okunamadı.",
        "err_file_too_big": "Dosya çok büyük (en fazla 256 KB ve {n} satır).",
        "rej_host": "Reddedildi: geçersiz Host başlığı ({host}). Yalnızca 127.0.0.1 veya localhost.",
        "rej_origin": "Reddedildi: Origin uyuşmuyor ({origin} / {host}).",
        "rej_cookie": "Reddedildi: tarayıcı oturum çerezini göndermedi. 127.0.0.1 için çerezlere izin ver.",
        "rej_token": "Reddedildi: oturum belirteci eski.",
        "rej_reopen": "Sayfayı yeniden aç",
        "rej_big": "Dosyalar çok büyük (toplam en fazla 1 MB).",
        "rej_generic": "İstek reddedildi.",
    },
    "en": {
        "tagline": "Check whether a password has appeared in known data breaches.",
        "tab_single": "Single password", "tab_upload": "Upload .env", "tab_local": "Project .env",
        "tab_git": "Git history", "tab_gen": "Generate",
        "ph_password": "Type the password",
        "hint_upload": "Pick one or more files (.env, .env.local, .env.production). Files are not stored.",
        "hint_local": "Every .env file in this folder is read: {path}",
        "hint_git": "Scans .env files and values in the Git history of: {path}",
        "menu_folder": "Project folder: {path}", "menu_web": "Open the web interface",
        "menu_web_status": "Web interface is running (127.0.0.1:{port})",
        "menu_cli": "Command-line mode", "menu_stop_web": "Stop the web server",
        "menu_folder_change": "Change project folder", "menu_lang": "Türkçe'ye geç",
        "menu_quit": "Quit", "menu_prompt": "Choice", "invalid": "Invalid choice.",
        "cli_title": "Command-line mode", "cli_single": "Check a single password",
        "cli_env": "Scan .env files in the folder", "cli_git": "Scan Git history",
        "cli_gen_random": "Generate a random password", "cli_gen_phrase": "Generate a word phrase",
        "cli_web": "Open the web interface", "cli_back": "Back to main menu",
        "press_enter": "Press Enter to continue...",
        "folder_prompt": "New project folder (leave empty to keep)",
        "folder_invalid": "Folder not found.",
        "web_started": "Web interface started. If the browser does not open, use this link:",
        "web_hint_stop": "Press Ctrl+C to stop.",
        "web_stopped": "Web server stopped.",
        "cli_close": "Close this window",
        "gui_folder": "Project folder", "gui_change": "Change…",
        "gui_web_title": "Web interface", "gui_web_off": "Stopped",
        "gui_web_on": "Running · 127.0.0.1:{port}",
        "gui_web_open": "Open in browser", "gui_web_stop": "Stop",
        "gui_copy_link": "Copy link",
        "gui_link_copied": "New sign-in link copied (valid 5 min, single use).",
        "gui_web_opened": "Web interface opened in the browser.",
        "gui_web_fail": "Could not start the web interface.",
        "gui_cli_title": "Command line",
        "gui_cli_hint": "Opens in a separate window. Closing it keeps this window open; reopen it as often as you like.",
        "gui_cli_open": "Open command line", "gui_cli_opened": "Command line opened in a new window.",
        "gui_cli_fail": "Could not open a command-line window.",
        "gui_lang": "Türkçe",
        "gui_quit_confirm": "The web server will stop too. Quit?",
        "gui_started": "WhoPass window opened. For the old text menu: WhoPass menu",
        "rej_auth": "Rejected: this page must be opened with the link WhoPass launched. "
                    "Restart the app and use the link it opens.",
        "rej_rate": "Too many requests. Wait a moment and retry.",
        "hint_gen": "If length is empty: 20 characters (random) or 8 words (phrase).",
        "gen_random": "Random password", "gen_phrase": "Word phrase", "gen_length_ph": "Length",
        "opt_skip": "Skip non-password keys (HOST, PORT, URL, USER…)",
        "btn_check": "Check", "btn_generate": "Generate and check",
        "sum_head": "{total} keys:", "sum_leaked": "{n} leaked", "sum_weak": "{n} weak",
        "sum_reused": "{n} reused", "sum_ok": "{n} clean", "sum_skipped": "{n} skipped",
        "b_leaked": "leaked {n} times", "b_weak": "weak", "b_reused": "reused",
        "b_ok": "clean", "b_skipped": "skipped",
        "s0": "Very weak", "s1": "Weak", "s2": "Fair", "s3": "Strong", "s4": "Very strong",
        "crack": "estimated time to crack: {time}",
        "dur_instant": "instantly", "dur_seconds": "{n} seconds", "dur_minutes": "{n} minutes",
        "dur_hours": "{n} hours", "dur_days": "{n} days", "dur_years": "{n} years",
        "dur_kyears": "{n} thousand years", "dur_myears": "{n} million years",
        "dur_forever": "billions of years",
        "issue_short": "shorter than 12 characters", "issue_common": "a very common password",
        "issue_repeat": "repeated characters", "issue_sequence": "sequential characters",
        "issue_keyboard": "keyboard pattern", "issue_single_class": "only one character type",
        "reused_with": "The same value is also used in: {keys}",
        "rec_rotate": "Rotate and regenerate this key right away.",
        "rec_strengthen": "Replace it with a longer, random value.",
        "rec_unique": "Use a separate value for every key.",
        "entered": "entered password",
        "gen_title": "Generated password",
        "gen_bits": "entropy: ~{bits} bits",
        "gen_note": "This password is shown only on this screen and is not stored.",
        "git_title": ".env files found in Git history",
        "git_file": "{path}: in {n} commits", "git_tracked": "still tracked today",
        "git_removed": "deleted later but still in history",
        "git_advice": "Rotate every secret in these files, add the file to .gitignore, and "
                      "purge it from history (git filter-repo or BFG).",
        "export_csv": "Download CSV", "export_json": "Download JSON",
        "privacy": "The password itself is never sent anywhere. Only the first 5 characters of "
                   "its SHA-1 hash go to Have I Been Pwned (k-anonymity). Passwords are not "
                   "stored or written to reports.",
        "err_pick_file": "Pick a .env file.",
        "err_enter_password": "Type a password.",
        "err_no_env": "No .env file found in the project folder.",
        "err_max_entries": "At most {n} values can be checked.",
        "err_too_many_files": "At most {n} files can be selected.",
        "err_decode": "The file could not be read as UTF-8.",
        "err_network": "Could not reach the breach service. Check your connection and retry.",
        "err_unexpected": "An unexpected error occurred.",
        "err_nothing": "No values to check.",
        "err_git_missing": "Git not found. Git must be installed and on PATH.",
        "err_not_repo": "The project folder is not a Git repository.",
        "err_git_failed": "Could not read Git history.",
        "err_file_too_big": "File is too large (256 KB and {n} lines at most).",
        "rej_host": "Rejected: invalid Host header ({host}). Only 127.0.0.1 or localhost.",
        "rej_origin": "Rejected: Origin mismatch ({origin} / {host}).",
        "rej_cookie": "Rejected: the browser did not send the session cookie. Allow cookies for 127.0.0.1.",
        "rej_token": "Rejected: stale session token.",
        "rej_reopen": "Reopen the page",
        "rej_big": "Files are too large (1 MB total at most).",
        "rej_generic": "Request rejected.",
    },
}


def t(lang: str, key: str, **kw) -> str:
    s = STR.get(lang, STR["tr"]).get(key) or STR["tr"][key]
    return s.format(**kw) if kw else s


def fmt_n(lang: str, n: int) -> str:
    s = f"{int(n):,}"
    return s.replace(",", ".") if lang == "tr" else s


def duration(lang: str, seconds: float) -> str:
    if seconds < 1:
        return t(lang, "dur_instant")
    if seconds < 60:
        return t(lang, "dur_seconds", n=int(seconds))
    if seconds < 3600:
        return t(lang, "dur_minutes", n=int(seconds // 60))
    if seconds < 86400:
        return t(lang, "dur_hours", n=int(seconds // 3600))
    years = seconds / 31_557_600
    if years < 1:
        return t(lang, "dur_days", n=int(seconds // 86400))
    if years < 1_000:
        return t(lang, "dur_years", n=int(years))
    if years < 1_000_000:
        return t(lang, "dur_kyears", n=int(years // 1_000))
    if years < 1_000_000_000:
        return t(lang, "dur_myears", n=int(years // 1_000_000))
    return t(lang, "dur_forever")


def summary(lang: str, report: dict) -> str:
    c = report["counts"]
    parts = [t(lang, f"sum_{s}", n=c[s]) for s in ("leaked", "weak", "reused", "ok", "skipped") if c[s]]
    return t(lang, "sum_head", total=report["total"]) + " " + ", ".join(parts)
