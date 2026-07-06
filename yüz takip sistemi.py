import tkinter as tk
from PIL import Image, ImageTk
import cv2
import os
import numpy as np
import pickle
from datetime import datetime

# ---------- AYARLAR ----------
DATASET_DIR = "dataset"
MODEL_PATH = "trainer.yml"
LABELS_PATH = "labels.pickle"
PEOPLE_PHOTOS_DIR = "people_photos"
CASCADE_PATH = "haarcascade_frontalface_default.xml"
IMG_WIDTH, IMG_HEIGHT = 200, 200
THUMB_SIZE = (120, 120)
TARGET_IMAGES = 3  # Kaydedilecek fotoğraf sayısı

os.makedirs(DATASET_DIR, exist_ok=True)
os.makedirs(PEOPLE_PHOTOS_DIR, exist_ok=True)

# ---------- YÜZ TANIMA ----------
face_cascade = cv2.CascadeClassifier(CASCADE_PATH)
recognizer = cv2.face.LBPHFaceRecognizer_create()
if os.path.exists(MODEL_PATH):
    recognizer.read(MODEL_PATH)

labels = {}
if os.path.exists(LABELS_PATH):
    with open(LABELS_PATH, "rb") as f:
        labels = pickle.load(f)

cap = cv2.VideoCapture(0)

# ---------- TKINTER UI ----------
root = tk.Tk()
root.title("Yüz Takip ve Kimlik Tanıma")
root.geometry("1200x600")
root.configure(bg="#2C2C2C")

# Sol ve sağ panel
left_frame = tk.Frame(root, width=350, bg="#1C1C1C")
left_frame.pack(side="left", fill="y")
left_frame.pack_propagate(False)

right_frame = tk.Frame(root, bg="#2C2C2C")
right_frame.pack(side="right", fill="both", expand=True)
canvas = tk.Canvas(right_frame, bg="#2C2C2C", highlightthickness=0)
canvas.pack(fill="both", expand=True)

top_right_text = tk.Label(right_frame, text="", bg="#2E2E2E", fg="white",
                           font=("Arial", 14, "bold"), padx=8, pady=6)
top_right_text.place(relx=0.99, rely=0.01, anchor='ne')

# ---------- SOL PANEL ----------
tk.Label(left_frame, text="Kişi Adı:", fg="white", bg="#1C1C1C").pack(pady=(10,0))
name_entry = tk.Entry(left_frame)
name_entry.pack(pady=5, padx=10, fill="x")

tk.Label(left_frame, text="Bilinen Kişiler:", fg="white", bg="#1C1C1C").pack(pady=(8,0))
people_listbox = tk.Listbox(left_frame, height=4)
people_listbox.pack(padx=10, fill="x", pady=(0,6))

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
    for p in get_known_people(): people_listbox.insert("end",p)

def on_people_select(evt):
    sel = people_listbox.curselection()
    if sel:
        top_right_text.config(text=people_listbox.get(sel[0]))
people_listbox.bind("<<ListboxSelect>>", on_people_select)

recognize_var = tk.BooleanVar(value=True)
tk.Checkbutton(left_frame, text="Tanımayı Aç", var=recognize_var, bg="#1C1C1C", fg="white", selectcolor="#1C1C1C").pack(pady=6)

threshold_scale = tk.Scale(left_frame, from_=20, to=200, orient="horizontal",
                           label="Güven Eşiği (max)", bg="#1C1C1C", fg="white")
threshold_scale.set(70)
threshold_scale.pack(pady=4)

status_label = tk.Label(left_frame, text="Durum: Hazır", fg="white", bg="#1C1C1C", wraplength=300, justify="left")
status_label.pack(pady=(10,6), padx=8)

# Sliderlar
slider_frame = tk.Frame(left_frame, bg="#1C1C1C")
slider_frame.pack(pady=(10,0))
slider_info = [("Kırmızı",0,255,0),("Yeşil",0,255,255),("Mavi",0,255,0),("Kalınlık",1,5,2)]
sliders=[]
for name,mn,mx,val in slider_info:
    row=tk.Frame(slider_frame,bg="#1C1C1C")
    row.pack(anchor="w",pady=3)
    lbl=tk.Label(row,text=f"{name}:",fg="white",bg="#1C1C1C",width=9,anchor="w")
    lbl.pack(side="left")
    sld=tk.Scale(row,from_=mn,to=mx,orient='horizontal',bg="#1C1C1C",fg="white",length=150)
    sld.set(val)
    sld.pack(side="left")
    sliders.append(sld)

