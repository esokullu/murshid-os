# Murshid OS 0.2.4 derleme ve sınama

## Yerel çıktılar ve isteğe bağlı test makineleri

| Dosya | İçerik |
| --- | --- |
| `output/Murshid OS ARM64 Fast.utm` | Apple Silicon’da çekirdek ve küçük bir initramfs ile doğrudan açılış. Tek salt okunur VirtIO aygıtında SquashFS. |
| `output/Murshid OS ARM64.utm` | İsteğe bağlı ARM64 UEFI test makinesi. VirtIO SCSI optik sürücü. |
| `output/murshid-os-0.2.4-arm64.iso` | Debian 13 arm64, GRUB ve UEFI için `BOOTAA64.EFI`. |
| `output/SHA256SUMS-arm64`, `output/packages-arm64.tsv` | ARM64 kalıbının özeti ve Debian paket listesi. |
| `output/Murshid OS.utm` | İsteğe bağlı x64 BIOS test makinesi. IDE optik sürücü. |
| `output/murshid-os-0.2.4-amd64.iso` | Debian 13 amd64, GRUB, Linux 6.12, Fast USB ve Debian live-boot uyumluluk yolu. |
| `output/SHA256SUMS` | ISO için SHA-256 özeti. |
| `output/packages-amd64.tsv` | Debian paketleri ve sürümleri. Hermes ve Companion ayrı eklenir. |

Makinelerin her birinde 4 sanal çekirdek, VirtIO ekran, yazılımsal çizim ve ağ için NAT var. Fast sürümüne 6 GiB, ISO’dan açılan diğer iki sürüme 8 GiB RAM ayrıldı. ISO’ları proje dizininden doğrulayabilirsin.

```sh
(cd output && shasum -a 256 -c SHA256SUMS-arm64)
(cd output && shasum -a 256 -c SHA256SUMS)
```

## Hızlı açılış

- **ARM64 Fast** için [make-fast-utm](scripts/make-fast-utm) ISO özetini doğrular. Ardından Linux çekirdeğini, dar kapsamlı initramfs dosyasını ve SquashFS’i UTM paketine yerleştirir. [Başlangıç betiği](fast/init) salt okunur VirtIO aygıtı `/dev/vda` üzerinden açılır. UEFI ve GRUB adımları atlanır.
- **x64 USB** için [GRUB menüsü](iso/boot/grub/grub.cfg) bir saniye sonra küçük [USB initramfs](scripts/usb-initrd) dosyasını yükler. [USB başlangıç betiği](usb/init) USB veri yolundaki diskleri tarar. ISO9660 ortamındaki kalıp kimliğini kontrol edip sıkıştırılmış dosya sistemini salt okunur bağlar. Kalıp kimliği farklı bir sürümün yanlışlıkla seçilmesini önler. İmza doğrulaması yapmaz. Uyumlu olmayan donanım için GRUB’da **Live session (Compatibility mode)** ve **Diagnostic boot** seçenekleri bulunur. **Debug session** girişleri masaüstünün hatalarını ekrana yazar ve oturum kapanınca kabuk açar. Günlük `$XDG_RUNTIME_DIR/murshid-os-desktop.log` dosyasındadır.

**x64 donanım desteği** için [ek paketler](packages-amd64.list) Debian main ve non-free-firmware depolarından kurulur. Intel, AMD, NVIDIA (nouveau), Wi-Fi, Ethernet, Bluetooth ve ses için firmware kalıpta bulunur. Destek çekirdek ve aygıt modeline bağlıdır. DRM kartı 10 saniye içinde oluşmazsa sistem tanılama oturumuna geçer. `lspci -nnk` ve `lsusb` çevrimdışı kullanılabilir. Paket listesi değişince tam derleme gerekir. `scripts/repack-iso` yalnızca mevcut kalıbın paketlerini kullanır.
- Her iki canlı açılışta da RAM üzerinde OverlayFS kullanılır. [Karşılama servisi](overlay/usr/local/bin/murshid-os-start) kullanıcı oturumunda yerel bir port açar. Hermes yalnızca kullanıcı istediğinde başlar. Çevrimdışı kontroller için PyYAML ile `python3 scripts/test-welcome.py` ve Playwright ile `node scripts/test-welcome.cjs` çalıştır.

## Karşılama ve kalıcı kurulum

Dil listesi Debian’ın `/usr/share/i18n/SUPPORTED` dosyasındaki UTF-8 satırlarından alınır. [Karşılama çevirileri](overlay/usr/share/murshid-os/messages.json) 30 dilde 31 metin kümesi içerir. Çince için Tayvan ve Hong Kong geleneksel yazıyı kullanır. Çevirisi olmayan seçenekler İngilizce gösterilir. Seçilen yerel ayar `localedef` ile kullanıcı dizininde hazırlanır. Klavye düzenleri sistemin XKB listesinden gelir. Seçilen düzeni [klavye betiği](overlay/usr/local/bin/murshid-os-keyboard) labwc üzerinden uygular.

