# EnglishBus v3 — Kapsamlı Sistem Özeti ve Mimari Rehberi

**Sürüm:** `3.1.0`  
**Güncelleme Tarihi:** 05.12.2026  
**Kapsam:** DEPS Müfredat Sıralama Bilimi, Sonsuz Fibonacci SRS Motoru (Kelime + Cümle), Sıfır Hatalı Hibrit Cümle Mimarisi, Uygulama Çalışma Mantığı, 3 Yayındaki DEPS Kursu, Admin/Öğretmen Sistemleri ve Doğrulama Sonuçları.

---

## 1. Genel Bakış & İki Temel Sütun

**EnglishBus v3**, eski v2 dosyalarından (`index.html`, kök `backend/`, `js/`, `englishbus.db` vb.) tamamen izole olarak `v3/` klasörü altında geliştirilmiş modern tam-yığın (full-stack) İngilizce öğrenme platformudur.

Platformun pedagojik felsefesi **sınavsız, cezasız, takvim/streak baskısı olmayan sakin ama matematiksel olarak sıkı bir edinim döngüsüne** dayanır. Tüm sistem iki ana sütun üzerinde yükselir:
1. **DEPS (Doğal Edinim ve Pragmatik Sıralama):** Kelimelerin rastgele veya alfabetik değil; *yakından uzağa, somuttan soyuta, bilinenden bilinmeyene* ve `Özne → Fiil → Nesne` önkoşul yasasına göre sıralanması.
2. **Sonsuz Adım Tabanlı Fibonacci SRS Motoru:** Hem kelime tekrarlarını hem de cümle pratiği seçimlerini kanonik Fibonacci aralıklarıyla yöneten deterministik tekrar motoru.

| Katman | Teknoloji | Görev / Yapı |
|---|---|---|
| **Backend** | Python 3.9.6, FastAPI, SQLAlchemy 2.0, Pydantic v2 | REST API (`/api/*`), Fibonacci SRS motoru, Fibonacci cümle seçicisi, RBAC, Yedekleme/Geri Yükleme |
| **Veritabanı** | SQLite (`v3/backend/englishbus_v3.db`) | WAL modu, `PRAGMA foreign_keys=ON`, **14 ORM tablosu** |
| **Güvenlik** | `PyJWT` (HS256, 7 gün) + `bcrypt` | Rol tabanlı yetkilendirme (`student`, `teacher`, `admin`), onay & bakım modu koruması |
| **Frontend** | React 19, TypeScript, Vite 6, Tailwind CSS v4, `lucide-react` | `v3/frontend/dist/` (`app-assets/` altında sunulur), Kağıt-Mürekkep & Londra Akşamı teması |
| **Medya & Ses** | `/assets/` (yerel MP3/WEBP) + `/api/audio/tts` (gTTS önbellek) | Mevcut dosya varsa diskten, yoksa dinamik gTTS + tarayıcı Web Speech fallback |

---

## 2. DEPS Nedir? (Doğal Edinim ve Pragmatik Sıralama)

**DEPS**, başlangıç seviyesindeki bir öğrencinin ezberlediği her kelimeyi beklemeden gerçek cümleye dönüştürebilmesi için tasarlanmış pedagojik kelime sıralama sistemidir.

