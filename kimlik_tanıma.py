import tkinter as tk
from PIL import Image, ImageTk
import cv2
import os
import numpy as np
import pickle
import sqlite3
from datetime import datetime
import sys
import warnings

# Terminal çıktılarını bastır
warnings.filterwarnings('ignore')
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
try:
    cv2.setLogLevel(0)
except:
    pass

# stdout ve stderr'i bastır (OpenCV uyarıları için)
class SuppressOutput:
    def __init__(self):
        self.original_stdout = sys.stdout
        self.original_stderr = sys.stderr
        self.devnull = None
    
    def __enter__(self):
        self.devnull = open(os.devnull, 'w')
        sys.stdout = self.devnull
        sys.stderr = self.devnull
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.devnull:
            self.devnull.close()
        sys.stdout = self.original_stdout
        sys.stderr = self.original_stderr
        return False

# ---------- AYARLAR ----------
DATASET_DIR = "dataset"
MODEL_PATH = "trainer.yml"
LABELS_PATH = "labels.pickle"
PEOPLE_PHOTOS_DIR = "people_photos"
CASCADE_PATH = "haarcascade_frontalface_default.xml"
IMG_WIDTH, IMG_HEIGHT = 200, 200
THUMB_SIZE = (120, 120)
TARGET_IMAGES = 3  # Kaydedilecek fotoğraf sayısı

RECOGNITION_THRESHOLD = 70

DB_PATH = "attendance.db"

# Kolon genişlikleri (veritabanı için)
id_width = 4
sinif_width = 6
ders_width = 12
ogrenci_width = 10
durum_width = 6
saat_width = 10
tarih_width = 12

os.makedirs(DATASET_DIR, exist_ok=True)
os.makedirs(PEOPLE_PHOTOS_DIR, exist_ok=True)

# ---------- VERİTABANI ----------
conn = sqlite3.connect(DB_PATH)
c = conn.cursor()

# Ayarlar tablosu (sınıf ve kamera seçimi için)
c.execute('''CREATE TABLE IF NOT EXISTS settings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    setting_key TEXT UNIQUE,
    setting_value TEXT
)''')

def create_class_table(class_name):
    """Belirtilen sınıf için tablo oluşturur (tablo adı sınıf adı olur)"""
    # SQL injection'dan korunmak için tablo adını güvenli hale getir
    # Sadece alfanumerik karakterlere izin ver
    safe_table_name = ''.join(c for c in class_name if c.isalnum() or c == '_')
    if not safe_table_name:
        safe_table_name = "default_class"
    
    c.execute(f'''CREATE TABLE IF NOT EXISTS "{safe_table_name}" (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sinif TEXT,
        ders TEXT,
        ogrenci TEXT,
        durum TEXT,
        saat TEXT,
        tarih TEXT
    )''')
    conn.commit()
    return safe_table_name

def get_class_table_name(class_name):
    """Sınıf adından güvenli tablo adı oluşturur"""
    safe_table_name = ''.join(c for c in class_name if c.isalnum() or c == '_')
    if not safe_table_name:
        safe_table_name = "default_class"
    return safe_table_name

# Tüm mevcut sınıflar için tabloları oluştur
class_list = ["9A", "9B", "9C", "9D"]
for class_name in class_list:
    create_class_table(class_name)

conn.commit()

# Varsayılan ayarları yükle
def load_settings():
    """Veritabanından ayarları yükle"""
    c.execute("SELECT setting_key, setting_value FROM settings")
    settings = dict(c.fetchall())
    return settings.get('selected_class', '9A'), int(settings.get('selected_camera', '0'))

def save_setting(key, value):
    """Ayarı veritabanına kaydet"""
    c.execute("INSERT OR REPLACE INTO settings (setting_key, setting_value) VALUES (?, ?)", (key, str(value)))
    conn.commit()

# Başlangıç ayarlarını yükle (global değişkenlerden önce)
def initialize_settings():
    """Başlangıç ayarlarını yükle ve uygula"""
    global selected_class, current_camera_index, cap
    loaded_class, saved_camera_index = load_settings()
    selected_class = loaded_class
    # Seçilen sınıf için tablo oluştur
    create_class_table(selected_class)
    if saved_camera_index != current_camera_index:
        cap.release()
        with SuppressOutput():
            cap = cv2.VideoCapture(saved_camera_index)
        if cap.isOpened():
            current_camera_index = saved_camera_index
        else:
            with SuppressOutput():
                cap = cv2.VideoCapture(0)
            current_camera_index = 0
            save_setting('selected_camera', 0)