[Companion yaması](companion/welcome.patch) yerel model, abonelik ve Compass ekranlarını doğrudan açar. [Karşılama sayfası](overlay/usr/share/murshid-os/app.js) Companion erişim anahtarını almaz. Hermes kişisel profili ile bilgisayarın `murshid-computer` profili ayrıdır. Bilgisayar profili yalnızca Companion’ın sunduğu modellerden birini seçebilir.

x64 canlı kalıbında `murshid-os-install`, [Calamares yapılandırmasını](overlay/etc/calamares/settings.conf) başlatır. Kurulumu sınamak için yalnızca silinebilen boş bir sanal diski ve salt okunur ISO’yu bağla. Kurulum kaynağının hedef diskler arasında görünmediğini kontrol et. Kurulumdan sonra ISO’yu ayır, seçtiğin hesapla giriş yap ve `murshid-os-check` çalıştır. Kök bölüm ext4 olmalı. Canlı hesabın otomatik girişi ve kurulum için verilen sudo izni kalkmış olmalı. ARM64 canlı kalıbında diske kurulum yok.

## Klavye odağı

[build-labwc](scripts/build-labwc) her mimari için ayrı bir Debian derleme ortamında labwc 0.8.3-1 kaynaklarını doğrular ve [odak yamasını](labwc/murshid-focus.patch) uygular. Kalıba kurulan paket `0.8.3-1+murshidos1` sürümüdür. Değişikliği mevcut bir paketleyiciye aktarmak için önce bu paketi güncellemek gerekir. Paketleme betiği eski labwc sürümünü kabul etmez.

labwc önce normal çalışma alanında odak alabilen üst pencereyi arar. Bu arama boşsa görünür ve her zaman üstte tutulan bir pencereye öncelik verir. Son seçenek, alttaki `murshid` uygulamasının `Murshid OS` başlıklı ana penceresidir. Küçültülmüş pencereler geri açılmaz. Odak değişikliği pencere yöneticisinin kendi olayında gerçekleşir.

[test-live.py](scripts/test-live.py) iki Terminal açar. Önce birinin, sonra diğerinin kapandığı durumda odak sırasını kontrol eder. UTM’de üretim paketinden ayrı sanal makinelerde `exit`, Ctrl+D, Alt+F4, Ctrl+T ve önceden küçültülmüş pencereyle de deneme yapıldı.

## Masaüstü için tarayıcı uyarlaması

[refresh-image](scripts/refresh-image) iki mimaride de Murshid 0.3.0 önizlemesini ve WebBrain 58.4.0 uzantısını [sabitlenmiş Git sürümünden](browser/webbrain-revision) alır. [desktop-asar.cjs](scripts/desktop-asar.cjs) yayımlanmış 0.2.1 Linux arşivinin SHA-256 özetini, Electron sürümünü ve uygulama bağımlılıklarının uyumunu doğrular. Bağımlılıkları korur, uygulamayı ve simgeleri kaynak koddan yeniler, [masaüstü](browser/murshid-os.patch) ve [ağ ayarları](browser/network-settings.patch) yamalarını uygular ve JavaScript dosyalarını denetler. Debian paket listesi taban paketin sürümünü, tarayıcının Hakkında ekranı çalışan uygulamanın sürümünü gösterir.

WebBrain uzantısı `app.asar` dışında yer alır. Paketleyici her çalıştığında uzantının tamamını aynı kaynaktan yeniler. Böylece kurulum panelindeki kaydırma düzeltmesi ve tarayıcının Easel notları için gereken `murshid-notes.html` birlikte gelir.

[Cihaz kimliği yaması](browser/webbrain-device.patch) canlı profilde rastgele bir UUID v4 üretir. Aynı donanım ayarlarıyla açılan sanal makinelerin abonelik paylaşmasını önler. [Profil testi](scripts/test-device.cjs) eşzamanlı ilk açılışı, uzantının yeniden yüklenmesini, eski kimliğin değişmesini ve profillerin ayrılığını denetler. Murshid yalnızca varsayılan profilden Companion’a kimlik iletir.

Kısa ekranlarda denemek için WebBrain panelini açıp **Choose a model** adımına ilerle. Tercihleri iki parmakla veya Page Down ile kaydırırken **Back** ve **Start** görünür kalmalı. Tüm tercihler zaten görünüyorsa paneli daraltarak tekrar dene. Kaydırma yönünü işletim sistemi belirler.

Bir kalıp hazırladıktan sonra `node scripts/test-windows.cjs arm64` veya `node scripts/test-windows.cjs amd64` ile pencereleri özgün sürümle karşılaştırabilirsin. İki kalıp da varsa mimari belirtmeden çalıştırabilirsin.