### Bilimsel Kaynak Havuzu (`1.607` Kelime)
[build_deps_master_pool.py](file:///Users/emrah/Documents/Projeler/EnglishBus/scripts/build_deps_master_pool.py) tarafından açık lisanslı bilimsel korpuslar birleştirilerek oluşturuldu:
- **NGSL-Spoken 1.2** (721 konuşma kelimesi) & **NGSL 1.01** (2.801 genel kelime)
- **Oxford 3000/5000** CEFR & POS verisi + Türkçe anlamlar (`oxford_tr.json`) + 345 el yapımı Türkçe düzeltme (`tr_curated_345.json`)
- **Sonuç:** Amerikan İngilizcesine normalize edilmiş, **%100 Türkçe anlamlı (`1.607/1.607`)**, `0` tekrarlı ve `0` kısaltmalı çekirdek havuz (`kurslar/deps_master/master_pool.csv`).

### 5 Temel DEPS İlkesi
1. **Yakından Uzağa / Somuttan Soyuta / Bilinenden Bilinmeyene:** İlk adımlarda somut yaşamsal ihtiyaçlar (`hello, I, you, want, water, food`), ardından ev/okul/aile/sağlık/şehir (`Pre-A1`), zaman ve iletişim yapıları (`A1`), soyut fikir ve neden-sonuç kavramları (`A2`) gelir.
2. **S → V → O Önkoşul Yasası:** Bir nesne/isim verilmeden önce ona uygun özne ve fiilin açılmış olması sağlanır (`go → home`, `sleep → to → bed`; `"go to home"` gibi hatalı eşleşmeler engellenir).
3. **Sıfır Kısaltma Kuralı:** Başlangıçta kafa karıştıran kısaltmalar (`don't`, `didn't`, `can't`, `shouldn't`, `I'm`) sistemde hiç yer almaz. Olumsuz yapılar `do/does/did/can/will/should` + `not` ayrı kelimeleriyle kurulur.
4. **`to be` Kalıp + Köprü Mimarisi:** Tekil `am` yerine özneyle birleşik doğal kalıplar (`I am`, `you are`, `he is`, `she is`, `it is`, `we are`, `they are`) hemen kullanılacakları sıfatlardan önce verilir; soru ve isim tamlamaları için tekil `is` (`#69`) ve `are` (`#151`) köprü kartları ayrıca öğretilir.
5. **Fiil Yoğunluğu ve Dizi Koruması:** Her 10 kelimelik pencerede en az 1 fiil bulunur (**Pre-A1'de `30/30` pencerede `0` ölü bölge**); aynı harfle başlayan arka arkaya alfabetik diziler `<= 5` ile sınırlandırılmıştır.

### 3 DEPS Kursuna Bölünme & Denetim Sonuçları
[order_and_split_deps.py](file:///Users/emrah/Documents/Projeler/EnglishBus/scripts/order_and_split_deps.py) ile 1.607 kelime 3 kademeli kursa ayrıldı:
- **DEPS Pre-A1:** `300` kelime · `6` ünite (`50`'şer kelime) — Kilit açıcı temel çekirdek
- **DEPS A1:** `450` kelime · `9` ünite (`50`'şer kelime) — Günlük konuşma omurgası ve zaman yapıları
- **DEPS A2:** `857` kelime · `18` ünite — Bağımsız iletişim, soyut kavramlar ve akıcılık köprüsü
- **Otomatik Denetim:** [deps_audit.py](file:///Users/emrah/Documents/Projeler/EnglishBus/scripts/deps_audit.py) → **`22/22 [PASS]`, `0 Hard Violation`**; [deps_sentence_benchmark.py](file:///Users/emrah/Documents/Projeler/EnglishBus/scripts/deps_sentence_benchmark.py) → **`104/104` canlı örnek cümle %100 kapsama**.

---

## 3. Fibonacci Motoru Nedir? (Kelime SRS + Cümle Seçicisi)

EnglishBus v3, geleneksel gün/takvim tabanlı flashcard uygulamalarının aksine **kullanıcının kendi adım sayacı (`current_step`)** üzerinden çalışan sonsuz bir Fibonacci aralıklı tekrar (SRS) motoru kullanır.

### A. Kelime Tekrar Motoru ([srs_engine.py](file:///Users/emrah/Documents/Projeler/EnglishBus/v3/backend/app/services/srs_engine.py))
- **Kanonik Fibonacci Aralıkları:** Bir kelime her tamamlandığında (`repetition_count` `r`), bir sonraki görünme adımı $\mathrm{Fib}(r)$ kadar ileri atılır:
  $$1,\ 1,\ 2,\ 3,\ 5,\ 8,\ 13,\ 21,\ 34,\ 55,\ \dots$$
  Yani 1. adımda öğrenilen kelime sırasıyla `2 → 3 → 5 → 8 → 13 → 21 → 34...` adımlarında sonsuza kadar karşımıza çıkar.
- **`1-4-7-10` Yeni Kelime Kadansı:** Sürekli kurs modunda yeni kelime yalnızca `(step - 1) % 3 == 0` adımlarında (`1, 4, 7, 10, 13...`) eklenir; ara adımlarda yalnızca önceki kelimelerin Fibonacci tekrarları gelir. (Manuel ünite modunda her adımda o üniteden 1 yeni kelime açılır.)
- **O(1) Boş Adım Atlama & Avalanche Guard:** Ne tekrar ne de yeni kelime içeren boş adımlar tek sorguyla atlanır (`_find_next_event_step`). Uzun aradan dönüldüğünde yığılmayı önlemek için tek oturum en fazla **40 kartla** (`MAX_ITEMS_PER_SESSION`) sınırlandırılır.
- **Atomik & İdempotent Tamamlama:** `POST /api/study/complete` çift tıklama korumalıdır; tüm kelimeler ve adım sayacı tek veritabanı transaction'ında güncellenir.

### B. Sistem Genelinde Hizalanmış 3 Tekrar Katmanı
Tüm backend istatistikleri, ünite kilitleri, öğretmen paneli, ana sayfa sayaçları ve cümle motoru aynı Fibonacci katman yapısına göre hizalanmıştır:

| Katman | Tekrar Sayısı (`rep`) | Fibonacci Aralıkları | Sistemdeki Rolü |
| :--- | :---: | :---: | :--- |
| **Yeni** | `1 – 4` | `+1, +1, +2, +3` | İlk 7 adımdaki tanıma ve oturtma fazı (**henüz cümle havuzuna girmez**) |
| **Gelişen** | `5 – 7` | `+5, +8, +13` | **5. tekrarda** ünite **Pekiştirilen (`mastered >= 5`)** sayacına ve **Cümle Pratiği** havuzuna girer |
| **Kalıcı** | `8+` | `+21, +34, +55, ...` | Uzun süreli hafıza fazı; cümle havuzunda kalmaya devam eder ama düşük ağırlıkla pekiştirilir |

### C. Fibonacci Ağırlıklı Cümle Seçicisi ([practice_service.py](file:///Users/emrah/Documents/Projeler/EnglishBus/v3/backend/app/services/practice_service.py))
- **1'er 1'er Kelime Bazlı Açılış (`MIN_SENTENCE_REPETITION_COUNT = 5`):** 5–10–20'li paket blokları yoktur. Kullanıcının `repetition_count >= 5` seviyesine ulaşan her tekil kelimesi anında `known_set` havuzuna girer; `required_words` listesinin tamamı karşılanan cümleler o saniye açılır.
- **Kelime Kovası + Fibonacci Ağırlığı (`compute_word_fibonacci_weight`):** Her açık cümle, içindeki en düşük tekrarlı / en yeni `5+` seviyesine çıkmış kelimenin (`anchor`) kovasına konur. Kova seçim ağırlığı:
  $$W(\mathrm{kelime}) = \frac{1}{\mathrm{Fib}(\max(1, \mathrm{rep} - 4))} \times (\text{1.6 eğer rep}=5) \times (\text{1.4 eğer vadesi gelmişse})$$
  Böylece 5. tekrara yeni ulaşmış kelimeler en yüksek ağırlığı alır, tekrar arttıkça ağırlık `1/Fib` ile yumuşakça azalır ama asla sıfırlanmaz.
- **2 Aşamalı Seçim (`_select_sentences_fibonacci`):**
  - **Aşama A (Taze Kelime Garantisi):** `rep` `5` veya `6` olan en yeni 1–2 kelimeden ilk 1–2 cümle garanti seçilir (yüzlerce eski cümle arasında yeni açılan kelimeler kaybolmaz).
  - **Aşama B (Çeşitlilik + Ağırlıklı Çekim):** Kalan yuvalar kovalardan `W` ağırlığıyla ve aynı oturumda mümkün olduğunca farklı `key_word` tercih edilerek tamamlanır.

---

## 4. Sıfır Hatalı Hibrit Cümle Mimarisi (Saf B + Derleme Zamanı Doğrulama)

Eski v2 kural motorunun canlı kullanımda hatalı cümleler (`"I want a food"`, `"He sleeps in a window"`) ürettiği tespit edildiğinden, çalışma anında rastgele üretim tamamen kapatılmış (**Saf B**) ve veritabanı tabanlı sıfır-hata mimarisine geçilmiştir.

- **Katman 1 — Altın Çekirdek (`403` cümle):** El yapımı doğal günlük diyaloglar ve erken kilit açıcı cümleler ([deps_pre_a1_sentences_seed.py](file:///Users/emrah/Documents/Projeler/EnglishBus/v3/backend/app/services/deps_pre_a1_sentences_seed.py)).
- **Katman 2 — Açık Morfolojik ve Anlamsal Üretici (`4.454` ek cümle):** [deps_pre_a1_hybrid_sentences.py](file:///Users/emrah/Documents/Projeler/EnglishBus/v3/backend/app/services/deps_pre_a1_hybrid_sentences.py) içinde her isim, sıfat, kişi ve mekân için İngilizce artikel/çoğul ve Türkçe tüm hal/iyelik/soru ekleri (`NounEntry`, `HumanAdjEntry`, `ObjAdjEntry`, `PersonEntry`, `PlaceEntry`) açık sözlüklerle tanımlanır; anlamsız eşleşmeler etiketlerle engellenir (`very` + renk yok, `My street` yok, canlı hayvanlara `Give me ten birds` yok, `çorba ye` yok, Türkçe `i → İ` düzeltmesi).
- **Katı Yüzey Denetçisi (`validate_deps_pre_a1_pool`):** Sıfır kesme işareti, %100 token kapsamı (0 OOV), A1+ yasaklı fiil kontrolü (`does, has, did, was, were, will, would`, tekil `am`), `a/an` fonetik uyumu, sayılamaz isim koruması, Türkçe bozuk ek ve soru işareti senkronu kontrolünden geçmeden tek bir cümle bile veritabanına yazılmaz.
- **Sonuç (DEPS Pre-A1):** Toplam **4.857 doğrulanmış cümle**, **300/300 kelime kapsamı** (`#6..300` arası 295 kelimeden **290'ı** öğrendiği anda `>= 1` yeni cümle açar). İlk cümleler `6.` kelimede (`hello, hi, I, you, want, water` `rep >= 5` olunca) açılır.

---

## 5. Uygulamanın Uçtan Uca Çalışma Mantığı

1. **Giriş & Rol Akışı (`auth.py`):** Kullanıcı JWT ile giriş yapar (`student`, `teacher`, `admin`). Bakım modu açıksa yalnızca `admin` girebilir (`503`). Bekleyen öğrenci/öğretmen hesapları admin onayı olmadan giriş yapamaz.
2. **Ana Harita & Tekrar Özeti (`RouteMapView.tsx`, `UkRouteSvg.tsx`):**
   - Üst açılır menüden 3 DEPS kursundan biri seçilir (kullanıcı ayarlarında kalıcı saklanır).
   - **Tıklanabilir 3 Sayaç (`Yeni` · `Gelişen` · `Kalıcı`):** Kutulara tıklandığında `GET /api/courses/{id}/words-by-tier` üzerinden o kategorideki kelimeler modal içinde sırası, anlamı, durak etiketi, tekrar sayısı (`×`) ve İngilizce seslendirme butonuyla listelenir (`>8` kelimede canlı arama açılır).
   - **Seçili Durak Bileti:** Seçili durağın **Görülen (`rep >= 1`)** ve **Pekiştirilen (`rep >= 5`)** ilerleme çubuklarını gösterir. `Bu Durakta Çalış →` veya üstteki `Devam Et →` (sürekli Fibonacci akışı) ya da `Cümle Pratiği` başlatılabilir.
   - **2D Çizgi Roman İngiltere Haritası:** Big Ben, Tower Bridge, Stonehenge ve London Eye temalı dikey güzergâh üzerinde seçili durağa animasyonla hareket eden kırmızı otobüs.
3. **Çalışma Kartı (`StudyView.tsx` & `audio.ts`):**
   - Altın oran (`1:1.618`) bilet kartı tasarımındadır. Eksik görsellerde kırmızı Londra otobüslü posta pulu SVG'si (`MissingImageStamp`) gösterilir.
   - **Ön Yüz (İngilizce):** Açılışta ayara göre otomatik İngilizce ses çalar; resme, metne tıklamak veya `R` tuşu **İngilizce** sesi tekrar çalar.
   - **`GÖSTER` → Arka Yüz (Türkçe):** 300ms gecikmeyle Türkçe ses otomatik çalar. Kart açıldıktan sonra resme, metne tıklamak veya `R` tuşu **Türkçe** sesi çalar.
   - **Ses Katmanı:** Yerel `/assets/.../*.mp3` dosyası varsa doğrudan çalınır; yoksa `/api/audio/tts` (gTTS + SHA-256 disk önbelleği) kullanılır; ağ/ses hatasında tarayıcının Web Speech API'si devreye girer.
   - **`TAMAMLADIM`:** Adımdaki kartlar bitince `POST /api/study/complete` atomik çalışır; yeni durak açıldığında veya günlük hedefe ulaşıldığında kutlama rozeti çıkar.
4. **Ayarlar, Mesajlaşma, Öğretmen & Admin Panelleri:**
   - [SettingsSheet.tsx](file:///Users/emrah/Documents/Projeler/EnglishBus/v3/frontend/src/components/SettingsSheet.tsx): Tema (`Harita Kâğıdı` / `Londra Akşamı`), 3 vurgu rengi, otomatik ses, görsel gizleme, ses hızı (`0.75x–1.25x`), günlük hedef, 20 avatar ve şifre onaylı kurs sıfırlama (`POST /api/study/reset`).
   - [TeacherPanelView.tsx](file:///Users/emrah/Documents/Projeler/EnglishBus/v3/frontend/src/components/TeacherPanelView.tsx): `AB123` davet kodu, `Aktif (<3g) / Pasif (3–6g) / Riskli (7+g)` filtreleme, 7 günlük aktivite grafiği, Top 10 liderlik, öğrenci detayı (`TeacherNote` & `StudentGoal` CRUD) ve toplu ödev mesajı.
   - [AdminPanelView.tsx](file:///Users/emrah/Documents/Projeler/EnglishBus/v3/frontend/src/components/AdminPanelView.tsx): Kullanıcı onay/rol/şifre yönetimi, Kurs/Ünite/Kelime/Cümle CRUD & toplu aktarım, canlı kelime arama, sunucu yedek geçmişi + Merge Restore + dosya yükleyerek geri yükleme, `AdminLog` kayıtları ve `password_hash` maskeli salt-okunur DB görüntüleyici.

---

## 6. Yayındaki 3 DEPS Kursu, 14 Veritabanı Tablosu ve Scriptler

### Yayındaki Kurslar (`v3/backend/englishbus_v3.db`)

| Sıra | Kurs Adı | Slug | Seviye | Ünite | Kelime | Cümle | Medya Durumu |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| 1 | `DEPS Pre-A1` | `deps-pre-a1` | `Pre-A1` | 6 | 300 | **4.857** | 229 görsel + 259/256 MP3 (`kurslar/media/`) + dinamik TTS |
| 2 | `DEPS A1` | `deps-a1` | `A1` | 9 | 450 | 0 | 39 görsel + 48/48 MP3 (`kurslar/media/`) + dinamik TTS |
| 3 | `DEPS A2` | `deps-a2` | `A2` | 18 | 857 | 0 | 857/857 dinamik TTS (`MissingImageStamp`) |
| **Toplam** | **3 yayında DEPS kursu** | — | — | **33** | **1.607** | **4.857** | — |

### 14 Veritabanı Tablosu
`users`, `courses`, `units`, `words`, `sentences`, `user_course_progress`, `user_word_progress`, `translation_cache`, `messages`, `system_settings`, `admin_logs`, `backup_logs`, `teacher_notes`, `student_goals`.

### Temel Otomasyon & Veri Scriptleri
- DEPS Havuz & Sıralama: [build_deps_master_pool.py](file:///Users/emrah/Documents/Projeler/EnglishBus/scripts/build_deps_master_pool.py), [order_and_split_deps.py](file:///Users/emrah/Documents/Projeler/EnglishBus/scripts/order_and_split_deps.py)
- DEPS Denetim & Benchmark: [deps_audit.py](file:///Users/emrah/Documents/Projeler/EnglishBus/scripts/deps_audit.py), [deps_sentence_benchmark.py](file:///Users/emrah/Documents/Projeler/EnglishBus/scripts/deps_sentence_benchmark.py)
- v3 DB İçe Aktarım & Cümle Seed: [import_deps_courses.py](file:///Users/emrah/Documents/Projeler/EnglishBus/v3/backend/scripts/import_deps_courses.py), [seed_deps_pre_a1_sentences.py](file:///Users/emrah/Documents/Projeler/EnglishBus/v3/backend/scripts/seed_deps_pre_a1_sentences.py)

---

## 7. Şimdiye Kadar Yapılan Aşamalar (Özet Kronoloji)

1. **Faz 1A – Faz 3 (v3 Çekirdek & Paneller):** FastAPI + React/Vite tam izole v3 kurulumu, Fibonacci SRS, 2D İngiltere haritası, altın oran çalışma kartı, Admin/Öğretmen/Mesajlaşma ve v2 özellik eşitleme (P0–P3).
2. **Saf B Cümle Altyapısı:** Hatalı canlı üretim kapatılıp `sentences` tablosu, `required_words` bazlı 1'er 1'er kilit açma ve Admin cümle CRUD eklendi.
3. **DEPS Bilimsel Havuz & 3 Kurs:** 1.607 kelimelik DEPS master havuzu oluşturuldu, pedagojik kurallarla sıralanıp `DEPS Pre-A1` (300), `DEPS A1` (450), `DEPS A2` (857) olarak bölündü ve `22/22` denetimden + `104/104` cümle testinden geçirilerek yayına alındı; eski v2 ve A1 Foundation kalıntıları temizlenip aktif medya `kurslar/media/` altına toplandı.
4. **Sıfır Hatalı DEPS Pre-A1 Hibrit Cümle Sistemi:** `403` el yapımı altın çekirdek + `4.454` morfolojik/anlamsal üreticiyle **4.857 sıfır hatalı cümle** (`300/300` kelime kapsamı) oluşturuldu.
5. **Fibonacci Cümle Seçicisi & Sistem Genelinde `5` Tekrar Hizalaması:** Cümle açılış eşiği ve ünite `Pekiştirilen` eşiği **`>= 5`**, ana sayfa/öğretmen 3 katmanı **`Yeni (1–4)` · `Gelişen (5–7)` · `Kalıcı (8+)`** yapıldı; Fibonacci ağırlıklı cümle seçicisi eklendi.
6. **Arayüz İyileştirmeleri:** Ana sayaç etiketleri sadeleştirildi ve tıklanabilir hale getirildi (`words-by-tier` modalı + dinleme/arama); çalışma kartı görsel tıklaması ön yüzde İngilizce / arka yüzde Türkçe ses çalacak şekilde düzeltildi.

---

## 8. Test, Derleme ve Yerel Çalıştırma

- **Backend Test Paketi:** `cd v3/backend && .venv/bin/pytest -v` → **39 / 39 test geçti** (`test_admin_teacher.py`, `test_auth_security.py`, `test_practice_engine.py`, `test_srs_fibonacci.py`, `test_unit_service.py`, `test_v3_parity.py`).
- **Frontend Production Build:** `cd v3/frontend && npm run build` (`tsc -b && vite build`) → **0 hata**.
- **Canlı Yerel Sunucu:** `http://127.0.0.1:8003/` · Öğrenci: `demo / demo123` · Yönetici: `admin / admin123`.

```bash
# Backend testleri
cd v3/backend && .venv/bin/pytest -v

# Frontend production build
cd v3/frontend && npm run build

# DEPS Pre-A1 hibrit cümle seed (idempotent)
v3/backend/.venv/bin/python v3/backend/scripts/seed_deps_pre_a1_sentences.py

# Yerel sunucuyu başlatma
cd v3/backend && .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8003 --reload
```