# ---------- YÜZ TANIMA ----------
face_cascade = cv2.CascadeClassifier(CASCADE_PATH)
try:
    recognizer = cv2.face.LBPHFaceRecognizer_create()
    if os.path.exists(MODEL_PATH):
        recognizer.read(MODEL_PATH)
except AttributeError:
    raise RuntimeError("cv2.face modülü bulunamadı. 'opencv-contrib-python' yükleyin.")

if os.path.exists(LABELS_PATH):
    with open(LABELS_PATH, "rb") as f:
        labels = pickle.load(f)
else:
    labels = {}

# VideoCapture'ı sessizce aç
with SuppressOutput():
    cap = cv2.VideoCapture(0)
current_camera_index = 0
selected_class = "9A"  # Varsayılan sınıf
attendance_active = False
attendance_record = {}
yoklama_kaydedildi = False

# ---------- TKINTER UI ----------
root = tk.Tk()
root.geometry("1200x600")
root.configure(bg="#2C2C2C")

# Başlangıç ayarlarını yükle (UI oluşturulmadan önce)
initialize_settings()

# Başlığı güncelle
root.title(f"Yüz Takip ve Kimlik Tanıma - {selected_class}")

# Sol ve sağ panel
left_frame_width = 400
left_frame = tk.Frame(root, width=left_frame_width, bg="#1C1C1C")
left_frame.pack(side="left", fill="y")
left_frame.pack_propagate(False)

right_frame = tk.Frame(root, bg="#2C2C2C")
right_frame.pack(side="right", fill="both", expand=True)

canvas = tk.Canvas(right_frame, bg="#2C2C2C", highlightthickness=0)
canvas.pack(fill="both", expand=True)

status_label = tk.Label(left_frame, text="Durum: Hazır", fg="white", bg="#1C1C1C",
                        wraplength=350, justify="left")
status_label.pack(pady=(10,6), padx=8)

# ---------- KAMERA SEÇİMİ ----------
def detect_available_cameras():
    """Mevcut kameraları tespit eder"""
    available_cameras = []
    # İlk 10 kamerayı kontrol et
    for i in range(10):
        with SuppressOutput():
            test_cap = cv2.VideoCapture(i)
            if test_cap.isOpened():
                available_cameras.append(i)
                test_cap.release()
    return available_cameras

def change_camera(event=None):
    """Seçilen kameraya geçiş yapar"""
    global cap, current_camera_index
    selected = camera_var.get()
    if selected and "Kamera" in selected:
        try:
            # "Kamera 0" formatından index'i çıkar
            new_index = int(selected.split()[-1])
            if new_index != current_camera_index:
                # Eski kamerayı kapat
                cap.release()
                # Yeni kamerayı aç (sessizce)
                with SuppressOutput():
                    new_cap = cv2.VideoCapture(new_index)
                if new_cap.isOpened():
                    cap = new_cap
                    current_camera_index = new_index
                    status_label.config(text=f"Durum: Kamera {new_index} seçildi.")
                else:
                    status_label.config(text=f"Durum: Kamera {new_index} açılamadı!")
                    # Geri dön
                    with SuppressOutput():
                        cap = cv2.VideoCapture(current_camera_index)
                    new_cap.release()
                    # Menü butonunu eski değere geri al
                    camera_var.set(f"Kamera {current_camera_index}")
        except Exception as e:
            status_label.config(text=f"Durum: Kamera değiştirme hatası: {str(e)}")
            # Hata durumunda eski kameraya geri dön
            try:
                with SuppressOutput():
                    cap = cv2.VideoCapture(current_camera_index)
                camera_var.set(f"Kamera {current_camera_index}")
            except:
                pass

# Kamera seçim arayüzü - Profesyonel tasarım
camera_frame = tk.Frame(left_frame, bg="#1C1C1C", relief="flat")
camera_frame.pack(pady=(0,15), padx=12, fill="x")

# Başlık frame'i
camera_title_frame = tk.Frame(camera_frame, bg="#1C1C1C")
camera_title_frame.pack(fill="x", pady=(0,8))

