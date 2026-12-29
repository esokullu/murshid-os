# Murshid OS 0.1 deneme planı

> Bu belge ilk planı ve sonraki donanım deneylerini anlatıyor. Çalışan 0.1 kalıbında Hermes Webapp, Murshid’in ilk ve tek sekmesinde otomatik açılır. Güncel davranış için [README](README.md) ve [sınamalar](BUILD.md) geçerlidir.

**Başarı ölçütü** — Aynı USB’yi ikinci kez açan kişi, ilk kullanıcının sohbetini, web oturumunu veya anahtarlarını görememeli. İlk kullanıcı ise terminale uğramadan Hermes’e ulaşabilmeli.

## Hangi makinede başlayalım?

İlk hedef UEFI kullanan Intel ve AMD bilgisayarlar. [Murshid 0.2.1](https://github.com/webbrain-one/webbrain/releases/tag/murshid-v0.2.1) için hazır Linux paketi amd64. Blood ile birlikte doğrulanacak ilk sürümde bu paketi kullanmak, tarayıcı derleme sorunlarını işletim sistemi deneyinden ayırır.

Apple Silicon’daki ilk denemede [UTM](https://getutm.app/) ile x64 emülasyonu kullanıldı. Günlük denemeler için artık ayrı bir ARM64 kalıbı var. Bu kalıp Murshid’in Linux ARM64 derlemesini ve Blood’ı içeriyor. [Derleme ve sınama notları](BUILD.md) hangi bileşenlerin doğrulandığını gösteriyor. Fiziksel PC’de hız ve pil ölçümü ayrı bir adım.

## Uygulama sırası

| Adım | Yapılacak deney | Geçiş koşulu |
| --- | --- | --- |
| 1. Masaüstü | Geçici bir Debian 13 VM’de labwc, Waybar, foot, ağ ve ses. Murshid varsayılan tarayıcı olarak büyütülmüş başlar. | Çevrimdışıyken bile ekran açılır. Ağ seçilebilir, terminal açılıp kapanabilir. Tarayıcı kapatılırsa tekrar açılabilir. |
| 2. Bot menüsü | Murshid’in Companion seçimini yerel `codex/companion-hermes-tray` dalındaki `a76dc76940` ya da bu değişikliği içeren bir Linux sürümüne yönlendir. | Tek tray simgesi görünür. Gateway kapalıyken **Varsayılan** seçilince mevcut Murshid’de oturum açılmış Webapp sekmesi gelir. İkinci seçim ikinci gateway yaratmaz. |
| 3. Gerçek yanıt | Kullanıcı kendi sağlayıcısına giriş yapar. Test hesabıyla “17 + 25 kaç?” sorusunu sor. | Gerçek yanıt 42 olur. Ağ veya model erişimi kesilirse kullanıcı nedeni görür. Kalıba ortak anahtar ya da süresi bitebilen ücretsiz model kimliği gömülmez. |
| 4. Tarayıcı görevi | Test sayfasında her açılışta değişen kısa bir kod göster. Hermes’e yalnızca Murshid’in `tabs_list` ve `page_read` araçlarını sun. Kabuk, masaüstü kontrolü ve diğer okuma yollarını bu denemede kapat. | Eşleştirme reddedildiğinde kod okunamaz. İzin verildiğinde doğru kod gelir. Gizli sekme listede görünmez. |
| 5. Canlı kalıp | Çalışan oturumu [Debian Live](https://live-team.pages.debian.net/live-manual/html/live-manual/the-basics.en.html) ile hibrit ISO’ya taşı. Temiz bir derleme ortamında Hermes 1.1.2 çalışma ortamını ve Webapp’i önceden hazırla. | Yazılabilir sistem diski olmadan iki soğuk açılış geçer. İlk tıklama paket indirme veya derleme gerektirmez. |
| 6. USB sınaması | Aynı kalıbı fiziksel bir x64 PC’de dene. Ekran, Wi-Fi, ses, dokunmatik yüzey, güç menüsü, UEFI ve Secure Boot durumunu kaydet. | Yeni oturum temizdir. Desteklenen donanım ve önyükleme koşulları fiilen test edilmiş olarak listelenir. |

## Erken yakalanması gereken sorunlar

- **Tray ve bağlantı açma.** Waybar’daki simgeyi, menünün açılmasını ve profil yenilemeyi ayrı ayrı dene. Menü sorunluysa önce alternatif bir StatusNotifierItem panelini sına. Webapp oturum açmazsa Hermes ile Murshid’in aynı kullanıcı altında çalıştığını, HTTP bağlantısı kaydını ve tek kullanımlık bağlantının tarayıcıya ulaştığını kontrol et.
- **Blood.** Linux paketine Bubblewrap ekle. İzin verilen bir HTTPS sayfasını Blood ile oku ve kullanılan motoru doğrula. Chromium’a geri dönüşü başarılı Blood testi olarak sayma. Tarayıcı sandbox’ını kapatarak denemeyi geçirme.
- **Sıfırlama.** İnternetsiz ilk denemede sahte bir çerez, bir dosya, bir sohbet ve bir eşleştirme oluştur. Kalıcı katman, disk takası, otomatik disk bağlama ve VM durum kaydı kapalı olsun. Ayrı bir deneme diskinin özetini önce ve sonra karşılaştır. Tam kapatıp yeniden açınca dört işaret de kaybolmalı. Aynı testi zorla kapatmayla tekrarla.
- **Kalıp hijyeni.** Mac’in gerçek Hermes dizinini, tarayıcı profilini ve Companion ayarlarını kopyalama. Makine kimliği, yerel erişim anahtarları ve giriş bağlantıları oturumda üretilsin. Deneme günlüklerine anahtar veya bağlantı yazılmasın.
- **Kaynak tüketimi.** Başlangıç ölçümü için 4 sanal çekirdek ve 8 GB RAM öneriyorum. Kalıp boyutu, açılıştan kullanılabilir tarayıcıya kadar geçen süre, ilk Webapp açılışı, boşta ve üç sekmede RAM tüketimi kaydedilsin. Bunlar ölçüm koşullarıdır. Asgari gereksinimler testten sonra belirlenir.

İlk plandaki durak **1 ve 2** idi. Mac’te Murshid açılıp tray’den doğru bot sekmesine geçilebildiğinde kullanıcı akışını birlikte değerlendirebiliriz. USB’ye yazma, bulut hesabı ve sesli kontrol bundan sonra gelir.