# ---------- KAYIT & EĞİT ----------
def save_face_image(name,img_gray):
    person_dir=os.path.join(DATASET_DIR,name)
    os.makedirs(person_dir, exist_ok=True)
    ts=datetime.now().strftime("%Y%m%d%H%M%S")
    cv2.imwrite(os.path.join(person_dir,f"{ts}.jpg"), img_gray)

def train_recognizer():
    global recognizer, labels
    recognizer = cv2.face.LBPHFaceRecognizer_create()
    labels={}
    X, y = [], []
    current_label=0
    for person in os.listdir(DATASET_DIR):
        person_path=os.path.join(DATASET_DIR, person)
        if not os.path.isdir(person_path): continue
        labels[current_label] = person
        for img_name in os.listdir(person_path):
            img_path=os.path.join(person_path,img_name)
            img=cv2.imread(img_path, cv2.IMREAD_GRAYSCALE)
            if img is not None:
                X.append(cv2.resize(img,(IMG_WIDTH,IMG_HEIGHT)))
                y.append(current_label)
        current_label+=1
    if X:
        recognizer.train(X,np.array(y))
        recognizer.write(MODEL_PATH)
        with open(LABELS_PATH,"wb") as f: pickle.dump(labels,f)

def add_person_window():
    win = tk.Toplevel(root)
    win.title("Yeni Kişi Ekle")
    win.geometry("300x150")
    tk.Label(win,text="İsim:").pack(pady=5)
    entry=tk.Entry(win)
    entry.pack(pady=5)
    def save_person():
        name=entry.get().strip()
        if not name: return
        count=0
        status_label.config(text=f"{name} kaydediliyor...")
        while count<TARGET_IMAGES:
            ret, frame = cap.read()
            if not ret: continue
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            faces = face_cascade.detectMultiScale(gray,1.1,5)
            for (x,y,w,h) in faces:
                roi = cv2.resize(gray[y:y+h,x:x+w],(IMG_WIDTH,IMG_HEIGHT))
                save_face_image(name,roi)
                count+=1
            win.update()
        train_recognizer()
        recognizer.read(MODEL_PATH)
        refresh_known_list()
        status_label.config(text=f"{name} kaydedildi ve model eğitildi!")
        win.destroy()
    tk.Button(win,text="Kişiyi Ekle",command=save_person,bg="#4CAF50",fg="white").pack(pady=10)

# Butonlar yan yana
btn_frame = tk.Frame(left_frame, bg="#1C1C1C")
btn_frame.pack(pady=8)
tk.Button(btn_frame,text="Yeni Kişi Ekle",command=add_person_window,bg="#2196F3",fg="white",width=14).pack(side="left",padx=4)
tk.Button(btn_frame,text="Modeli Sıfırla",command=lambda:[os.remove(p) for p in (MODEL_PATH,LABELS_PATH) if os.path.exists(p)],
          bg="#FF8C00",fg="white",width=14).pack(side="left",padx=4)

# Çıkış butonu
def exit_program():
    cap.release()
    root.destroy()
tk.Button(left_frame,text="Çıkış",command=exit_program,bg="#FF4C4C",fg="white",
          font=("Arial",12,"bold")).pack(side="bottom",pady=20,padx=20,fill="x")

# ---------- GÖRÜNTÜ GÜNCELLEME ----------
def update_frame():
    ret, frame = cap.read()
    if ret:
        gray=cv2.cvtColor(frame,cv2.COLOR_BGR2GRAY)
        faces=face_cascade.detectMultiScale(gray,1.1,5)
        r,g,b,th=[s.get() for s in sliders]
        for (x,y,w,h) in faces:
            roi=cv2.resize(gray[y:y+h,x:x+w],(IMG_WIDTH,IMG_HEIGHT))
            display_name="Unknown"
            if recognize_var.get() and os.path.exists(MODEL_PATH):
                try:
                    label_id, conf = recognizer.predict(roi)
                    if conf < threshold_scale.get():
                        display_name = labels.get(label_id,"Bilinmiyor")
                except:
                    pass
            cv2.rectangle(frame,(x,y),(x+w,y+h),(b,g,r),th)
            cv2.putText(frame,display_name,(x,y-10),cv2.FONT_HERSHEY_SIMPLEX,0.7,(b,g,r),2)
            top_right_text.config(text=display_name)
        frame_rgb=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
        img=Image.fromarray(frame_rgb)
        cw,ch=canvas.winfo_width(),canvas.winfo_height()
        if cw>0 and ch>0: img=img.resize((cw,ch))
        imgtk=ImageTk.PhotoImage(image=img)
        canvas.imgtk=imgtk
        canvas.create_image(0,0,anchor='nw',image=imgtk)
    root.after(10,update_frame)

update_frame()
refresh_known_list()
root.protocol("WM_DELETE_WINDOW", exit_program)
root.mainloop()