tk.Label(camera_title_frame, text="📹 Kamera Seçimi", 
         fg="#E0E0E0", bg="#1C1C1C", font=("Segoe UI", 10, "bold")).pack(side="left")

available_cameras = detect_available_cameras()
camera_options = [f"Kamera {i}" for i in available_cameras] if available_cameras else ["Kamera 0"]

# Kamera seçim butonu ve menü - Modern tasarım
camera_var = tk.StringVar()
if camera_options:
    camera_var.set(camera_options[0])

# Buton için container frame (gölge efekti için)
camera_button_container = tk.Frame(camera_frame, bg="#0F0F0F", relief="flat")
camera_button_container.pack(fill="x", pady=(0,0))

# Ana buton frame
camera_button_frame = tk.Frame(camera_button_container, bg="#2C3E50", relief="flat", bd=0)
camera_button_frame.pack(fill="x", padx=2, pady=2)

camera_menu_button = tk.Menubutton(camera_button_frame, 
                                    textvariable=camera_var, 
                                    bg="#34495E", 
                                    fg="#FFFFFF", 
                                    relief="flat",
                                    bd=0,
                                    font=("Segoe UI", 9),
                                    cursor="hand2",
                                    activebackground="#4A6FA5",
                                    activeforeground="#FFFFFF",
                                    padx=15,
                                    pady=10,
                                    anchor="w",
                                    justify="left")
camera_menu_button.pack(fill="x", padx=0, pady=0)

# Hover efektleri için
def on_camera_button_enter(e):
    camera_menu_button.config(bg="#4A6FA5")
    camera_button_frame.config(bg="#4A6FA5")

def on_camera_button_leave(e):
    camera_menu_button.config(bg="#34495E")
    camera_button_frame.config(bg="#2C3E50")

camera_menu_button.bind("<Enter>", on_camera_button_enter)
camera_menu_button.bind("<Leave>", on_camera_button_leave)

# Menü tasarımı
camera_menu = tk.Menu(camera_menu_button, 
                     tearoff=0, 
                     bg="#2C3E50", 
                     fg="#FFFFFF",
                     activebackground="#4A6FA5",
                     activeforeground="#FFFFFF",
                     selectcolor="#34495E",
                     font=("Segoe UI", 9),
                     bd=0,
                     relief="flat")
camera_menu_button.config(menu=camera_menu)

def on_camera_select(camera_name):
    """Kamera seçildiğinde çağrılır"""
    camera_var.set(camera_name)
    change_camera()

for cam_option in camera_options:
    camera_menu.add_command(label=f"  {cam_option}", 
                           command=lambda opt=cam_option: on_camera_select(opt))

# Kamera seçildiğinde veritabanına kaydet
def on_camera_select_with_save(camera_name):
    """Kamera seçildiğinde çağrılır ve veritabanına kaydeder"""
    on_camera_select(camera_name)
    # Kamera index'ini al ve kaydet
    try:
        cam_index = int(camera_name.split()[-1])
        save_setting('selected_camera', cam_index)
    except:
        pass

# Kamera seçim fonksiyonunu güncelle
camera_menu_button.config(menu=None)  # Eski menüyü kaldır
camera_menu = tk.Menu(camera_menu_button, 
                     tearoff=0, 
                     bg="#2C3E50", 
                     fg="#FFFFFF",
                     activebackground="#4A6FA5",
                     activeforeground="#FFFFFF",
                     selectcolor="#34495E",
                     font=("Segoe UI", 9),
                     bd=0,
                     relief="flat")
camera_menu_button.config(menu=camera_menu)

for cam_option in camera_options:
    camera_menu.add_command(label=f"  {cam_option}", 
                           command=lambda opt=cam_option: on_camera_select_with_save(opt))

# ---------- SINIF SEÇİMİ ----------
def change_class(class_name):
    """Seçilen sınıfı değiştirir ve veritabanına kaydeder"""
    global selected_class
    selected_class = class_name
    save_setting('selected_class', class_name)
    # Sınıf için tablo oluştur (yoksa)
    create_class_table(selected_class)
    # Başlık label'ını güncelle
    class_title_label.config(text=f"📚 Sınıf: {selected_class}")
    # Pencere başlığını güncelle
    root.title(f"Yüz Takip ve Kimlik Tanıma - {selected_class}")
    status_label.config(text=f"Durum: Sınıf {selected_class} seçildi.")

