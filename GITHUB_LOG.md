# GitHub Değişiklik Günlüğü

Bu dosya, hem **bekleyen (staging)** hem de **tamamlanan (deployed)** değişiklikleri takip etmek için kullanılır.

**İş Akışı:**
1.  Yapılan her değişiklik **"Bekleyenler"** listesine eklenir.
2.  "GitHub'a Yükle" komutu verildiğinde:
    - Bu maddeler commit mesajı olur.
    - Kodlar GitHub'a gönderilir (push).
    - Maddeler **"Geçmiş Gönderimler"** altına taşınır (SİLİNMEZ).

## 🟢 Bekleyen Değişiklikler (Staging)

### [20.12.2026] - v3.2.0 (Pre-A1 300/300 Tutarlı İllüstrasyon, 600 Azure Neural Ses & Canlı edge-tts Cümle Sesi)
- 🎨 **Media (300/300 Görsel):** `[kurslar/Pre_A1/media/images/, media_manifest.json]` DEPS Pre-A1 için 300/300 tek stil elle boyanmış `640×640` WebP görsel tamamlandı, dosya-görsel eşleşmeleri tek tek doğrulandı.
- 🔊 **Audio (600 Azure Neural MP3 + Cümle TTS):** `[kurslar/Pre_A1/media/{ing_audio,tr_audio}/, practice_service.py, requirements.txt]` 300 EN (`en-GB-SoniaNeural`) + 300 TR (`tr-TR-EmelNeural`) ses dosyası `en_001_hello.mp3` / `tr_001_hello.mp3` formatında üretildi; cümle pratiği `/api/audio/tts` ucu `edge-tts` + `gTTS` yedeğine geçirildi.
- 🛡️ **Fix (Cache & Medya Bütünlüğü):** `[v3/backend/app/main.py, practice_service.py, .gitignore]` `/assets/` için `Cache-Control: no-cache, must-revalidate` eklendi; `practice_service.py` query-string uyumlu hale getirildi; `pytest -q` → **59/59 geçti**, `npm run build` → **0 hata**.

### [05.12.2026] - v3.1.0 (DEPS Müfredatı, Sıfır Hatalı Hibrit Pre-A1 Cümleler & Fibonacci Cümle Seçicisi)
- 🆕 **New (DEPS 3 Kurs):** `[scripts/{build_deps_master_pool,order_and_split_deps,deps_audit,deps_sentence_benchmark}.py, v3/backend/scripts/import_deps_courses.py]` NGSL/Oxford tabanlı `1.607` kelimelik DEPS havuzu (%100 Türkçe, 0 kısaltma, S→V→O sırası, `22/22` denetim, `104/104` benchmark) oluşturuldu; **DEPS Pre-A1** (300), **DEPS A1** (450) ve **DEPS A2** (857) kursları mevcut `A1 Foundation` (322) ile birlikte **4 yayında kurs** (`1.929` kelime, medya + `/api/audio/tts`) olarak v3 DB'ye aktarıldı.
- 🆕 **New (4.857 Sıfır Hatalı Hibrit Cümle):** `[deps_pre_a1_sentences_seed.py, deps_pre_a1_hybrid_sentences.py, seed_deps_pre_a1_sentences.py]` DEPS Pre-A1 için `403` altın çekirdek + `4.454` açık morfolojik/anlamsal üretimle toplam **4.857 cümle** (`300/300` kelime kapsamı, katı İngilizce/Türkçe yüzey denetçisi `validate_deps_pre_a1_pool`) yüklendi.
- ✅ **Feat (Fibonacci Cümle Seçicisi & 5 Tekrar Hizalaması):** `[practice_service.py, unit_service.py, teacher.py]` Cümle açılışı ve ünite pekiştirme eşiği `>= 5` yapıldı; tekrar katmanları `Yeni (1–4) · Gelişen (5–7) · Kalıcı (8+)` olarak hizalandı; `1/Fib(rep-4)` ağırlıklı + en taze 1–2 kelime garantili + `key_word` çeşitli cümle seçicisi eklendi.
- ✅ **Feat (Arayüz & Ses):** `[courses.py, RouteMapView.tsx, TeacherPanelView.tsx, StudyView.tsx, api.ts, types/api.ts]` Ana sayaç etiketleri sadeleştirilip tıklanabilir hale getirildi (`GET /api/courses/{id}/words-by-tier` kelime listesi modalı); çalışma kartı görsel tıklamasında ön yüz İngilizce / arka yüz Türkçe ses çalma düzeltildi.
- 🧪 **Test & Docs:** `[v3/V3_OZET.md, test_practice_engine.py, test_unit_service.py]` `pytest -v` → **40/40 geçti** (`25.97s`); `npm run build` → **0 hata**; kapsamlı rehber `v3/V3_OZET.md` güncellendi.