Linux’ta `--murshid-os` ile açılan varsayılan profilin ilk normal penceresi **Murshid OS** başlığını alır. [labwc](overlay/etc/xdg/labwc/rc.xml) yalnızca bu pencereyi çalışma alanına büyütür ve aşağıda tutar. Waybar, oturum başlığı ve görev çubuğu bu pencereden bağımsızdır. Logoya sol tık [karşılama sayfasını](overlay/usr/local/bin/murshid-os-start) yeni sekmede açar. Sağ tık ve Ctrl+Alt+B [masaüstünü gösterir](overlay/usr/local/bin/murshid-os-focus). Her iki durumda da diğer pencereler küçülür. [Waybar](overlay/etc/xdg/waybar/config.jsonc) bu pencerelerin her biri için ayrı bir düğme gösterir. [Denetleyici](overlay/usr/local/bin/murshid-os-desktop) tek örnek kilidi kullanır ve tarayıcı sonlanırsa artan bekleme süresiyle yeniden dener. Diğer profiller ve ek pencereler kendi kapatma düğmelerini korur. Tarayıcı içinde kota düğmesi OS modunda gizlenir.

## Baştan derleme

Mac üzerinde Docker Desktop, git, curl, shasum, Go 1.26 araç zinciri, Node.js, Python 3 ve uv kullanılır. Docker hedef mimaride Linux konteyneri çalıştırabilmeli. Debian paketleri ve sabitlenmiş araçlar ilk derlemede indirilir.