# Sınıf seçim arayüzü - Profesyonel tasarım
class_frame = tk.Frame(left_frame, bg="#1C1C1C", relief="flat")
class_frame.pack(pady=(0,15), padx=12, fill="x")

# Başlık frame'i
class_title_frame = tk.Frame(class_frame, bg="#1C1C1C")
class_title_frame.pack(fill="x", pady=(0,8))

class_title_label = tk.Label(class_title_frame, text=f"📚 Sınıf: {selected_class}", 
         fg="#E0E0E0", bg="#1C1C1C", font=("Segoe UI", 10, "bold"))
class_title_label.pack(side="left")

class_options = ["9A", "9B", "9C", "9D"]

# Sınıf seçim butonu ve menü - Modern tasarım
class_var = tk.StringVar()
class_var.set(selected_class)

# Buton için container frame (gölge efekti için)
class_button_container = tk.Frame(class_frame, bg="#0F0F0F", relief="flat")
class_button_container.pack(fill="x", pady=(0,0))

# Ana buton frame
class_button_frame = tk.Frame(class_button_container, bg="#2C3E50", relief="flat", bd=0)
class_button_frame.pack(fill="x", padx=2, pady=2)

class_menu_button = tk.Menubutton(class_button_frame, 
                                    textvariable=class_var, 
                                    bg="#34495E", 
                                    fg="#FFFFFF", 
                                    relief="flat",
                                    bd=0,
                                    font=("Segoe UI", 9),
                                    cursor="hand2",
                                    activebackground="#4A6FA5",
                                    activeforeground="#FFFFFF",
                                    padx=15,
                                    pady=10,
                                    anchor="w",
                                    justify="left")
class_menu_button.pack(fill="x", padx=0, pady=0)

# Hover efektleri için
def on_class_button_enter(e):
    class_menu_button.config(bg="#4A6FA5")
    class_button_frame.config(bg="#4A6FA5")

def on_class_button_leave(e):
    class_menu_button.config(bg="#34495E")
    class_button_frame.config(bg="#2C3E50")

class_menu_button.bind("<Enter>", on_class_button_enter)
class_menu_button.bind("<Leave>", on_class_button_leave)

# Menü tasarımı
class_menu = tk.Menu(class_menu_button, 
                     tearoff=0, 
                     bg="#2C3E50", 
                     fg="#FFFFFF",
                     activebackground="#4A6FA5",
                     activeforeground="#FFFFFF",
                     selectcolor="#34495E",
                     font=("Segoe UI", 9),
                     bd=0,
                     relief="flat")
class_menu_button.config(menu=class_menu)

def on_class_select(class_name):
    """Sınıf seçildiğinde çağrılır"""
    class_var.set(class_name)
    change_class(class_name)

for class_option in class_options:
    class_menu.add_command(label=f"  {class_option}", 
                           command=lambda opt=class_option: on_class_select(opt))

# ---------- SOL PANEL ----------
tk.Label(left_frame, text="Tanımlanan Kişiler:", fg="white", bg="#1C1C1C").pack(pady=(8,0))

# Liste ve yoklama sütunu için frame
people_frame = tk.Frame(left_frame, bg="#1C1C1C")
people_frame.pack(padx=10, fill="both", expand=True)

people_listbox = tk.Listbox(people_frame, height=20, bg="#333333", fg="white")
people_listbox.pack(side="left", fill="both", expand=True)

attendance_listbox = tk.Listbox(people_frame, height=20, bg="#1C1C1C", fg="white")
attendance_listbox.pack(side="left", padx=(5,0), fill="y")

def get_known_people():
    names=[]
    for f in os.listdir(PEOPLE_PHOTOS_DIR):
        if f.lower().endswith((".jpg",".jpeg",".png")):
            names.append(os.path.splitext(f)[0])
    for d in os.listdir(DATASET_DIR):
        if os.path.isdir(os.path.join(DATASET_DIR,d)) and d not in names:
            names.append(d)
    return sorted(names,key=str.lower)

def refresh_known_list():
    people_listbox.delete(0,"end")
    attendance_listbox.delete(0,"end")
    known=get_known_people()
    for p in known:
        people_listbox.insert("end",p)
        status = attendance_record.get(p,"")
        attendance_listbox.insert("end",status)