### [03.12.2026] - v3.0.0 (Tam İzole EnglishBus v3 — Faz 1, Faz 2/3 & v2 Özellik Eşitleme)
- 🆕 **New (Backend):** `[v3/backend/]` FastAPI + SQLAlchemy 2.0 + SQLite WAL + JWT/bcrypt kimlik doğrulama; O(1) boş adım atlamalı sonsuz Fibonacci SRS (`1-4-7-10` kuralı, 40 kart Avalanche Guard, atomik idempotent tamamlama); iki kademeli ünite kilidi (`lock_units`); `SentenceEngineV13` + `deep-translator` önbelleği + disk önbellekli `/api/audio/tts`; `migrate_from_v2.py` ile v2 verisi (`A1 Foundation`, 7 ünite, 322 kelime) aktarıldı.
- 🆕 **New (Frontend):** `[v3/frontend/]` React 19 + TypeScript + Vite 6 + Tailwind v4 (`app-assets`); Kağıt & Mürekkep + Londra Akşamı teması ve 3 vurgu rengi; altın oran (`1:1.618`) bilet kartı (`GÖSTER` → `TAMAMLADIM`, sabit görsel, 300ms TR ses, minik kırmızı otobüs progress barı) ve çizgi roman tarzı dikey 2D İngiltere güzergâh haritası (`UkRouteSvg.tsx`).
- 🆕 **New (Faz 2 & 3):** `[v3/backend/app/routers/{admin,teacher,messages}.py]` Admin/Öğretmen/Mesaj API'leri, `require_roles` RBAC, öğrenci/öğretmen kayıt onayı (`AB123` benzersiz davet kodu), bakım modu (`503`), Kurs/Ünite/Kelime CRUD + toplu `apple - elma` aktarımı, güvenli JSON yedekleme.
- ✅ **Feat (v2 Özellik Eşitleme P0–P3):**
  - `[settings.py, SettingsSheet.tsx, StudyView.tsx, audio.ts]` Sunucu taraflı kullanıcı ayarları (`GET/PATCH /api/user/settings`: `auto_play`, `show_images`, `audio_speed`, `daily_goal`, 20 emoji `avatar`, `active_course_id`), çıkış onayı, "Gelişmiş & Güvenlik" kurs seçicili ve şifre onaylı "Dikkat: Veri Silinecek!" sıfırlama modalı, günlük hedef/ünite açılış kutlaması, klavye kısayol ipucu.
  - `[messages.py, InboxSheet.tsx, RouteMapView.tsx]` "Tümünü Okundu İşaretle" (`/api/messages/read-all`), mesaj tipi rozetleri, 45 sn periyodik yenileme.
  - `[teacher.py, TeacherPanelView.tsx]` `Aktif/Pasif/Riskli` öğrenci filtreleri, 7 günlük SVG aktivite grafiği, Top 10 sıralama, öğrenci detay modalı (`TeacherNote` & `StudentGoal` CRUD).
  - `[admin.py, AdminPanelView.tsx, wsgi_pa.py]` 8 istatistik kartı, Kurs/Ünite/Kelime Düzenleme modalı, canlı kelime arama, tekil kullanıcı mesajı, sunucu yedek geçmişi + önizleme + güvenli Merge Restore + JSON yükleyerek geri yükleme, `AdminLog` logları, `password_hash` maskeli salt-okunur DB görüntüleyici ve PythonAnywhere lazy WSGI (`wsgi_pa.py`).
- 🧪 **Test:** `cd v3/backend && .venv/bin/pytest -v` → **32/32 geçti**; `cd v3/frontend && npm run build` (`tsc -b && vite build`) → **0 hata**.

> [!TIP]
> **Sunucu Disk Temizliği:** `.venv` klasörü çok yer kaplıyor (237MB). `pip install --no-cache-dir` ile yeniden kurulabilir.

---

## 📜 Geçmiş Push Kayıtları

### [Tarih: 07.02.2026 - 22:49] - v2.4.5 (Deployment Stable)
- 🆕 **New:** `[requirements_minimal.txt]` Sunucu için hafifletilmiş (pandas/numpy içermeyen) gereksinim dosyası.
- 🆕 **New:** `[scripts/cleanup_server.py]` Sunucuda gereksiz dosyaları (yedekler, cache vb.) temizleyen script.
- 🆕 **New:** `[scripts/reimport_minimal.py]` Sunucuda veritabanını güncellemek için (pandas gerektirmeyen) hafif import scripti.
- 🆕 **New:** `[scripts/diagnose_server.py]` Sunucuda veritabanı yollarını ve içeriğini kontrol eden script.
- ✅ **Fix:** Sunucu sanal ortamı (`.venv`) Python 3.10 ile yeniden oluşturuldu.
- ✅ **Fix:** `requirements_minimal.txt` doğrulandı (tüm gerekli paketler mevcut).
- ✅ **Docs:** Manuel dağıtım ve disk temizliği süreçleri doğrulandı.

### [Tarih: 07.02.2026 - 20:36] - v2.4.3 (Admin & Settings Fixes)

---

- �🛠 **Fix:** `[js/settings.js]` "Sıfırlanacak Kurs" listesi boş geliyordu. Fonksiyon bağımsız çalışacak şekilde güncellendi.
- 🗑 **Cleanup:** `[index.html]` Profil sekmesindeki sahte veriler (Liderlik, 45dk odaklanma vb.) temizlendi.
- 🗑 **Cleanup:** `[index.html, js/settings.js]` "Veri Yedeğini İndir" butonu ve fonksiyonları kaldırıldı.
- 🗑 **Cleanup:** `[index.html, js/settings.js]` "Yazı Boyutu" ayarı ve fonksiyonları kaldırıldı.
- 🛠 **Fix:** `[admin.html]` Mesaj gönderme servisi adresi düzeltildi (`/admin/messages/send`).
- 🔐 **Security:** Admin şifresi `123456` olarak güncellendi.

### [Tarih: 07.02.2026 - 20:00] - v2.4.2 (Deploy Edildi)
- ✅ **Fix:** Ses ikonu kelime kartlarından kaldırıldı (UI cleanup).
- ✅ **Fix:** Mobil alt menü (bottom nav) giriş ekranında gizlendi.
- ✅ **Feat:** Üniteler 50'şer kelimelik parçalara bölündü (reimport_all.py güncellendi).
