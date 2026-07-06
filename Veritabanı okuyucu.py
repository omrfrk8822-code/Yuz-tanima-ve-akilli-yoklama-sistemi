import tkinter as tk
from tkinter import ttk, filedialog, messagebox, simpledialog
import sqlite3
import os

class VeritabaniGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Veritabanı Yöneticisi")
        self.geometry("900x600")
        self.style = ttk.Style(self)
        self.style.theme_use('clam')  # Daha modern tema

        self.conn = None
        self.current_db = None

        # Menü
        menubar = tk.Menu(self)
        dosya_menu = tk.Menu(menubar, tearoff=0)
        dosya_menu.add_command(label="Yeni Veritabanı Oluştur", command=self.yeni_veritabani_olustur)
        dosya_menu.add_command(label="Veritabanı Aç", command=self.veritabani_ac)
        dosya_menu.add_separator()
        dosya_menu.add_command(label="Tablo Ekle", command=self.tablo_ekle)
        dosya_menu.add_command(label="Kayıt Ekle", command=self.kayit_ekle)
        menubar.add_cascade(label="Dosya", menu=dosya_menu)
        self.config(menu=menubar)

        # Panedwindow
        self.pane = ttk.Panedwindow(self, orient=tk.HORIZONTAL)
        self.pane.pack(fill=tk.BOTH, expand=True)

        # Sol taraf tablo listesi
        sol_frame = ttk.Frame(self.pane, width=250)
        self.pane.add(sol_frame, weight=1)
        ttk.Label(sol_frame, text="Tablolar:", font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=10, pady=5)

        self.tablo_listbox = tk.Listbox(sol_frame)
        self.tablo_listbox.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        self.tablo_listbox.bind("<<ListboxSelect>>", self.tablo_secildi)

        # Sağ taraf tablo içeriği
        sag_frame = ttk.Frame(self.pane)
        self.pane.add(sag_frame, weight=4)
        ttk.Label(sag_frame, text="Tablo İçeriği:", font=("Segoe UI", 12, "bold")).pack(anchor="w", padx=10, pady=5)

        # Kaydırılabilir Text widget
        self.veri_text = tk.Text(sag_frame, wrap="none")
        self.veri_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # Yatay ve Dikey scrollbar
        xscroll = ttk.Scrollbar(sag_frame, orient=tk.HORIZONTAL, command=self.veri_text.xview)
        xscroll.pack(fill=tk.X, side=tk.BOTTOM)
        yscroll = ttk.Scrollbar(sag_frame, orient=tk.VERTICAL, command=self.veri_text.yview)
        yscroll.pack(fill=tk.Y, side=tk.RIGHT)

        self.veri_text.configure(xscrollcommand=xscroll.set, yscrollcommand=yscroll.set)

    def yeni_veritabani_olustur(self):
        dosya_yolu = filedialog.asksaveasfilename(
            defaultextension=".db",
            filetypes=[("SQLite Dosyaları", "*.db *.sqlite *.sqlite3")],
            title="Yeni Veritabanı Kaydet"
        )
        if dosya_yolu:
            if os.path.exists(dosya_yolu):
                cevap = messagebox.askyesno("Uyarı", "Dosya zaten var, üzerine yazılsın mı?")
                if not cevap:
                    return
            try:
                if self.conn:
                    self.conn.close()
                self.conn = sqlite3.connect(dosya_yolu)
                self.current_db = dosya_yolu
                messagebox.showinfo("Başarılı", f"Yeni veritabanı oluşturuldu:\n{dosya_yolu}")
                self.guncelle_tablo_listesi()
                self.veri_text.delete(1.0, tk.END)
            except Exception as e:
                messagebox.showerror("Hata", f"Veritabanı oluşturulamadı:\n{e}")

    def veritabani_ac(self):
        dosya_yolu = filedialog.askopenfilename(
            title="Veritabanı Dosyası Seç",
            filetypes=[("SQLite Dosyaları", "*.db *.sqlite *.sqlite3"), ("Tüm Dosyalar", "*.*")]
        )
        if dosya_yolu:
            try:
                if self.conn:
                    self.conn.close()
                self.conn = sqlite3.connect(dosya_yolu)
                self.current_db = dosya_yolu
                messagebox.showinfo("Başarılı", f"Veritabanı açıldı:\n{dosya_yolu}")
                self.guncelle_tablo_listesi()
                self.veri_text.delete(1.0, tk.END)
            except Exception as e:
                messagebox.showerror("Hata", f"Veritabanı açılamadı:\n{e}")

    def guncelle_tablo_listesi(self):
        if not self.conn:
            return
        cursor = self.conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tablolar = cursor.fetchall()
        self.tablo_listbox.delete(0, tk.END)
        for tablo in tablolar:
            self.tablo_listbox.insert(tk.END, tablo[0])

    def tablo_secildi(self, event):
        secim = self.tablo_listbox.curselection()
        if secim and self.conn:
            tablo_adi = self.tablo_listbox.get(secim[0])
            self.veri_text.delete(1.0, tk.END)
            try:
                cursor = self.conn.cursor()
                cursor.execute(f'SELECT * FROM "{tablo_adi}" LIMIT 100')
                satirlar = cursor.fetchall()
                kolonlar = [desc[0] for desc in cursor.description]
                self.veri_text.insert(tk.END, "\t".join(kolonlar) + "\n")
                self.veri_text.insert(tk.END, "-" * 80 + "\n")
                for satir in satirlar:
                    self.veri_text.insert(tk.END, "\t".join(str(s) for s in satir) + "\n")
            except Exception as e:
                messagebox.showerror("Hata", f"Tablo okunamadı:\n{e}")

    def tablo_ekle(self):
        if not self.conn:
            messagebox.showwarning("Uyarı", "Lütfen önce bir veritabanı açın veya oluşturun.")
            return

        pencere = tk.Toplevel(self)
        pencere.title("Yeni Tablo Ekle")
        pencere.geometry("350x250")

        ttk.Label(pencere, text="Tablo Adı:").pack(pady=5)
        tablo_adi_giris = ttk.Entry(pencere)
        tablo_adi_giris.pack(pady=5, fill=tk.X, padx=10)

        ttk.Label(pencere, text="Kolonları (virgülle ayır, örn: id INTEGER PRIMARY KEY, isim TEXT):").pack(pady=5)
        kolonlar_giris = ttk.Entry(pencere)
        kolonlar_giris.pack(pady=5, fill=tk.X, padx=10)

        def tablo_olustur():
            tablo_adi = tablo_adi_giris.get().strip()
            kolonlar = kolonlar_giris.get().strip()

            if not tablo_adi or not kolonlar:
                messagebox.showwarning("Uyarı", "Tablo adı ve kolonlar boş olamaz.")
                return

            try:
                cursor = self.conn.cursor()
                cursor.execute(f'CREATE TABLE "{tablo_adi}" ({kolonlar})')
                self.conn.commit()
                messagebox.showinfo("Başarılı", f"{tablo_adi} tablosu oluşturuldu.")
                self.guncelle_tablo_listesi()
                pencere.destroy()
            except Exception as e:
                messagebox.showerror("Hata", f"Tablo oluşturulamadı:\n{e}")

        ttk.Button(pencere, text="Oluştur", command=tablo_olustur).pack(pady=10)

    def kayit_ekle(self):
        if not self.conn:
            messagebox.showwarning("Uyarı", "Lütfen önce bir veritabanı açın veya oluşturun.")
            return

        secim = self.tablo_listbox.curselection()
        if not secim:
            messagebox.showwarning("Uyarı", "Lütfen önce bir tablo seçin.")
            return

        tablo_adi = self.tablo_listbox.get(secim[0])
        cursor = self.conn.cursor()
        try:
            cursor.execute(f'PRAGMA table_info("{tablo_adi}")')
            kolonlar = cursor.fetchall()  # (cid, name, type, notnull, dflt_value, pk)
        except Exception as e:
            messagebox.showerror("Hata", f"Tablo bilgisi alınamadı:\n{e}")
            return

        pencere = tk.Toplevel(self)
        pencere.title(f"{tablo_adi} tablosuna kayıt ekle")
        pencere.geometry("400x300")

        entries = {}

        for cid, name, typ, notnull, dflt_value, pk in kolonlar:
            frame = ttk.Frame(pencere)
            frame.pack(fill=tk.X, padx=10, pady=5)

            lbl = ttk.Label(frame, text=f"{name} ({typ})")
            lbl.pack(side=tk.LEFT)

            ent = ttk.Entry(frame)
            ent.pack(side=tk.RIGHT, fill=tk.X, expand=True)
            entries[name] = ent

        def kayit_olustur():
            alanlar = []
            degerler = []
            for kolon, ent in entries.items():
                val = ent.get()
                if val == "":
                    val = None
                alanlar.append(kolon)
                degerler.append(val)

            soru = f'INSERT INTO "{tablo_adi}" ({", ".join(alanlar)}) VALUES ({", ".join(["?" for _ in degerler])})'
            try:
                cursor.execute(soru, degerler)
                self.conn.commit()
                messagebox.showinfo("Başarılı", "Kayıt eklendi.")
                pencere.destroy()
                self.tablo_secildi(None)  # Tabloyu yenile
            except Exception as e:
                messagebox.showerror("Hata", f"Kayıt eklenemedi:\n{e}")

        ttk.Button(pencere, text="Kaydı Ekle", command=kayit_olustur).pack(pady=10)

if __name__ == "__main__":
    app = VeritabaniGUI()
    app.mainloop()