# ---------- YENİ KİŞİ EKLE PENCERESİ ----------
def open_add_person_window():
    add_win = tk.Toplevel(root)
    add_win.title("Yeni Kişi Ekle")
    add_win.geometry("400x300")
    add_win.configure(bg="#2C2C2C")

    tk.Label(add_win, text="Kişi Adı:", fg="white", bg="#2C2C2C").pack(pady=(10,2))
    name_entry_win = tk.Entry(add_win)
    name_entry_win.pack(pady=5, padx=10, fill="x")

    def add_person_action():
        global TARGET_IMAGES
        name = name_entry_win.get().strip()
        if not name:
            status_label.config(text="Durum: Önce bir isim girin.")
            return
        capture_count = 0
        while capture_count < TARGET_IMAGES:
            ret, frame = cap.read()
            if not ret: continue
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray,1.1,5, minSize=(30,30))
            for (x,y,w,h) in faces:
                roi_gray = cv2.resize(gray[y:y+h, x:x+w], (IMG_WIDTH, IMG_HEIGHT))
                roi_color = cv2.resize(frame[y:y+h, x:x+w], (IMG_WIDTH, IMG_HEIGHT))
                person_dir=os.path.join(DATASET_DIR,name)
                os.makedirs(person_dir, exist_ok=True)
                ts=datetime.now().strftime("%Y%m%d%H%M%S%f")
                cv2.imwrite(os.path.join(person_dir,f"{ts}.jpg"), roi_gray)
                thumb_path=os.path.join(PEOPLE_PHOTOS_DIR,f"{name}.jpg")
                try:
                    thumb=cv2.resize(roi_color, THUMB_SIZE)
                    cv2.imwrite(thumb_path, thumb)
                except:
                    cv2.imwrite(thumb_path,roi_gray)
                capture_count += 1
            add_win.update()
        refresh_known_list()
        status_label.config(text=f"Durum: {name} kaydedildi ve model eğitiliyor...")
        train_recognizer()
        status_label.config(text=f"Durum: {name} kaydedildi ve model eğitildi.")
        add_win.destroy()

    tk.Button(add_win, text="Kişiyi Ekle", command=add_person_action, bg="#4CAF50", fg="white").pack(pady=15)

tk.Button(left_frame, text="Yeni Kişi Ekle", command=open_add_person_window,
          bg="#2196F3", fg="white").pack(pady=6, padx=12, fill="x")

# ---------- YOKLAMA BUTONLARI ----------
def start_attendance():
    global attendance_active, attendance_record, yoklama_kaydedildi, selected_class, current_camera_index
    # Ayarların veritabanında olup olmadığını kontrol et
    c.execute("SELECT setting_key FROM settings WHERE setting_key IN ('selected_class', 'selected_camera')")
    existing_settings = [row[0] for row in c.fetchall()]
    
    # Eğer sınıf ayarı yoksa varsayılan değeri kaydet
    if 'selected_class' not in existing_settings:
        selected_class = "9A"
        save_setting('selected_class', selected_class)
        create_class_table(selected_class)
        # UI'yi güncelle
        if 'class_var' in globals():
            class_var.set(selected_class)
            class_title_label.config(text=f"📚 Sınıf: {selected_class}")
        root.title(f"Yüz Takip ve Kimlik Tanıma - {selected_class}")
    
    # Eğer kamera ayarı yoksa varsayılan kamerayı kaydet
    if 'selected_camera' not in existing_settings:
        save_setting('selected_camera', current_camera_index)
        if 'camera_var' in globals():
            camera_var.set(f"Kamera {current_camera_index}")
    
    attendance_active = True
    yoklama_kaydedildi = False
    for p in get_known_people():
        attendance_record[p] = "Yok"
    refresh_known_list()
    status_label.config(text="Durum: Yoklama başladı.")

tk.Button(left_frame, text="Yoklamayı Başlat", bg="#4CAF50", fg="white",
          command=start_attendance).pack(pady=4, padx=12, fill="x")

