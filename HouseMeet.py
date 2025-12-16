import os
from tkinter import messagebox
import customtkinter as ctk
import socket
import threading
import json
from PIL import Image

# ==========================================================
#                   إعدادات السيرفر
# ==========================================================
SERVER_IP = '0.0.0.0'
SERVER_PORT = 55555

# ==========================================================
#                   إعدادات التطبيق
# ==========================================================
app = ctk.CTk()
ctk.set_appearance_mode("System")#هخلي البرنامج ياخد الوضع الفاتح والغامق علي حسب اعددات الجهاز
app.title("House Meet Client")  # تحديد عنوان النافذة الذي يظهر في الأعلى


window_width = 900
window_height = 650
screenWidth = app.winfo_screenwidth()
screenHeight = app.winfo_screenheight()
x = (screenWidth // 2) - (window_width // 2)
y = (screenHeight // 2) - (window_height // 2)
app.geometry(f"{window_width}x{window_height}+{x}+{y}")

client_socket = None
username = ""


login_label_ref = None
signup_label_ref = None

# ==========================================================
#                   إعدادات الشبكة (Networking)
# ==========================================================
def connect_to_server():
    global client_socket
    try:
        # إنشاء سوكيت جديد من نوع جديد
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        # محاولة الاتصال بالسيرفر باستخدام الـ IP والـ Port
        client_socket.connect((SERVER_IP, SERVER_PORT))

        threading.Thread(target=receive_messages, daemon=True).start()
        print("Connected to server!")#رساله تاكيد الانضمام الي السيرفر
    except Exception as e:
#لو حصل ايرور في الاتصال بالسيرفر
        messagebox.showerror("Connection Error", f"Could not connect to server:\n{e}")

def send_json(data):
#داله ارسال البيانات الي السيرفر
    try:
        if client_socket:  # التأكد من وجود اتصال أصلاً
            # تحويل البيانات لـ JSON  للسيرفر ثم تشفيرها وإرسالها
            client_socket.send(json.dumps(data).encode('utf-8'))
    except Exception as e:
        print(f"Send Error: {e}")  #لو حصل خطاء خطاء في الاتصال

def receive_messages():
    #داله علشان تعمل كل شويه ريفرش للسيرفر
    global username
    while True:
        try:
            # انتظار استقبال بيانات (بحد أقصى 1024 بايت) وفك تشفيرها
            message = client_socket.recv(1024).decode('utf-8')
            if not message: break  # لو الرسالة فاضية، يبقى الاتصال اتقطع

            data = json.loads(message)# تحويل النص الي ملف json
            # نطلب من الواجهة تنفيذ الأمر (نستخدم app.after عشان نتجنب مشاكل التعليق)
            app.after(0, lambda: process_server_command(data))
        except:
            break  # الخروج من الحلقة عند حدوث خطأ

def process_server_command(data):
    """ معالجة الأوامر القادمة من السيرفر """
    global username
    status = data.get("Status")  # معرفة نوع الرسالة (نجاح، فشل، إلخ)
    msg = data.get("Message", "")  # قراءة نص الرسالة المرفق

    if status == "SUCCESS_AUTH":  # حالة: نجاح تسجيل الدخول
        try:
            # محاولة استخراج الاسم من رسالة الترحيب (Welcome, Name)
            username = msg.split(", ")[1].replace(".", "")
        except:
            username = "User"  # اسم افتراضي لو فشل الاستخراج

        play_welcome_animation()  # تشغيل أنميشن الترحيب

    elif status == "AUTH_FAILED":  # حالة: فشل تسجيل الدخول
        messagebox.showerror("Login Failed", msg)  # إظهار رسالة خطأ
    elif status == "SUCCESS_SIGNUP":  # حالة: نجاح إنشاء الحساب
        messagebox.showinfo("Account Created", msg)  # رسالة نجاح
        # إخفاء شاشة التسجيل وإظهار شاشة الدخول
        if signup_label_ref:
            signup_label_ref.destroy()
        if login_label_ref:
            login_label_ref.pack(fill="both", expand=True)

    elif status == "SIGNUP_FAILED":  # حالة: فشل إنشاء الحساب
        messagebox.showerror("Sign Up Error", msg)

# ==========================================================
#                   واجهة المستخدم (GUI)
# ==========================================================
# إنشاء الإطار الأساسي الذي يحتوي كل العناصر
frame = ctk.CTkFrame(app, width=window_width, height=window_height)
frame.pack(padx=0, pady=0, fill="both", expand=True)

# تحديد مسار الصورة (عشان تشتغل على أي جهاز)
scriptDir = os.path.dirname(os.path.abspath(__file__))
imgPath = os.path.join(scriptDir, "wallpaper.jpg")
try:
    img = Image.open(imgPath)  # فتح الصورة
    img_tk = ctk.CTkImage(img, size=(1366, 768))  # تحويلها لصيغة يفهمها البرنامج
except:
    img_tk = None  # لو الصورة مش موجودة، كمل عادي بدونها

# --- دالة الترحيب النهائية (اللي بيقف عندها البرنامج) ---
def play_welcome_animation():
    # 1. مسح أي شيء موجود على الشاشة حالياً
    for widget in frame.winfo_children():
        widget.destroy()

    # 2. إنشاء عنوان "جاري التحميل"
    welcome_lbl = ctk.CTkLabel(frame, text="Loading...", font=("arial", 40, "bold"), text_color="black", image=img_tk, width=700, height=200)
    welcome_lbl.pack(pady=0, padx=0)

    # إنشاء شريط التحميل
    prog_bar = ctk.CTkProgressBar(welcome_lbl, width=400, height=5, progress_color="black")
    prog_bar.place(relx=0.5, rely=0.6, anchor="center")
    prog_bar.set(0)  # البدء من الصفر

    # 3. دالة التحريك (تستدعي نفسها لتزيد الشريط)
    def animate():
        val = prog_bar.get()  # معرفة القيمة الحالية للشريط
        if val < 1:  # لو لسه موصلش للنهاية
            prog_bar.set(val + 0.02)  # زود الشريط حتة صغيرة
            app.after(30, animate)  # عيد الدالة تاني بعد 30 مللي ثانية
        else:
            # === لو التحميل خلص ===
            prog_bar.destroy()  # امسح شريط التحميل
            # غير النص وخليه: أهلاً بك يا فلان
            welcome_lbl.configure(text=f"Welcome, {username}!")
            # البرنامج بيقف هنا ومبيعملش حاجة تانية

    animate()  # بدء التحريك

# --- شاشة البداية (Splash Screen) ---
# إنشاء عنوان وشريط تحميل عند فتح البرنامج أول مرة
label = ctk.CTkLabel(frame, text="Welcome", font=("arial", 40, "bold"), text_color="black", image=img_tk, width=700, height=200)
label.pack(pady=0, padx=0)
progress = ctk.CTkProgressBar(label, width=400, height=5, progress_color="black")
progress.place(relx=0.5, rely=0.6, anchor="center")
progress.set(0)

def move_startup():
    """ دالة تحريك شريط البداية """
    value = progress.get()
    if value < 1:
        progress.set(value + 0.01)
        app.after(40, move_startup)
    else:
        # لما يخلص تحميل البداية:
        label.destroy()  # امسح شاشة البداية
        connect_to_server()  # اتصل بالسيرفر
        open_login_label()  # افتح شاشة تسجيل الدخول

# --- شاشة تسجيل الدخول (Login Screen) ---
def open_login_label():
    global login_label_ref
    # إنشاء خلفية للشاشة
    login_label_ref = ctk.CTkLabel(frame, text="", image=img_tk, width=900, height=650)
    login_label_ref.pack(fill="both", expand=True)

    # إنشاء المربع الأبيض في المنتصف
    box = ctk.CTkFrame(login_label_ref, width=900, height=450, fg_color="white", corner_radius=15)
    box.place(relx=0.50, rely=0.5, anchor="center")

    # العنوان وحقول الإدخال
    ctk.CTkLabel(box, text="Login", font=("Arial", 30, "bold"), text_color="black").pack(pady=20)
    email_entry = ctk.CTkEntry(box, placeholder_text="Email")
    email_entry.pack(pady=10, padx=30, fill="x")
    pass_entry = ctk.CTkEntry(box, placeholder_text="Password", show="*") # show="*" لإخفاء الباسورد
    pass_entry.pack(pady=10, padx=30, fill="x")

    def login_action():
        # عند الضغط على الزر، نرسل البيانات للسيرفر
        send_json({"command": "LOGIN", "email": email_entry.get(), "password": pass_entry.get()})

    ctk.CTkButton(box, text="Login", command=login_action).pack(pady=20)
    
    # زر الانتقال لإنشاء حساب
    ctk.CTkButton(box, text="Create Account", fg_color="transparent", text_color="blue", hover=False,
                  command=lambda: open_signup_label(login_label_ref)).pack(pady=10)

# --- شاشة إنشاء الحساب (Sign Up Screen) ---
def open_signup_label(prev_label):
    global signup_label_ref
    prev_label.pack_forget()  # إخفاء شاشة الدخول مؤقتاً
    
    # إنشاء شاشة جديدة
    signup_label_ref = ctk.CTkLabel(frame, image=img_tk, text="", width=900, height=650)
    signup_label_ref.pack(fill="both", expand=True)

    box = ctk.CTkFrame(signup_label_ref, width=750, height=500, fg_color="white", corner_radius=15)
    box.place(relx=0.5, rely=0.5, anchor="center")

    # حقول الإدخال
    ctk.CTkLabel(box, text="Sign Up", font=("Arial", 50, "bold"), text_color="black").pack(pady=20)
    fullname_entry = ctk.CTkEntry(box, placeholder_text="Username")
    fullname_entry.pack(pady=10, padx=30, fill="x")
    email_entry = ctk.CTkEntry(box, placeholder_text="Email")
    email_entry.pack(pady=10, padx=30, fill="x")
    pass_entry = ctk.CTkEntry(box, placeholder_text="Password", show="*")
    pass_entry.pack(pady=10, padx=30, fill="x")

    def signup_action():
        # جلب البيانات من الحقول
        user = fullname_entry.get()
        email = email_entry.get()
        password = pass_entry.get()
        
        # التأكد إن مفيش حقل فاضي
        if not user or not email or not password:
            messagebox.showerror("Error", "All fields are required")
            return

        # إرسال طلب إنشاء الحساب للسيرفر
        command = {
            "command": "SIGNUP",
            "username": user,
            "email": email,
            "password": password
        }
        send_json(command)

    ctk.CTkButton(box, text="Sign Up", command=signup_action).pack(pady=20)
    
    # زر الرجوع
    ctk.CTkButton(box, text="Back to Login", fg_color="transparent", text_color="blue", hover=False,
                  command=lambda: [signup_label_ref.destroy(), prev_label.pack(fill="both", expand=True)]).pack()

# تشغيل شريط التحميل المبدئي وبدء البرنامج
move_startup()
app.mainloop()  # تشغيل الحلقة الرئيسية للواجهة عشان البرنامج يفضل مفتوح