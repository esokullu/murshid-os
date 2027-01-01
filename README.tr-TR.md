# Murshid OS 0.2.3

**Murshid masaüstüdür.** İlk sekmede karşılama sayfası açılır. Dili, klavyeyi ve yapay zekâ bağlantısını buradan seçebilir veya kurulumu atlayabilirsin.

## x64 USB ve ARM64

Bu depoda kaynaklar, yamalar ve [derleme betikleri](BUILD.md) bulunur. ISO ve UTM paketleri yerel derleme sırasında `output/` dizininde oluşturulur.

- Intel ve AMD bilgisayarlar için `output/murshid-os-0.2.3-amd64.iso` hibrit bir USB kalıbıdır. USB’den başlatınca GRUB önce **Fast USB boot** seçeneğini dener. Donanım tanınmazsa yeniden başlatıp **Live session (Compatibility mode)** seçeneğini seçebilirsin. Fiziksel USB ve Secure Boot henüz sınanmadı.
- Apple Silicon için `output/Murshid OS ARM64 Fast.utm` doğrudan çekirdekle açılır. Ayrı `output/murshid-os-0.2.3-arm64.iso` dosyası UEFI’li ARM64 sanal makineler içindir.

## USB’den deneme

1. Intel veya AMD bilgisayar için `amd64.iso` ile biten dosyayı seç. Derleme dizininde `(cd output && shasum -a 256 -c SHA256SUMS)` ile doğrula.
2. Bir disk kalıbı yazma aracıyla ISO’yu doğrudan USB belleğe yaz. **Hedef bellekteki tüm veriler silinir.** Doğru sürücüyü seçtiğini kontrol et.
3. Bilgisayarın açılış menüsünde USB belleği seç. GRUB’ın **Fast USB boot** seçeneğiyle başlamasını bekle.

## Mac’te deneme

