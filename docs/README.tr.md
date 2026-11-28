# WhoPass

**[English](README.md)** · Türkçe

Parolaların ve `.env` içindeki sırların veri sızıntılarında geçip geçmediğini kontrol eden, tamamen yerelde çalışan küçük bir araç. Web arayüzü ve komut satırı ile kullanılır. Türkçe ve İngilizce destekler.

Sızıntı verisi [Have I Been Pwned](https://haveibeenpwned.com/Passwords) (Pwned Passwords) servisinden gelir.

## Gizlilik: parolan nereye gidiyor?

Hiçbir yere gitmez. WhoPass **k-anonymity** yöntemini kullanır:

1. Parolanın SHA-1 hash'i bilgisayarında hesaplanır.
2. Hash'in yalnızca **ilk 5 karakteri** servise gönderilir.
3. Servis bu önekle başlayan tüm hash sonlarını döndürür, eşleşme senin bilgisayarında aranır.

Parolalar ekranda gösterilmez (üretici hariç), dosyaya kaydedilmez, loglanmaz ve raporlara yazılmaz.

## Kurulum

Python 3.9 veya üzeri gerekir. Git geçmişi taraması için bilgisayarda Git kurulu olmalıdır.

```bash
pip install -r requirements.txt
```

Bütün `.py` dosyaları aynı klasörde durmalıdır.

## Kullanım şekilleri

| Yol | Nasıl |
|---|---|
| **Uygulama penceresi (önerilen)** | `WhoPass.exe` ya da `python whopass.py`: pencereden web arayüzünü ve komut satırını açarsın. |
| Yalnızca web | `python app.py` ya da `WhoPass.exe web` |
| Yalnızca komut satırı menüsü | `WhoPass.exe cli-menu` (Başlat menüsünde "WhoPass (Komut satırı)") |
| Tek komut | `python cli.py ...` ya da `WhoPass.exe .env` |

## Uygulama penceresi

Argümansız çalıştırınca WhoPass penceresi açılır:

- **Web arayüzü:** "Tarayıcıda aç" web arayüzünü başlatır ve tarayıcıda açar. Sunucu pencere açık kaldığı sürece arka planda çalışır. "Kapat" sunucuyu durdurur. "Bağlantıyı kopyala" yeni bir tek kullanımlık giriş bağlantısını panoya kopyalar (5 dakika geçerli).
- **Komut satırı:** "Komut satırını aç" ayrı bir konsol penceresi açar: tek parola, `.env` dosyaları, Git geçmişi ve parola üretme. Konsolu kapatınca uygulama penceresi açık kalır, komut satırını istediğin kadar yeniden açabilirsin.
- **Proje klasörü:** "Değiştir…" ile seçilir. "Proje .env" ve "Git geçmişi" bu klasörde çalışır. Varsayılan, programı çalıştırdığın klasördür.
- **Dil:** Alttaki "English / Türkçe" düğmesi.
- **Çıkış:** Pencereyi kapatınca web sunucusu da kapanır (çalışıyorsa onay sorulur).

Terminalde argümansız `WhoPass` yazarsan pencere ayrı olarak açılır ve terminal hemen geri gelir. Eski metin menüsü için `WhoPass menu` yaz. Argüman verirsen pencere açılmaz: `WhoPass.exe web`, `WhoPass.exe .env`, `WhoPass.exe --git`.

## Web arayüzü

```bash
python app.py                 # geçerli klasör taranır
python app.py --dir C:\Projeler\benim-projem
python app.py --no-browser    # tarayıcıyı otomatik açma
```

Uygulama başlayınca tarayıcıda **tek kullanımlık bir bağlantı** açar (`http://127.0.0.1:5000/?k=...`). Bağlantı bir kez kullanılabilir ve 5 dakika geçerlidir. Menüden "Web arayüzünü aç" her seferinde yeni bir bağlantı üretir. Sayfa yalnızca bu bağlantıyla açılabilir, adresi elle yazarsan "Reddedildi" görürsün. Tarayıcı açılmazsa konsolda yazan bağlantıyı kopyala. 5000 portu doluysa boş bir port seçilir. Uygulama yalnızca bu bilgisayardan erişilebilir.

Sağ üstteki **TR / EN** bağlantısıyla dil değişir.

### Sekmeler

| Sekme | Ne yapar |
|---|---|
| **Tek parola** | Yazdığın tek parolayı kontrol eder. "Canlı kırmayı dene" ile 10 saniyelik gerçek bir kırma denemesi de yapabilirsin (aşağıya bak). |
| **.env yükle** | Bir ya da birkaç dosya seçersin (`.env`, `.env.local`, `.env.production`...). Dosyalar kaydedilmez, yalnızca bellekte okunur. |
| **Proje .env** | Proje klasöründeki tüm `.env*` dosyalarını okur (`.env.example`, `.sample`, `.template` hariç). |
| **Git geçmişi** | Projenin Git geçmişinde commit edilmiş `.env` dosyalarını, silinmiş olanlar dahil, tarar. |
| **Parola üret** | Rastgele parola ya da kelime ifadesi üretir ve sızıntıya karşı kontrol eder. |

### Sonuç durumları

| Durum | Anlamı |
|---|---|
| **sızmış** | Değer bilinen sızıntılarda geçiyor (kaç kez geçtiği yazar). Hemen değiştir. |
| **zayıf** | Sızmamış ama çok yaygın bir parola ya da tahmin edilmesi kolay. |
| **tekrar** | Aynı değer farklı adlı başka anahtarlarda da kullanılıyor. |
| **temiz** | Sızıntıda yok, zayıf değil, tekrar etmiyor. |
| **atlandı** | Parola olmadığı için kontrol edilmedi (aşağıya bak). |

Sonuçlar önem sırasına göre dizilir: sızmış, zayıf, tekrar, temiz, atlandı. Sorunlu satırların altında kısa bir öneri çıkar.

### Parola olmayan anahtarları atlama

`SMTP_HOST`, `SMTP_PORT`, `*_URL`, `*_USER`, `*_FROM`, `*_EMAIL`, `*_NAME`, `*_REGION`, `*_MODE` gibi **son parçası** parola olmayan anahtarlar, `NEXT_PUBLIC_*`, `*_SITE_KEY`, `*_PUBLISHABLE_KEY` gibi herkese açık anahtarlar ve `true`, `false`, `production`, `localhost` gibi değerler varsayılan olarak atlanır. Aksi halde `587` ya da `smtp.gmail.com` gibi sıradan değerler "sızmış" görünür.

Adında `PASS`, `SECRET`, `TOKEN`, `KEY`, `AUTH`, `PRIVATE` gibi bir parça geçen anahtarlar (`SUPPORT_TOKEN`, `DB_USER_PASSWORD`...) hiçbir zaman atlanmaz. `postgres://kullanici:parola@host` gibi bağlantı adreslerinde yalnızca içindeki parola kontrol edilir. `${DEGISKEN}` ifadeleri genişletilmez, olduğu gibi okunur. Kutucuğu kapatırsan her şey kontrol edilir. "Tek parola" modunda hiçbir şey atlanmaz.

## Canlı kırma denemesi

"Tek parola" sekmesindeki **Canlı kırmayı dene (10 sn)** düğmesi, yazdığın parolayı 10 saniye boyunca gerçekten kırmaya çalışır. Deneme sayısı, hız ve o an denenen tahmin canlı görünür. Saldırı sırası gerçek araçlara benzer:

1. **Yaygın parolalar ve değişkenleri:** `password`, `parola`, `qwerty`... büyük harf, leet (`p@ssw0rd`) ve `123`, `!`, yıl gibi eklerle.
2. **Kelime kalıpları:** kelimeler, iki kelimenin birleşimi, büyük harf, rakam ve sembol ekleri.
3. **Kaba kuvvet:** en küçük olasılık uzayından başlayarak (yalnızca rakam, küçük harf, harf + rakam, tüm klavye karakterleri).

Parola kırılırsa kaçıncı saniyede, kaçıncı denemede ve hangi yöntemle kırıldığı gösterilir. Kırılamazsa iki süre verilir: bu bilgisayarın hızıyla bütün olasılıkları denemek ve ekran kartlı bir saldırganla (saniyede 10 milyar deneme) kırmak. Ardından güç seviyesi ve sorunlar gelir. Saniyeler içinde kırılan bir parola, karakter çeşitliliği ne olursa olsun "çok zayıf" sayılır.

Deneme tamamen tarayıcıda çalışır. Parola hiçbir yere, WhoPass'ın kendi sunucusuna bile gönderilmez. Tarayıcıdaki denemeler hash hesaplamadan düz karşılaştırma yapar; gerçek saldırganların hızı hash algoritmasına göre değişir, bu yüzden ekran kartı süresi asıl ölçüdür.

## Güç analizi

Her değer için şunlar gösterilir:

- **5 çubuklu ölçer:** çok zayıf, zayıf, orta, güçlü, çok güçlü.
- **Entropi tahmini:** karakter çeşitliliği ve uzunluğa göre hesaplanır. Tekrar eden karakterler, ardışık diziler (`abc`, `123`) ve klavye dizilimleri (`qwerty`, `asdf`) puanı düşürür.
- **Tahmini kırılma süresi:** çevrimdışı ve hızlı bir hash saldırısında saniyede 10 milyar deneme varsayımıyla hesaplanır. Gerçek süre hash algoritmasına göre çok değişebilir, bu yüzden kaba bir gösterge olarak düşün.
- **Sorunlar:** 12 karakterden kısa, çok yaygın parola, tekrarlayan karakterler, ardışık karakterler, klavye dizilimi, tek tür karakter.

## Parola üretici

- **Rastgele parola:** büyük/küçük harf, rakam ve sembol içerir. Uzunluk 12 ile 64 arası, boşsa 20.
- **Kelime ifadesi:** `kelime-kelime-...-NN` biçiminde, 4 ile 10 kelime, boşsa 8 kelime (yaklaşık 68 bit). Hatırlaması kolaydır.

Üretim `secrets` modülüyle yapılır. Üretilen parola sızıntıya karşı kontrol edilir, sızmış çıkarsa yenisi üretilir. Parola yalnızca ekranda gösterilir, kaydedilmez.

## Git geçmişi taraması

Git geçmişinde commit edilmiş `.env` dosyalarını bulur, her commit'teki eski sürümlerini okur ve içindeki değerleri diğer taramalar gibi kontrol eder. Aynı değer birden çok commit'te geçiyorsa bir kez raporlanır. Sonuçta hangi dosyanın kaç commit'te geçtiği ve hâlâ takip edilip edilmediği de gösterilir.

Önemli: Bir sır Git geçmişine girdiyse dosyayı silmek yetmez. Sırrı döndür, dosyayı `.gitignore`'a ekle ve geçmişten temizle (`git filter-repo` veya BFG).

## Dışa aktarma

Web'de sonuç sayfasındaki **CSV indir** ve **JSON indir** bağlantılarıyla son raporu indirebilirsin. Raporlar parola içermez, yalnızca anahtar adı, kaynak dosya, durum, sızıntı sayısı, entropi, sorunlar ve öneri bulunur.

## Komut satırı

```bash
python cli.py                              # bulunduğun klasördeki .env* dosyaları
python cli.py .env .env.production         # belirli dosyalar
python cli.py --git                        # Git geçmişi (geçerli klasör)
python cli.py --git /yol/proje             # başka bir klasördeki depo
python cli.py --password                   # tek parolayı gizli sorarak kontrol et
python cli.py --generate                   # rastgele parola üret
python cli.py --generate phrase --length 8 # kelime ifadesi üret
python cli.py .env --format json           # json ya da csv çıktı
python cli.py .env --lang en               # İngilizce
```

| Seçenek | Açıklama |
|---|---|
| `--version` | Sürümü yazdır |
| `--git [DIR]` | Git geçmişini tara |
| `--password` | Tek parolayı ekranda göstermeden sor |
| `--generate [random\|phrase]` | Parola üret, yalnızca parolayı stdout'a yazar |
| `--length N` | Üretilecek parola/ifade uzunluğu |
| `--format text\|json\|csv` | Çıktı biçimi |
| `--lang tr\|en` | Dil |
| `--no-skip` | HOST, PORT, URL gibi anahtarları da kontrol et |
| `--strict` | Zayıf ve tekrar eden değerlerde de hata kodu dön |

### Çıkış kodları

| Kod | Anlamı |
|---|---|
| `0` | Sızmış parola yok |
| `1` | Sızmış parola var (`--strict` ile zayıf ve tekrar da sayılır) |
| `2` | Hata (dosya yok, ağ yok, Git yok...) |

CI'da kullanmak için örnek:

```bash
python cli.py .env.production --format json > whopass-report.json
```

Sızmış parola varsa komut `1` ile çıkar ve pipeline başarısız olur.

## Windows: exe ve kurulum dosyası

Windows'ta `build.bat` (ya da `.\build.ps1`) çalıştırınca derleme otomatik yapılır. Python 3.9+ kurulu olmalıdır.

```powershell
.\build.bat                  # dist\WhoPass\WhoPass.exe + installer\WhoPass-Setup-1.4.0.exe
.\build.bat -OneFile         # tek dosya: dist\WhoPass.exe (taşınabilir)
.\build.bat -NoInstaller     # kurulum dosyasını atla
```

- **Kurulum dosyası** (`WhoPass-Setup-<sürüm>.exe`) için [Inno Setup 6](https://jrsoftware.org/isinfo.php) gerekir. Yoksa betik uyarır; `winget install JRSoftware.InnoSetup` ile kurabilirsin.
- Kurulum yönetici yetkisi istemez (kullanıcı klasörüne kurar). İsteğe bağlı olarak masaüstü kısayolu ve PATH ekleme seçenekleri sunar. PATH eklenirse yeni bir terminalde `WhoPass` yazman yeterli olur. Başlat menüsünde "WhoPass" (menü) ve "WhoPass (Web arayüzü)" kısayolları oluşur. Kaldırma işlemi PATH kaydını da siler.
- **Tek dosya exe** başlarken kendini geçici klasöre açar, bu yüzden biraz yavaş açılır ve antivirüsler bazen yanlış alarm verir. Kurulum dosyası (klasörlü sürüm) bu açıdan daha sorunsuzdur.
- Betik sonunda exe ve kurulum dosyasının **SHA-256** özetini yazar. Dosyayı paylaşırsan özeti de ver, alan kişi `Get-FileHash` ile doğrulayabilir.
- İndirilen imzasız exe'lerde Windows SmartScreen "bilinmeyen yayıncı" uyarısı verebilir. Bunu kaldırmak için kod imzalama sertifikası gerekir.
- Derlenen exe'yi başka bir Windows bilgisayarda çalıştırmak için Python kurmak gerekmez.

## İndirme sayfası ve sürüm yayınlama

`docs/index.html` projenin açılış sayfasıdır (GitHub Pages, build adımı yok). "İndir" düğmesi işletim sistemini tanır, sürümü ve dosya boyutlarını GitHub API'den alır, paket seçtirip (kurulum / taşınabilir) son sürümden indirir. API'ye ulaşılamazsa `releases/latest/download/<dosya>` bağlantısıyla yine çalışır.

**Bir kerelik ayar:** Settings → Pages → Source: *Deploy from a branch*, Branch: `main`, klasör: `/docs`. Sayfa `https://yakupakn.github.io/WhoPass/` adresinde yayınlanır.

**Yeni sürüm çıkarmak:**

1. `core.py` içindeki `VERSION` ve `installer.iss` içindeki `AppVersion` değerini artır (ör. `1.3.1`).
2. Sürüm açıklamasını `surumler/v1.3.1.md` dosyasına yaz (isteğe bağlı; yoksa commit listesi kullanılır).
3. Commit'le, push'la, sonra etiketi oluşturup gönder (Release'i GitHub'da elle açma, iş akışı açar):
   ```bash
   git add -A
   git commit -m "1.3.1"
   git push
   git tag v1.3.1
   git push origin v1.3.1
   ```
4. `.github/workflows/release.yml` Windows'ta derler ve şu dosyaları GitHub Releases'e yükler:
   `WhoPass-Setup-windows-x64.exe`, `WhoPass-portable-windows-x64.exe`, `SHA256SUMS.txt`.

Etiket ile `VERSION` uyuşmazsa iş akışı durur. Dosya adlarını değiştirirsen `docs/index.html` içindeki `PAKETLER` listesini de güncelle.

## Güvenlik önlemleri

Web arayüzü yalnızca `127.0.0.1` üzerinde çalışır ve şu korumalara sahiptir:

- **Başlatma belirteci:** Sayfa yalnızca uygulamanın açtığı rastgele bağlantıyla açılır. Aynı bilgisayardaki başka kullanıcı ya da program porta bağlansa bile içeri giremez. Belirteç giriş yapıldıktan sonra adres çubuğundan kaldırılır ve sunucu istek adreslerini loglamaz.
- **İstek sınırı:** Dakikada en fazla 60 form gönderimi.
- **Oturum süresi:** 4 saat.
- **CSRF belirteci ve Origin kontrolü:** Başka bir site, senin adına form gönderemez.
- **Host kontrolü:** Yalnızca `127.0.0.1` ve `localhost` kabul edilir (DNS rebinding koruması).
- **Güvenlik başlıkları:** sıkı CSP, `X-Frame-Options`, `nosniff`, `Referrer-Policy: same-origin`, `no-store`.
- **Sınırlar:** toplam yükleme 1 MB, dosya başına 256 KB ve 2000 satır, en fazla 10 dosya, en fazla 200 değer, değer başına 256 karakter. Git taramasında en fazla 50 dosya, dosya başına 200 commit ve toplam 1000 değer; sınırı aşan eski sürümler atlanır.
- **Çerez:** `HttpOnly` ve `SameSite=Strict`.
- **Hata mesajları:** Ham hata metni ekrana basılmaz. `Server` başlığı sürüm bilgisi vermez.
- **Servis yanıtı:** Sızıntı servisinin yanıtı 2 MB ile sınırlıdır, bozuk satırlar yok sayılır, TLS sertifikası doğrulanır.
- **Git:** Depo yapılandırmasındaki komutların çalışmasını engelleyen ayarlarla (`core.fsmonitor=false`, pager kapalı, etkileşimsiz) çalıştırılır.

Bu uygulama bir sunucuya açılmak için tasarlanmadı. `host` değerini `127.0.0.1` dışında bir şeye çevirme.

## Sorun giderme

| Mesaj | Ne yapmalı |
|---|---|
| "geçersiz Host başlığı" | Uygulamayı `127.0.0.1` ya da `localhost` ile aç. |
| "oturum çerezini göndermedi" | Tarayıcıda `127.0.0.1` için çerezlere izin ver. |
| "oturum belirteci eski" | Uygulama yeniden başlatıldı ya da sayfa eski kaldı. Adres çubuğundan sayfayı yeniden aç (F5 yerine). |
| "Sızıntı servisine ulaşılamadı" | İnternet bağlantını kontrol et. Servis `api.pwnedpasswords.com` adresidir. |
| "Git bulunamadı" | Git'i kur ve PATH'e ekle. |
| "Proje klasörü bir Git deposu değil" | Programı bir Git deposunun içinde çalıştır ya da menüden/`--dir` ile proje klasörünü seç. |
| "Reddedildi: bu sayfa WhoPass'ın açtığı bağlantıyla açılmalı" | Adresi elle yazma. Uygulamayı yeniden başlat ve açılan (ya da konsolda yazan) bağlantıyı kullan. |
| "Çok fazla istek" | Bir dakika bekle. |

## Sınırlamalar

- "Temiz" sonucu parolanın güvenli olduğu anlamına gelmez, yalnızca bilinen sızıntılarda görülmediğini söyler.
- Kırılma süresi bir tahmindir, kesin değer değildir.
- Parola olmayan anahtar tespiti anahtar adına ve bazı bilinen değerlere dayanır. Ters bir durum fark edersen `--no-skip` ya da arayüzdeki kutucuk ile her şeyi kontrol edebilirsin.
- Oturum çerezi `127.0.0.1` adresindeki diğer portlara da gönderilir (tarayıcılar çerezleri porta göre ayırmaz). WhoPass açıkken aynı tarayıcıda güvenmediğin yerel sunucuları açma. Çerez yalnızca o çalıştırma boyunca geçerlidir.
- Kelime ifadesi üreticisi yaklaşık 200 kelimelik küçük bir liste kullanır, güvenliği kelime sayısıyla sağlar. Daha yüksek entropi için daha fazla kelime seç.

## Proje yapısı

```
whopass.py            Tek giriş noktası: pencere, menü, web ve komut satırı (WhoPass.exe)
gui.py                Uygulama penceresi (tkinter)
app.py                Web arayüzü (Flask)
cli.py                Komut satırı
core.py               Sızıntı kontrolü, güç analizi, tarama, Git, üretici, dışa aktarma
i18n.py               Türkçe/İngilizce metinler ve biçimlendiriciler
kirici.py             Canlı kırma denemesi (tarayıcıda çalışan betik)
requirements.txt      Çalışma bağımlılıkları
build.bat / build.ps1 exe ve kurulum dosyası derleme betiği (Windows)
installer.iss         Inno Setup kurulum betiği
assets/whopass.ico    Uygulama simgesi
docs/                 Açılış ve indirme sayfası (GitHub Pages)
.github/workflows/    Etiketle otomatik derleme ve sürüm yayınlama
surumler/             Sürüm açıklamaları (v1.4.0.md ...), Releases sayfasına otomatik konur
```

## Lisans

[MIT](LICENSE). Dilediğin gibi kullanabilir, değiştirebilir ve dağıtabilirsin.
