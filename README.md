# 🎯 Face Tracking & Attendance System

> Gerçek zamanlı yüz tanıma ve otomatik yoklama takip sistemi.

![Python](https://img.shields.io/badge/Python-3.8+-blue?style=flat-square&logo=python)
![OpenCV](https://img.shields.io/badge/OpenCV-4.x-green?style=flat-square&logo=opencv)
![SQLite](https://img.shields.io/badge/SQLite-Database-orange?style=flat-square&logo=sqlite)
![Built with Amazon Q](https://img.shields.io/badge/Built%20with-Amazon%20Q%20Developer-orange?style=flat-square&logo=amazonaws)
![AI Powered](https://img.shields.io/badge/AI-Powered-purple?style=flat-square&logo=amazonaws)

---

## 🤖 AI Destekli Geliştirme

Bu proje, **Amazon Q Developer** yapay zeka asistanı ile birlikte geliştirilmiştir. Kodun mimarisi, veritabanı yapısı, arayüz tasarımı ve yüz tanıma algoritmasının entegrasyonu süreçlerinde AI destekli geliştirme yöntemleri kullanılmıştır. Bu sayede daha temiz, daha güvenli ve daha sürdürülebilir bir kod tabanı elde edilmiştir.

---

## 🛠️ Geliştirme Süreci

Bu proje **Amazon Q Developer** kullanılarak geliştirilmiştir. Kod yazımı, hata ayıklama ve mimari kararlar sürecinde Amazon Q Developer'dan yararlanılmıştır. Tüm kod insan tarafından gözden geçirilmiş ve test edilmiştir.

---

## 📌 Proje Hakkında

Bu sistem; okullarda, kurumlarda veya herhangi bir ortamda **kamera aracılığıyla yüzleri otomatik olarak tanıyarak yoklama tutan** masaüstü bir uygulamadır. Kullanıcı dostu Tkinter arayüzü sayesinde teknik bilgiye gerek kalmadan kolayca kullanılabilir.

---

## ✨ Özellikler

- 🔍 **Gerçek Zamanlı Yüz Tespiti** — OpenCV Haar Cascade ile anlık yüz algılama
- 🧠 **LBPH Yüz Tanıma** — Local Binary Pattern Histogram algoritması ile kişi tanıma
- 📋 **Otomatik Yoklama** — Tanınan kişiler otomatik olarak "Var" / "Yok" şeklinde işaretlenir
- 🏫 **Çoklu Sınıf Desteği** — 9A, 9B, 9C, 9D gibi farklı sınıflar için ayrı yoklama tabloları
- 📹 **Çoklu Kamera Desteği** — Bağlı tüm kameralar otomatik tespit edilir, kolayca geçiş yapılır
- 🗄️ **SQLite Veritabanı** — Tüm yoklama kayıtları tarih ve saat bilgisiyle saklanır
- 🖥️ **Veritabanı Görüntüleyici** — Ayrı bir GUI ile tüm kayıtlar kolayca incelenebilir
- ➕ **Kolay Kişi Ekleme** — Kamera karşısında birkaç saniyede yeni kişi kaydı
- 💾 **Kalıcı Ayarlar** — Seçilen sınıf ve kamera ayarları veritabanında saklanır

---

## 🖼️ Arayüz

```
┌─────────────────────┬──────────────────────────────────┐
│   📹 Kamera Seçimi  │                                  │
│   📚 Sınıf: 9A      │                                  │
│                     │        CANLI KAMERA GÖRÜNTÜSÜ    │
│   Tanımlanan Kişiler│                                  │
│   ┌───────────────┐ │                                  │
│   │ Ahmet    | Var│ │                                  │
│   │ Mehmet   | Yok│ │                                  │
│   │ Ayşe     | Var│ │                                  │
│   └───────────────┘ │                                  │
│  [Yeni Kişi Ekle]   │                                  │
│  [Yoklamayı Başlat] │                                  │
└─────────────────────┴──────────────────────────────────┘
```

---

## 🚀 Kurulum

### 1. Gereksinimler

```bash
pip install opencv-contrib-python Pillow numpy
```

### 2. Repoyu Klonla

```bash
git clone https://github.com/omrfrk8822-code/Yuz-tanima-ve-akilli-yoklama-sistemi.git
cd face-tracking-attendance
```

### 3. Uygulamayı Başlat

```bash
# Ana yoklama sistemi
python kimlik_tanıma.py

# Veritabanı görüntüleyici
python "Veritabanı okuyucu.py"
```

---

## 📖 Kullanım

### Yeni Kişi Ekleme
1. **"Yeni Kişi Ekle"** butonuna tıkla
2. Kişinin adını gir
3. Kişi kameraya baksın — sistem otomatik olarak yüz fotoğraflarını kaydeder
4. Model otomatik olarak yeniden eğitilir

### Yoklama Alma
1. Sınıfı seç (9A, 9B, ...)
2. **"Yoklamayı Başlat"** butonuna tıkla
3. Öğrenciler kameraya geçtikçe otomatik olarak "Var" işaretlenir
4. Yoklama tamamlandığında tüm kayıtlar veritabanına yazılır

### Kayıtları Görüntüleme
```bash
python "Veritabanı okuyucu.py"
```
Açılan arayüzden `attendance.db` dosyasını aç, istediğin sınıfın tablosunu seç.

---

## 🗂️ Proje Yapısı

```
face-tracking-attendance/
│
├── kimlik_tanıma.py              # Ana uygulama
├── Veritabanı okuyucu.py         # DB görüntüleyici
├── haarcascade_frontalface_default.xml  # Yüz tespit modeli
├── requirements.txt
└── README.md
```

> `dataset/`, `people_photos/`, `trainer.yml`, `attendance.db` dosyaları `.gitignore` ile hariç tutulmuştur. Uygulama ilk çalıştırıldığında otomatik oluşturulur.

---

## 🛠️ Kullanılan Teknolojiler

| Teknoloji | Kullanım Amacı |
|---|---|
| Python 3 | Ana programlama dili |
| OpenCV (contrib) | Yüz tespiti ve LBPH tanıma |
| Tkinter | Masaüstü GUI |
| SQLite3 | Yoklama veritabanı |
| Pillow | Görüntü işleme |
| Amazon Q Developer | Geliştirme sürecinde kullanılan AI asistanı |
| Amazon Q Developer | AI destekli geliştirme |

---

## ⚙️ Nasıl Çalışır?

```
Kamera → Haar Cascade (Yüz Tespiti) → LBPH Algoritması (Kimlik Tanıma)
                                              ↓
                                    Güven Skoru < 70?
                                       ↓         ↓
                                      Evet       Hayır
                                       ↓         ↓
                                   Kişi Tanındı  Bilinmiyor
                                       ↓
                              SQLite'a Kaydet (Var/Yok)
```

---

## 🔒 Gizlilik

Bu repo kişisel yüz verisi, fotoğraf veya yoklama kaydı içermez. Tüm veriler yalnızca yerel makinenizde saklanır.

---

## 📄 Lisans

MIT License — dilediğiniz gibi kullanabilirsiniz.