Apple Silicon’da [UTM](https://getutm.app/) içinde **Murshid OS ARM64 Fast** makinesini başlat. İlk kez eklemek için `output/Murshid OS ARM64 Fast.utm` paketini aç. [Apple’ın donanım sanallaştırması](https://docs.getutm.app/settings-qemu/qemu/#use-hypervisor) ile Linux çekirdeği doğrudan başlar.

Fast paketinin tek blok aygıtı ISO’dan alınan salt okunur SquashFS dosyasıdır. İsteğe bağlı olarak ARM64 UEFI ve x64 BIOS için ayrı ISO test makineleri oluşturabilirsin. Hiçbirinde yazılabilir sistem diski, paylaşılan klasör veya paylaşılan pano yoktur. UEFI kullanan pakette firmware değişkenleri ayrı bir dosyada tutulur. UTM paketleri yerinde açtığı için dizini taşırsan paketi yeniden açman gerekebilir.

## İlk oturum

1. Dil ve bölge seç. İlk iki seçenek İngilizce ve Basitleştirilmiş Çince. Üst çubuktaki klavye göstergesinden düzen ara. **Super+Space** kullandığın düzenler arasında geçiş yapar. Karşılama ve Hermes seçim ekranları 30 dilde çalışır. Çince için basitleştirilmiş ve geleneksel yazı desteklenir. Bu Debian kalıbındaki 327 UTF-8 yerel ayarının tamamı seçilebilir. **English UI** işareti olan seçeneklerde kurulum ekranları İngilizce açılır. Uygulamaların dil desteği kendi çevirilerine bağlıdır. Companion panelinde Türkçe ve İngilizce vardır.
2. Bellek ve alan yeterliyse modeli arka planda indir. İstersen Companion üzerinden mevcut hesabını bağla veya WebBrain Cloud planlarına bak. Yeni profilde ücretli Compass planını bağladığında yerel uygulamalar varsayılan olarak planını kullanabilir. Canlı oturumda indirilen model kapanışta silinir.
3. **Alt+H** ile Hermes’i aç. Model adına tıklayarak veya ok tuşlarıyla seçim yapıp **Bu bilgisayarın yapay zekâsını kullan** düğmesine bas. Varsayılan profilde sağlayıcı veya oturum bilgisi yoksa seçtiğin model varsayılan profil ve yeni ajanlar için de kullanılır. Kişisel Hermes kurulumuna geçtiğinde değiştirmediğin bu varsayılan ayar kaldırılır. Mevcut ajanların kendi ayarları korunur. Karşılama sayfasında **Hermes tercihimi sıfırla** ile kayıtlı seçimi kaldırabilirsin.
4. Sağ üstteki güç düğmesine tıkla. Ok tuşlarıyla **Shut down** seçip Enter’a bas. Canlı USB’den sonraki açılış yeni bir oturum oluşturur. UTM'de duraklatma, durum kaydetme veya anlık görüntüden dönme oturumu koruyabilir.

### x64 diske kurulum önizlemesi

Önce hedef diski yedekle. x64 USB’den açtıktan sonra **Murshid OS’u diske kur** düğmesine bas veya `murshid-os-install` çalıştır. Calamares sihirbazında diski model ve kapasitesine göre seç. **Diski sil seçeneği o diskteki tüm verileri siler.** Onaylamadan önce özeti kontrol et. Bu sürüm şifresiz ext4 kullanır. Secure Boot ve çift işletim sistemi sınanmadı.

Kurulum temiz kalıbı kopyalar. Canlı oturumun sekmeleri, abonelikleri ve indirilen dosyaları yeni hesaba taşınmaz. Bilgisayarı kapatıp USB’yi çıkar. Oluşturduğun kullanıcı adı ve parolayla metin konsolunda oturum açınca Murshid otomatik başlar.

| İşlem | Denetim |
| --- | --- |
| Hermes’i aç | Üst çubukta **Hermes** veya Alt+H |
| Profil seç | Pembe Companion simgesine sol tıkla, **Hermes botları** altında profili seç |
| Profil oluştur | **Hermes botları → Bot oluştur** mevcut Hermes oturumunu kullanır |
| Karşılama sayfasını yeni sekmede aç | Sol üstteki **Murshid OS** logosuna tıkla |
| Kısayol rehberini aç | Karşılama sayfasında **Kısayolları öğren** seçeneğine tıkla veya Super+K kullan. Esc ile kapat. |
| Yeni sekme açmadan masaüstünü göster | **Murshid OS** logosuna sağ tıkla veya Ctrl+Alt+B kullan |
| Küçültülmüş terminali geri getir | Üst çubukta terminal başlatıcısının yanındaki pencere simgesine tıkla |
| Gizlediğin pencereye geri dön | Alt+Tab |
| Abonelik kotalarını gör | Pembe **WebBrain Companion** simgesine sol tıkla ve **Abonelikler** seç |
| Compass planını bağla | Companion menüsünden **WebBrain Compass → E-postayla giriş yap** seç |
| Pi’yi terminalde aç | Alt+T ile terminali açıp proje dizininde `pi` çalıştır |
| Pi Web’i aç | Hermes’in yanındaki **Pi Web** veya Alt+P |
| Ev dizinini aç | Pi Web’in yanındaki klasör simgesi veya Super+E |
| Çevrimdışıyken ağ ayarlarını aç | Hata sayfasında **Tekrar dene** yanındaki **İnternet ayarları** |
| Yeni tarayıcı penceresi aç | Ctrl+N |
| Sekmeyi kapat | Ctrl+W. Ana pencerenin son sekmesi kapanırsa **New Tab** açılır. |
| Terminal aç | **>_** veya Alt+T |
| Ağ bağlantısını seç | Üst çubuktaki ağ göstergesi |
| Sesi aç veya kapat | Hoparlöre tıkla. Ses seviyesini kaydırarak ayarla. |

Üst çubukta terminal gibi bir uygulamayı ilk kez açtığında kısayolu kısa süreliğine görünür. Canlı oturumu yeniden başlattığında ipuçları sıfırlanır. Mac’te Super için Command, Alt için Option kullan. Ctrl+Alt+T ve Ctrl+Alt+H de tanımlı. UTM, Ctrl+Option birleşimini imleci yakalamak için kullanabilir.

## Mevcut Compass planını bağlama

Companion, Murshid’in varsayılan profilindeki WebBrain uzantısıyla aynı cihaz kimliğini kullanır. Menüde bu kimliğe bağlı plan ve kalan kota otomatik görünür. Yeni bir canlı oturum kendi kimliğini oluşturur. Başka bir tarayıcıdaki ücretli planın varsa burada önce **Free** görebilirsin.

1. Pembe Companion simgesine sağ tıkla. **WebBrain Compass → Sign in with email** seç. Aynı ekrana panelde **Abonelik ekle → WebBrain Compass** yoluyla da ulaşabilirsin.
2. Compass portalına faturanın geldiği e-posta adresini gir. **Send magic link** düğmesine bas ve e-postadaki bağlantıyı aç.
3. **Attach here** planı bu oturuma taşır. **Önceki tarayıcı ücretli erişimini kaybeder ve profil eşitlemesi durur.** Taşımak istiyorsan portaldaki bu düğmeye bas. Companion beş dakika boyunca on saniyede bir kontrol eder. Süre dolarsa **Yenile** seçeneğini kullan.
4. Yeni profilde **Pi Web ve diğer yerel uygulamalar Compass’ı kullanabilsin** seçeneği açıktır. Plan bağlandığında yerel uygulamalar Light (`compass`) ve Max (`compass-max`) ile haftalık kotanı kullanabilir. Companion’dan kapatabilirsin. Ağ paylaşımı açıkken erişim durur. Tarayıcının cihaz kimliği değişirse izin kapanır.

**Sistemi tamamen kapattığında** canlı profil ve yerel izinler silinir. Sunucudaki abonelik eski tarayıcıya kendiliğinden dönmez. Kullanacağın tarayıcıda Compass portalını açıp planı **Attach here** ile tekrar bağla. Profil eşitlemesi için yeniden giriş gerekebilir.

## Pi ve Pi Web ile kod yazma

**Pi 1.12.0 ve Pi Web 0.26.1 hazır gelir.** İnternet bağlantısı olmadan da açılırlar. Bulut modellerini kullanmak için bağlantı ve ilgili hesaba erişim gerekir.

UTM’de birden fazla kalıp varsa **Murshid OS ARM64 Fast - Pi Ready** bu özelliği içeren test makinesidir. Yeni bir kalıp derlediysen [Companion ayarlarında](docs/tests/pi-default-arm64.png) **Developer IDE** altında **Ready · 0.26.1** yazısını kontrol et. Önceden oluşturulmuş UTM paketleri ISO yeniden derlendiğinde değişmez.

- **Terminalde** proje dizinine geçip `pi` veya `pi-web` çalıştır. Yeni oturumda iki komut da Companion’ın Pi profilini kullanır. Kendi `~/.pi/agent` dizinin varsa veya `PI_CODING_AGENT_DIR` ayarladıysan terminaldeki seçimin korunur.
- **Pi Web’i açmak için** pembe simgeye sol tıkla ve **Pi Web** seç. Pi Web, Murshid’de yeni sekmede açılır.
- **Model seçimi** için Companion, kullanılabilir modelleri Pi Web kapalıyken de günceller. Yeni profilde erişim varsa **WebBrain Companion → WebBrain Compass Light** seçilir. Başka bir model seçersen yeniden açtığında seçimin korunur.
- **Durdurmak için** Companion menüsünden **Pi Web’i durdur** seç. Terminalden başlattığın sunucuyu o terminalde Ctrl+C ile durdurabilirsin.

**Free oturumunda Light** için Cloud’un Murshid OS’e izin vermesi gerekir. Mevcut Cloud sürümü ücretsiz Companion isteklerini reddediyor. İzin verildiğinde yalnızca Light otomatik açılır ve yerel uygulamalar WebBrain uzantısıyla aynı haftalık kotayı kullanır. **Pi ve diğer yerel uygulamalar Compass Light’ı kullanabilsin** seçeneğiyle bunu kapatabilirsin. Ağ paylaşımı açıkken Compass yerel uygulamalara sunulmaz.

Pi Web sunucusu sen açınca başlar. **Enable Pi Web** ayarını kapatırsan Companion menüsündeki kısayol gizlenir. Murshid OS’te yeniden etkinleştirmek için indirme gerekmez.

Pi Web’e varsayılan olarak yalnızca bu bilgisayardan erişilebilir. Pi, oturum kullanıcısının yetkileriyle dosya düzenleyip komut çalıştırabilir. Sistemi tamamen kapattığında sohbetler, ayarlar ve RAM’deki proje dosyaları silinir. Saklamak istediğin çalışmaları önceden dışarı aktar. Sonraki açılışta her iki araç yine kurulu gelir.

## Pencereler

Öndeki pencereyi kapattığında klavye odağı sıradaki açık pencereye geçer. Son pencere de kapanınca Murshid yeniden klavye odağını alır. Örneğin Terminal’de `exit` yazdıktan sonra fareye dokunmadan Ctrl+T ile yeni sekme açabilirsin. Her terminalin üst çubukta ayrı bir simgesi olur. Fareyi üzerine getirince pencere başlığını görebilirsin. Terminali kapattığında simge kaybolur.

Ana pencerede küçültme, büyütme veya kapatma düğmeleri yoktur. Alt+F4 ana pencereyi kapatmaz. Logo diğer pencereleri küçültür, içeriklerini korur ve yeni sekmede karşılama sayfasını açar. Ek tarayıcı pencereleri normal pencere denetimlerini kullanır. Tarayıcı kapanırsa denetleyici yeniden başlatır. Oturum geri yükleme varsayılan olarak açıktır. Son kaydedilen sekmeler aynı açılışın RAM katmanından yüklenir.

[Linux masaüstü yaması](browser/murshid-os.patch) yalnızca kalıbın içindeki uygulama arşivine uygulanır ve `--murshid-os` ile etkinleşir. Abonelik yüzdeleri Companion menüsünde kalır. Sistem çubuğundaki ses yüzdesi hoparlör seviyesidir.

## İşleyiş

- **Masaüstü** — labwc ve Wayland üzerinde serbest yerleşimli pencereler, Waybar, foot, NetworkManager ve PipeWire çalışır. Canlı oturumdaki `murshid-os` kullanıcısı x64 kalıbında yalnızca sabit kurulum komutunu sudo ile çalıştırabilir. [Oturum ayarları](overlay/etc/xdg/labwc/autostart) ilk açılışta klasik sekme düzenini seçer. Daha sonra bu düzeni Murshid ayarlarından değiştirebilirsin.
- **Tarayıcı** — İki mimaride de [kaynaktan derlenen Murshid 0.3.0 önizlemesi](https://github.com/webbrain-one/webbrain/tree/c8f03308fea884ed504f506f99648105d81eb07b/apps/murshid), WebBrain 58.4.0 ve Blood bulunur. Sistem çubuğundaki fes masaüstünü öne getirir. Yatay sekmeler tarayıcının sol kenarından başlar. Her iki makinede de çizim yazılımsaldır. Tarayıcı sandbox’ı ve Blood için Bubblewrap etkin kalır.
- **Dosyalar** — Pi Web’den proje klasörünü, **Super + E** ile ev dizinini Thunar’da açabilirsin.
- **Ajan** — [Hermes 1.1.2](https://github.com/NousResearch/hermes-agent/releases/tag/v1.1.2), Python ortamı ve önceden derlenmiş Webapp ISO’dadır. [Başlatıcı](overlay/usr/local/bin/murshid-os-start) kişisel profili ve `murshid-computer` profilini `127.0.0.1:9120` üzerinden ortak bir ağ geçidinde açar. Aynı sekmede ajan değiştirebilirsin. Bilgisayar profili, abonelik bilgilerini kopyalamadan Companion üzerinden çalışır.
- **Companion** — [0.8.0](https://github.com/webbrain-one/webbrain/releases/tag/systray-v0.8.0) tabanlı `0.8.0-murshid-os` oturum başında başlar. Murshid de `MURSHID_COMPANION` ile aynı kopyaya yöneltilir. Pembe simgeye sol tıklayınca ana menü, sağ tıklayınca hızlı işlemler açılır. Bir bot seçince ona ait Hermes Webapp açılır. Companion profil değişikliklerini izler ve dakikada bir ek kontrol yapar. Hemen kontrol etmek için **Yenile** seç. Murshid’in sekme okuma ve MCP eşleştirme izinleri ayrıca yönetilir.
- **Canlı sistem** — Debian 13 tabanı salt okunur SquashFS kullanır. Yazılar RAM üzerinde OverlayFS katmanına gider. ISO’nun uyumluluk modu Debian live-boot kullanır. Kalıcı katman, takas ve hazırda bekletme hedeflenmez. [Derleme ve sınama](BUILD.md) adımları aynı dizindedir.

## Sınırlar

Makinenin tamamen kapanması yerel RAM oturumunu bitirir. Sağlayıcı geçmişi ve dış servislere gönderilen veriler o servislerin denetimindedir. UTM, Mac üzerinde bir pencere önizlemesi kaydedebilir. VM anlık görüntüleri, Mac işletim sistemi ve güvenilmeyen donanım bu korumanın dışındadır. Denemeler için QEMU Guest Agent kurulu. Ana makine bu kanal üzerinden sanal makineye komut gönderebilir. Aynı Linux kullanıcısıyla çalışan ve kabuk erişimi olan bir ajan da aynı kullanıcının yerel dosyalarına erişebilir.

İlk prototip yerel Hermes, Murshid ve Companion akışını kapsar. Gerçek modelle yanıt, izinli MCP okuması, Blood ile uçtan uca sayfa okuma, Whisper, WebBrain Cloud ve fiziksel USB donanım sınamaları [sonraki denemelerdir](PROTOTIP.md).