WebBrain deposu varsayılan olarak kardeş `../webbrain2` dizininde aranır. Başka bir kopya için `WEBBRAIN_DIR` verilebilir. [build-companion](scripts/build-companion) betiği [Companion 0.8.0 kaynaklarını](https://github.com/webbrain-one/webbrain/commit/470b72274e1bf7d768c97047ddb821589a97a8a3) geçici dizine çıkarır. Sırayla [Hermes menüsü](companion/hermes-tray.patch), [Compass planı bağlama](companion/compass-connect.patch), [Pi için Compass Light](companion/pi-light.patch), [karşılama](companion/welcome.patch), [ilk bağlantı](companion/first-link.patch) ve [Linux menüsü](companion/linux-tray.patch) yamalarını uygular. `0.8.0-murshid-os` sürüm eki bağımsız uygulamanın otomatik güncelleyicisini devre dışı tutar. Node.js, `@electron/asar` modülünü `apps/murshid` dizininden veya bu projenin bağımlılıklarından çözebilmeli.

Waybar sol tıkta [GTK menüsünü](overlay/usr/local/lib/murshid-os/companion-menu) açar. Sağ tık menüsü DBusMenu üzerinden gelir. GTK yardımcısı kurulu değilse Companion ana menüyü de DBusMenu üzerinden sunar. Profil değişikliklerini dosya sistemi bildirimleriyle izler. Dakikalık kontrol bildirim gelmediğinde de listeyi günceller. Profil listesi için paketteki Hermes’in `list_profiles(lazy_skill_count=True)` çağrısı kullanılır. Bu çağrı kullanılamıyorsa Companion `hermes profile list` komutunu dener.

`TEST_COMPANION=1 ARCH=arm64 scripts/build-companion` komutu Go testlerini, [menü güncelleme testini](scripts/test-companion-menu.py) ve [çevrimdışı panel testini](scripts/test-compass.cjs) çalıştırır. Panel testi için bu projede veya `WEBBRAIN_DIR` altında Playwright ve onun Chromium tarayıcısı kurulu olmalı. Türkçe ve İngilizce panellerde hesap bağlantısı, iptal, plan değişimi ve Light ile ücretli planların ayrı paylaşım izinleri örnek verilerle sınanır. Komuta `WB_TEST_PIWEB_TOOLS=1` eklenirse test Pi Web’i indirip geçici profilde gerçek bir araç çağrısı çalıştırır. Model yanıtını yerel test sunucusu üretir.

### Murshid OS ile bağımsız Companion arasındaki ayrım

`--murshid-os` Murshid tarayıcısının masaüstü davranışını seçer. Companion tarafında ayrım derleme sırasında yapılır. OS betiği yukarıdaki yamaları geçici kaynak kopyasına uygular. Bağımsız Companion bu yamaları içermez.

Pi kurulumu [imaj hazırlanırken](scripts/install-pi) yapılır. [Sabitlenmiş npm bağımlılıkları](pi/package-lock.json) ile Pi 1.12.0 ve Pi Web 0.26.1 aynı `node_modules` dizinini kullanır. Paketleyici kendi işlemcisinde `npm ci --ignore-scripts` çalıştırır ve hedef Linux mimarisine uygun modülleri seçer. Node.js 24.24.0 arşivinin SHA-256 özeti ve Pi Web başlatıcısı Companion’ın beklediği değerlerle karşılaştırılır. Özel Node.js yalnızca Pi komutlarının ve onların başlattığı süreçlerin arama yoluna eklenir. Debian paketleri `ripgrep` ve `fd-find` dosya aramaları için kurulur.

[Oturum başlangıcında](overlay/etc/xdg/labwc/autostart) Companion’ın `runtimes/developer-ide` dizini `/opt/murshid-os/developer-ide` dizinine bağlanır. Ayar dosyası yoksa `developer_ide` ve `serve_compass_on_first_link` etkinleştirilir. Companion her açılışta kendi anahtarlarını üretir. Pi Web hazır bekler ve kullanıcı üst çubuktan **Pi Web** veya Companion menüsünden **Developer IDE** seçtiğinde çalışır. Bu yöntem bağımsız Companion’ın ilk kurulum davranışını korur.

[Terminal başlatıcısı](overlay/usr/local/bin/pi) yeni oturumda `pi` ve `pi-web` için Companion’ın `~/.local/share/webbrain-companion/developer-ide/agent` profilini seçer. Kişisel `~/.pi/agent` dizini, `PI_CODING_AGENT_DIR` ve `--agent-dir` seçimleri önceliklidir. Companion, Pi Web kapalıyken de yerel model listesini eşitler. Light varsa ve kayıtlı bir seçim yoksa `webbrain-companion/compass` varsayılan olur. [Çevrimdışı Pi testi](scripts/test-pi.py) geçici profillerde gerçek terminal istemcisinin seçtiği modeli denetler.

### Compass Light erişimi

OS sürümü `/usage` ve sohbet isteklerinde aynı cihaz kimliğini, `X-WebBrain-Client: companion` ve `X-WebBrain-Platform: murshid-os` başlıklarını gönderir. Platform başlığı istemcinin beyanıdır. İzni ve kota sınırını Cloud denetler. Ücretsiz oturumda yalnızca Murshid’in paylaştığı canlı cihaz kimliği için `/usage` yanıtında `tier: "free"` ve `companion_light_allowed: true` birlikte gelirse Light otomatik açılır. Bu izin mevcut Cloud sürümünde yoktur. Sunucunun ayrıca bu oturumun `webbrain-cloud 1.0` isteklerini aynı haftalık kotadan karşılaması gerekir.

Light açıkken yerel proxy sadece `compass` modelini yayımlar ve Max dahil diğer model isteklerini iletmeden reddeder. Paylaşım kapatılırsa, cihaz değişirse, ağ erişimi açılırsa veya izin yenilenemezse Light durur. `paid` ve `plus` için ayrı paylaşım izni gerekir. Yeni OS profilinde ilk cihaz bağlantısı bu izni açar. Kullanıcı kapatırsa aynı cihazın yeniden bağlanması izni açmaz. Cihaz değişince izin sıfırlanır. Ücretli plan doğrulanmadan veya ağ erişimi açıkken ücretli modeller sunulmaz.

### Derleme komutları

WebBrain kopyası olmayan bir makinede proje dizininde şu hazırlığı yapabilirsin. Derlemeye aynı kabukta devam et.

```sh
export WEBBRAIN_DIR="$PWD/.work/webbrain"
git init -q "$WEBBRAIN_DIR"
git -C "$WEBBRAIN_DIR" fetch --depth=1 https://github.com/webbrain-one/webbrain.git 470b72274e1bf7d768c97047ddb821589a97a8a3 "$(cat browser/webbrain-revision)"
npm install --prefix . --no-save --package-lock=false --ignore-scripts @electron/asar@3.4.1
```

Apple Silicon için proje dizininde ARM64 seç.

```sh
ARCH=arm64 ./build.sh
scripts/make-fast-utm
python3.11 scripts/make-utm.py --arch arm64
```

UTM şablonu uygulamanın `edk2-arm-vars.fd` dosyasını kullanır. UTM başka yerdeyse `--utm /yol/UTM.app` ekle. Paketleyici var olan sanal makinenin üzerine yazmaz. UEFI ve BIOS test paketlerinde birer ISO kopyası vardır. Fast paketi kendi çekirdeğini ve SquashFS kopyasını kullanır. Dışarıdaki ISO’yu tekrar üretmek açık makineyi değiştirmez.

[ARM64 paketleyici](scripts/murshid-arm64) Murshid 0.2.1’in yayımlanmış Debian paketinden mimariden bağımsız uygulama arşivini, WebBrain uzantısını, masaüstü dosyalarını ve kurulum betiklerini alır. [Electron 45.2.3](https://github.com/electron/electron/releases/tag/v45.2.3), Blood 0.1.10 ve Companion için Linux ARM64 çalıştırılabilir dosyalarını kullanır. ELF mimari kontrolünden geçen yerel Debian paketinin sürümü `0.2.1+murshid-os1` olur.

Intel ve AMD için varsayılan hedef amd64’tür.

```sh
TEST_LIVE=1 ./build.sh
python3.11 scripts/make-utm.py
```

[build.sh](build.sh) Murshid ve uv indirmelerinin özetini, Hermes sürümünün Git kimliğini kontrol eder. Derlemede özel kullanıcı dizinleri bağlanmaz. Hermes’in Webapp paketi ayrı bir geçici kullanıcı dizininde hazırlanır. Kaynak ağacından yalnızca Git arşivi ve derlenmiş Webapp aktarılır. Linux bağımlılıkları hedef platformda kurulur. [export-root](scripts/export-root) derleme günlüklerini, önbellekleri, geçici dosyaları ve makine kimliğini ayıklar. Kalıp [overlay](overlay) ve [iso](iso) dizinleriyle tamamlanır. Debian depoları zamanla güncellendiği ve dosya tarihleri değiştiği için iki derlemenin özeti değişebilir.

`TEST_LIVE=1` isteğe bağlıdır. [test-live.py](scripts/test-live.py) aynı ISO’yu iki kez, ağ kartı ve yazılabilir disk olmadan geçici QEMU makinelerinde açar. Tek karşılama sekmesini, kapalı Hermes portlarını, klavye geçişini, servisleri ve RAM katmanını kontrol eder. İlk oturumda kullanıcı, Murshid, Companion ve Murshid OS dizinlerine dört küçük işaret yazar. Gücü kapatıp tekrar açınca bu dosyaların bulunmadığını sınar. Bu sınama kullanıcının UTM makinesine erişmez. Ayrıca Terminal’i açar, logoya tıklar, karşılama sayfasının yeni sekmede açıldığını doğrular ve üst çubuktan aynı Terminal sürecini geri getirip küçültür. Son olarak pencereyi kapatır ve masaüstünün küçültme sonrasında geri geldiğini doğrular.

Aynı ISO’yu sanal USB olarak iki firmware ile test etmek için QEMU, SeaBIOS ve OVMF bulunan Linux paketleyicisinde şu komutu çalıştırabilirsin. [test-live.py](scripts/test-live.py) ve [test-pi.py](scripts/test-pi.py) dosyaları birlikte `/tmp` altında olmalı.

```sh
python3 /tmp/test-live.py /murshid-os.iso --usb both
```

`--usb bios` ve `--usb uefi` seçenekleri her yolu ayrı test eder. `--optical-once` uyumluluk yolunu bir kez çalıştırır. `--debug-dir` yalnızca geçici ve çevrimdışı test makinesinde seri günlük ve ekran görüntüsü kaydeder.

`KEEP_BUILD=1` ile konteynerleri koruyup bildirilen ARCH ve PACKER değerleriyle `scripts/refresh-image` çalıştırabilirsin. Bu komut Companion’ı yeniden derler. Tam derlemede `build.sh`, aynı adımı daha önce tamamladığından `--from-guest` ile hazır dosyayı kullanır. İki yolda da Murshid’in yedek kopyası ve `/usr/local/bin/webbrain-companion` aynı dosyaya bağlıdır. Silinen dosyalar, Linux paketleri veya Hermes sürümü değişince tam derleme gerekir. Normal derleme kendi konteynerlerini durdurup kaldırır.

[make-utm.py](scripts/make-utm.py) yeni bir paket oluşturur. Mevcut VM’nin üstüne yazmaz. ISO’yu güncellemek için önce VM’yi tamamen kapat. Paket içindeki `Data/murshid-os-0.2.4-amd64.iso` dosyasını yeni kalıpla değiştir. Kaydedilmiş oturumu geri yüklemek eski durumu korur.

## Çalışan sistemde kontrol

Hermes açıldıktan sonra terminalde `murshid-os-check --webapp` çalıştır. Temel masaüstünü gateway’den bağımsız sınamak için `murshid-os-check` yeterlidir. Komut kimlik bilgilerini veya giriş bağlantısını yazdırmaz. Mac’ten [check-utm](scripts/check-utm) çalıştırırsan [utmctl](https://docs.getutm.app/scripting/scripting/) üzerinden aynı kontroller yapılır. Ek olarak işlemci mimarisi doğrulanır ve Murshid’in içinden Blood ile örnek bir HTML dosyası çevrimdışı işlenir. Açık olan makinenin satırını seç.

```sh
ARCH=arm64 DIRECT=1 scripts/check-utm
ARCH=arm64 scripts/check-utm
ARCH=amd64 scripts/check-utm
```

## 0.2.4 sesli giriş

WebBrain'in yüzen kutusundaki mikrofon, Electron 45'in yerleşik `offscreen` belgesinde ses akışı isterken Linux tarayıcı sürecini sonlandırıyordu. Masaüstü gözetmeni tarayıcıyı yeniden açıyordu. [Paketleyici](scripts/pack) yalnızca kalıptaki WebBrain kopyasının manifestinden `offscreen` iznini kaldırır. Böylece Murshid'in mevcut `app/crx/preload-pre.js` ve `app/crx/bridge.js` kodu aynı API'yi gizli bir tarayıcı penceresinde sağlar. Mikrofon izin denetimleri değişmez.

[Çevrimdışı x64 denemesi](docs/tests/microphone-0.2.4-x64-bios.txt) için sanal USB'yi BIOS ile açtık. Geçici bir profilde `--use-fake-device-for-media-stream` ile başlatılan Murshid'de tek bir localhost sekmesi aç. Araç çubuğundan WebBrain'i seç, yüzen kutudaki mikrofonu başlat, dinleme göstergesi geldiğinde **Cancel** ile durdur ve tekrarla. Sekme sayısı bir kalmalı ve tarayıcı yeniden başlamamalı. Bu test fiziksel mikrofonu veya konuşma tanımayı kapsamaz.

## 0.2.3 kısayol rehberi, ortak Hermes oturumu ve dosya yöneticisi

`python3 scripts/test-shortcuts.py` rehberdeki tuşları labwc ve Waybar ayarlarıyla karşılaştırır. `python3 scripts/test-welcome.py` ile `node scripts/test-welcome.cjs` karşılama sayfasındaki düğmeyi ve Hermes profil seçimini sınar.

Masaüstünde **Kısayolları öğren** kartına tıkla. Esc ile kapatıp Super+K ile tekrar aç. Üst çubuktan ilk kez terminal açtığında Alt+T ipucu kısa süre görünmeli ve imleç terminalde kalmalı. İkinci denemede ipucu görünmemeli. Görülen ipuçları kullanıcıya özel `~/.config/murshid-os/tips/` dizininde tutulur. Canlı oturum kapanınca bu kayıtlar da silinir.

Hermes Webapp için her iki giriş de 127.0.0.1 üzerinde 9120 bağlantı noktasını kullanır. Bilgisayar profiliyle açıp başka bir ajanın sohbetine aynı sekmede geç. Pi Web'de bir proje klasörünü dosya yöneticisinde aç. Thunar doğru klasörü göstermeli. Super + E ev dizinini açar. Eski bir kalıbı yeniden paketlerken de `packages.list` içindeki `file`, `libglib2.0-bin` ve `thunar` paketlerini önce kök sisteme kur.

[0.2.3 sanal USB testi](docs/tests/shortcuts-0.2.3-x64-bios.txt) ağ bağlantısı olmayan x86-64 QEMU makinesinde BIOS ile geçti. Waybar dosya düğmesi, boşluk içeren bir dizinle `xdg-open`, terminali küçültüp geri getirme ve Pi Web açılışı sınandı. Bu test fiziksel USB veya UEFI açılışını kapsamıyor.

## 0.2.2 masaüstü ve model seçimi

`node scripts/test-network.cjs` iki mimarideki tarayıcı paketlerinde ağ kısayolunu denetler. Linux’ta `--murshid-os` ile çalışan tarayıcıda, etkin sekmenin bağlantı hatası sayfasından Waybar ile aynı ağ aracı açılır. Sertifika ve HTTPS uyarılarında bu seçenek bulunmaz.

[x64 BIOS sanal USB denemesinde](docs/tests/taskbar-0.2.2-x64-bios.txt) logoya tıklanınca ilk sekme korundu ve karşılama sayfası ikinci sekmede açıldı. Üst çubuktan geri getirilen terminalin işlem kimliği değişmedi. Kapatma işlemi pencereyi ve süreci sonlandırdı. İlk bağlantıda yerel Compass izni açık, ağ erişimi kapalıydı. Waybar’daki Pi Web düğmesi uygulamayı yeni sekmede açtı. Bu denemede fiziksel USB kullanılmadı.

`node scripts/test-welcome.cjs` örnek modellerle fare ve klavye seçimini, arka planda güncelleme sırasında odağın korunmasını, kullanılamayan model uyarısını ve dar ekranda sağdan sola uzun listeyi sınar. İlk iki dil İngilizce ve Basitleştirilmiş Çince olarak kontrol edilir.

## 0.2.1 dil sınamaları

[x64 UEFI denemesinde](docs/tests/welcome-0.2.1-x64-uefi.txt) Arapça yerleşim ve masaüstü denetimleri geçti. [Yerel ayar testini](scripts/test-locales.py) Debian derleme ortamında çalıştırabilirsin. ARM64 üzerinde 327 yerel ayarın her biri `localedef` ile oluşturuldu ve `locale charmap` çıktısı UTF-8 olarak doğrulandı. İki mimarideki yerel ayar listeleri aynı. [Tarayıcı testi](scripts/test-welcome.cjs) her çeviride anahtar bütünlüğünü, dil değişimini, metin yönünü, karşılama ve Hermes başlıklarını kontrol eder. Çeviriler anadili konuşurları tarafından gözden geçirilmedi.

`python3 /tmp/test-live.py --usb uefi --welcome-only --debug-dir /tmp/i18n /murshid-os.iso` yerel ayarları ve Arapça seçildiğinde sağdan sola geçen karşılama sayfasını çevrimdışı denetler. Bu seçenek Pi Web ve oturum sıfırlama denemelerini atlar.

## 0.2 önizlemesinin sınamaları

[BIOS ile x64 sanal USB](docs/tests/welcome-x64-bios.txt) ve [UEFI ile ARM64 sanal optik disk](docs/tests/welcome-arm64.txt) çevrimdışı açıldı. Karşılama sekmesi, XKB düzen değişikliği, masaüstü odağı, Companion ve Pi Web sınandı. ARM64 denemesinde sanal makineye 2 GiB RAM ayrıldı.

Ayrı bir x64 UEFI denemesinde Calamares ile boş 22 GiB sanal diske kurulum yapıldı. İlk adayda eksik olan slayt ayarı canlı oturumda düzeltildi. USB ayrıldıktan sonra yeni kullanıcıyla giriş, ext4 kök bölümü ve masaüstü doğrulandı. Son kalıba bu düzeltme, kurulu sistem için klavye başlangıç ayarı ve kurulum sonrası temizlik değişiklikleri eklendi. Gereksiz donanım saati adımı kaldırıldı. Son kalıpla tam disk kurulumu tekrarlanmadı.

Model indirme ve hesap seçimleri çevrimdışı test verileriyle denendi. Gerçek model yanıtı, ödeme, fiziksel diske kurulum, çift işletim sistemi ve Secure Boot sınanmadı.

## 0.1 sürümündeki testler

### Companion 0.8.0 ve Pi Web

[Compass giriş ekranı](docs/tests/compass-arm64.png) Murshid OS’e özgüdür. [ARM64 Fast denemesinde](docs/tests/compass-arm64.txt) gerçek Compass portalının uzantıyla aynı kimlikte açıldığı, ücretsiz planın otomatik yenilendiği ve kontrolün durdurulabildiği doğrulandı. Aynı kalıpla tam kapatma sonrası yeni bir kimlik oluştu. Gerçek e-posta gönderilmedi, abonelik taşınmadı. Ücretli plana geçiş, kullanıcı izniyle yerel modellerin açılması ve plan kaybında kapanması test verisiyle sınandı.

Önceki sürümün [x64 sanal USB sınamasında](docs/tests/compass-usb.txt) BIOS ve UEFI ile aynı kalıp çevrimdışı açıldı. Her iki açılışta da uzantının kimliği Companion’a ulaştı. Kullanıcı giriş yapmadan plan bağlama işlemi başlamadı ve Pi Web için paylaşım kapalı kaldı.

[ARM64 Fast çevrimdışı denemesinde](docs/tests/pi-default-arm64.txt) ağ kartı olmadan `pi` ve `pi-web` sürümleri doğrulandı. Pi Web hem Companion menüsünün kullandığı panel API’si hem de terminal komutuyla açıldı. Companion üzerinden durdurma ve internet olmadan yeniden etkinleştirme başarılı oldu. Tam kapatma sonrasında geçici profil işareti silindi. Her iki araç kurulu kaldı ve sunucu başlatılmadan [Pi Web hazır duruma geldi](docs/tests/pi-default-arm64.png).

[x64 sanal USB testinde](docs/tests/pi-default-usb.txt) aynı ISO, BIOS ve UEFI ile ağ kartı olmadan açıldı. Her iki oturumda `pi --version` ve `pi-web --version` çalıştı. Companion kurulum adımı olmadan Pi Web’i Murshid’de açtı. Test yerel sunucunun yanıt verdiğini, durdurulduktan sonra bağlantı noktasının kapandığını ve Companion’ın hazır duruma döndüğünü doğruladı.

Önceki [ARM64](docs/tests/companion-080-arm64.txt) ve [x64](docs/tests/companion-080-usb.txt) denemeleri, Pi kalıba eklenmeden önce Companion 0.8.0 ile yapıldı. [Pi Web’in Murshid’deki görünümü](docs/tests/pi-web-arm64.png) ilk ARM64 denemesinden alınmıştır.

### Odak düzeltmesi

[ARM64 Fast](docs/tests/focus-arm64.txt) ve [x64 Fast USB](docs/tests/focus-amd64.txt) denemelerinde UTM'de iki Terminal açıldı. Önce etkin Terminal kapatıldığında diğeri odak aldı. Son Terminal kapanınca odak kendiliğinden Murshid'e döndü. `exit`, Alt+F4 ve Ctrl+D ayrı ayrı denendi. Son kapanıştan sonra tıklamadan Ctrl+T ile yeni sekme açıldı. [ARM64 Fast sistem kontrolü](docs/tests/arm64-focus-check.txt) Hermes ve Blood testlerini de içerir.

### Ctrl+N ile ikinci pencere

Önceki kalıpta x64 emülasyonunda Ctrl+N oturuma yeni pencere ekliyor, ancak pencere gizli kalıyordu. [Tanılama kaydında](docs/tests/ctrl-n-before-amd64.txt) pencerenin arayüzü 1,32 saniyede yüklendi. Deneme amacıyla 15. saniyede `show()` çağrılınca pencere göründü. Tarayıcının beklediği `ready-to-show` olayı bundan sonra geldi.

Murshid OS artık tüm tarayıcı pencerelerini görünür olarak oluşturur. Yalnızca ana pencere masaüstü kurallarını alır. Diğer pencereler serbestçe taşınır, küçültülür ve kapatılır. [Pencere testi](scripts/test-windows.cjs) ilk çizim bildirimi gelmeden pencerenin göründüğünü ve geç gelen bildirimin küçültülmüş pencereyi öne getirmediğini kontrol eder. Standalone Murshid önceki davranışını korur.

UTM’deki çevrimdışı test makinelerinde `wtype` ile Ctrl+N gönderildi. x64 Fast USB kalıbı hem [BIOS](docs/tests/ctrl-n-amd64.txt) hem [UEFI](docs/tests/ctrl-n-amd64-uefi.txt) ile başlatıldı. [ARM64 Fast](docs/tests/ctrl-n-arm64.txt) için yeni ARM64 kalıbındaki dosya sistemi kullanıldı. Her ortamda `wlrctl` üç denemede de [yeni pencerenin](docs/tests/ctrl-n-amd64.png) etkin olduğunu doğruladı. Ctrl+T yalnızca bu pencereye sekme ekledi. Alt+F4 ile kapatınca odak ana pencereye döndü. BIOS ve ARM64 üzerinde son sekmede Ctrl+W ile kapatma da denendi. Hermes sekmesi açık kaldı. Süreler pencerenin odağı aldığı ana kadardır. Fiziksel USB veya gerçek bir x64 PC ile ölçüm yapılmadı.

### Odak düzeltmesinden önceki ölçümler ve diğer kontroller

[Altı soğuk açılışta](docs/tests/arm64-boot-times.csv) Apple M4 Max üzerinde 4 sanal çekirdekli ve 6 GiB RAM’li çevrimdışı bir UTM test makinesi kullanıldı. Her seferinde tam kapatılmış makineyi başlatma komutundan itibaren süre ölçüldü. Hermes sekmesi için yerel adres ile başlığın, kurulum ekranı için 1280 × 800 görüntüde başlık ve sağlayıcı bölümünün görünmesi beklendi. Mac’in dosya önbelleği temizlenmedi.

| Koşul | Murshid süreci, ortanca | Hermes sekmesi, ortanca | Kurulum ekranı, ortanca |
| --- | ---: | ---: | ---: |
| Eşzamanlı x64 testi yok | 4,33 sn | 9,34 sn | 10,06 sn |
| Arka planda x64 emülasyonu | 5,73 sn | 16,78 sn | 20,13 sn |

- [ARM64 masaüstünde](docs/tests/arm64-fast-hermes.png) tek sekme ile açılış, [Terminal’in üstte kalması](docs/tests/arm64-fast-terminal.png), logo, Alt+Tab, ikincil pencere boyutu, kapanmaya karşı koruma ve işlem sonlandırıldıktan sonra yeniden başlama denendi. [Masaüstü kontrolü](docs/tests/desktop-test.txt) geçici makineye aittir. [Çalışan ARM64 Fast makinesindeki kontroller](docs/tests/arm64-fast-check.txt) Blood ile çevrimdışı metin ve PNG üretimini de kapsar.
- [BIOS](docs/tests/usb-bios-test.txt) ve [UEFI](docs/tests/usb-uefi-test.txt) ile emüle edilen USB bellekten önyükleme denendi. [BIOS ile açılan x64 masaüstünde](docs/tests/x64-usb-bios.png) sağlayıcı seçimi de doğrulandı. [Sanal CD denemesi](docs/tests/compat-boot.txt) salt okunur optik aygıtı bağlayan uyumluluk yolunu doğruladı. Bu süreler gerçek USB belleğin performans ölçümü olarak kullanılamaz.
- [Kota menüsü](docs/tests/companion-test.txt) örnek verilerle sınandı. [Pencere karşılaştırması](docs/tests/window-test.txt) iki uygulama arşivini taklit edilen Electron API’leri ile denetledi. Masaüstü modu dışındaki ayarlar, pencere kontrolleri, kota iletimi ve son sekme davranışı özgün arşivle karşılaştırıldı.

Bu deneme kalıpları önceden derlenmiş salt okunur prototip tabanının yeniden paketlenmesiyle üretildi. ARM64 paket listesindeki eski sürüm eki bu tabanın kaydıdır. Masaüstü değişikliği iki mimari için aynı doğrulanmış arşive uygulanır. Sonraki tam derleme yukarıdaki paketleyiciyle yeni sürüm ekini verir.

## Kapsam

Kalıcı kurulum, gerçek model yanıtı, fiziksel USB denemesi ve Secure Boot bu kontrollerin kapsamı dışında. Mac’teki testler yerel ve geçici sanal makinelerle yapılır. WebBrain, Murshid, Companion ve Hermes için dağıtım işlemi yoktur.