# ---------- YÜZ TANIMA FONKSİYONLARI ----------
def train_recognizer():
    global recognizer, labels
    training_images=[]
    training_labels=[]
    labels={}
    current_label=0
    for person_name in os.listdir(DATASET_DIR):
        person_path=os.path.join(DATASET_DIR,person_name)
        if not os.path.isdir(person_path): continue
        labels[current_label]=person_name
        for img_name in os.listdir(person_path):
            if not img_name.lower().endswith(".jpg"): continue
            img=cv2.imread(os.path.join(person_path,img_name),cv2.IMREAD_GRAYSCALE)
            if img is None: continue
            img=cv2.resize(img,(IMG_WIDTH,IMG_HEIGHT))
            training_images.append(img)
            training_labels.append(current_label)
        current_label+=1
    if len(training_images)==0: return
    recognizer=cv2.face.LBPHFaceRecognizer_create()
    recognizer.train(training_images,np.array(training_labels))
    recognizer.write(MODEL_PATH)
    with open(LABELS_PATH,"wb") as f: pickle.dump(labels,f)

# ---------- GÖRÜNTÜ GÜNCELLEME ----------
def update_frame():
    global attendance_active, attendance_record
    ret, frame = cap.read()
    if ret:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = face_cascade.detectMultiScale(gray,1.1,5, minSize=(30,30))
        for (x,y,w,h) in faces:
            roi_gray = cv2.resize(gray[y:y+h,x:x+w], (IMG_WIDTH, IMG_HEIGHT))
            display_name = None
            if attendance_active and os.path.exists(MODEL_PATH) and os.path.exists(LABELS_PATH):
                try:
                    label_id, conf = recognizer.predict(roi_gray)
                    if conf < RECOGNITION_THRESHOLD:
                        display_name = labels.get(label_id,"Bilinmiyor")
                        if display_name in attendance_record and attendance_record[display_name] != "Var":
                            attendance_record[display_name] = "Var"

                            # Veritabanına ekle (seçilen sınıfın tablosuna)
                            now = datetime.now()
                            tarih = now.strftime("%Y-%m-%d")
                            saat = now.strftime("%H:%M:%S")
                            table_name = get_class_table_name(selected_class)
                            # Tablo yoksa oluştur
                            create_class_table(selected_class)
                            c.execute(f'INSERT INTO "{table_name}" (sinif, ders, ogrenci, durum, saat, tarih) VALUES (?,?,?,?,?,?)',
                                      (selected_class,"Matematik",display_name,"Var",saat,tarih))
                            conn.commit()

                            refresh_known_list()
                    else:
                        display_name = "Bilinmiyor"
                except:
                    display_name = "Hata"

        # Yoklama durumu kontrolü: tüm kayıtlılar Var veya Yok atanmışsa durdur
        if attendance_active and all(v in ["Var","Yok"] for v in attendance_record.values()):
            attendance_active = False
            # Yok durumundaki öğrencileri veritabanına kaydet (sadece bir kez)
            global yoklama_kaydedildi
            if not yoklama_kaydedildi:
                now = datetime.now()
                tarih = now.strftime("%Y-%m-%d")
                saat = now.strftime("%H:%M:%S")
                table_name = get_class_table_name(selected_class)
                # Tablo yoksa oluştur
                create_class_table(selected_class)
                for ogrenci, durum in attendance_record.items():
                    if durum == "Yok":
                        c.execute(f'INSERT INTO "{table_name}" (sinif, ders, ogrenci, durum, saat, tarih) VALUES (?,?,?,?,?,?)',
                                  (selected_class,"Matematik",ogrenci,"Yok",saat,tarih))
                conn.commit()
                yoklama_kaydedildi = True
            status_label.config(text="Durum: Yoklama tamamlandı.")

        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(frame_rgb)
        canvas_width, canvas_height = canvas.winfo_width(), canvas.winfo_height()
        if canvas_width > 0 and canvas_height > 0:
            img = img.resize((canvas_width, canvas_height))
        imgtk = ImageTk.PhotoImage(image=img)
        canvas.imgtk = imgtk
        canvas.create_image(0,0,anchor='nw',image=imgtk)

    root.after(10, update_frame)

# ---------- BAŞLAT ----------
# Sınıf seçim butonunu güncelle
class_var.set(selected_class)
class_title_label.config(text=f"📚 Sınıf: {selected_class}")
# Kamera seçim butonunu güncelle
camera_var.set(f"Kamera {current_camera_index}")

update_frame()
refresh_known_list()
root.protocol("WM_DELETE_WINDOW", lambda:[cap.release(),conn.close(),root.destroy()])
root.mainloop()




#---------------------EKLENECEKLER---------------------
# VERİTABANINA SINIF EKLEMEK
# KAMERA SEÇİMİ (eklendi ve çalışıyor.)
