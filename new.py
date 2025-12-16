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
# ضع هنا عنوان IP السيرفر (لو محلي 127.0.0.1، لو عالمي ضع IP Ngrok)
SERVER_IP = '127.0.0.1'
SERVER_PORT = 55555

# ==========================================================
#                   إعدادات التطبيق
# ==========================================================
app = ctk.CTk()
ctk.set_appearance_mode("System")
app.title("House Meet Client")

# أبعاد النافذة
window_width = 900
window_height = 650
screenWidth = app.winfo_screenwidth()
screenHeight = app.winfo_screenheight()
x = (screenWidth // 2) - (window_width // 2)
y = (screenHeight // 2) - (window_height // 2)
app.geometry(f"{window_width}x{window_height}+{x}+{y}")

# المتغيرات العامة للشبكة
client_socket = None
username = ""
current_room = "Lobby"

# ==========================================================
#                   إعدادات الشبكة (SOCKETS)
# ==========================================================
def connect_to_server():
    global client_socket
    try:
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client_socket.connect((SERVER_IP, SERVER_PORT))
        
        # تشغيل خيط للاستماع للرسائل القادمة
        thread = threading.Thread(target=receive_messages, daemon=True)
        thread.start()
        print("Connected to server!")
    except Exception as e:
        messagebox.showerror("Connection Error", f"Could not connect to server:\n{e}")

def receive_messages():
    """ دالة تعمل في الخلفية لاستقبال ردود السيرفر """
    global username, current_room
    while True:
        try:
            message = client_socket.recv(1024).decode('utf-8')
            if not message:
                break
            
            data = json.loads(message)
            process_server_command(data)
            
        except Exception as e:
            print(f"Error receiving: {e}")
            break

def process_server_command(data):
    """ معالجة البيانات القادمة من السيرفر """
    status = data.get("Status")
    msg = data.get("Message", "")
    
    # نستخدم app.after لتحديث الواجهة بأمان من داخل الـ Thread
    if status == "SUCCESS_AUTH":
        app.after(0, lambda: perform_login_success(msg))
        
    elif status == "AUTH_FAILED":
        app.after(0, lambda: messagebox.showerror("Login Failed", msg))
        
    elif status == "VOICE_DATA": # استقبال رسالة شات
        sender_room = data.get("Room")
        content = data.get("Data")
        app.after(0, lambda: update_chat_display(f"{content}"))
        
    elif status == "ROOM_UPDATE":
        app.after(0, lambda: update_chat_display(f"[System]: {msg}"))

def send_json(data):
    try:
        if client_socket:
            client_socket.send(json.dumps(data).encode('utf-8'))
    except Exception as e:
        print(f"Send Error: {e}")

# ==========================================================
#                   واجهة المستخدم (GUI)
# ==========================================================

# الإطار الرئيسي
frame = ctk.CTkFrame(app, width=window_width, height=window_height)
frame.pack(padx=0, pady=0, fill="both", expand=True)

# تحميل الصورة
scriptDir = os.path.dirname(os.path.abspath(__file__))
imgPath = os.path.join(scriptDir, "wallpaper.jpg")
try:
    img = Image.open(imgPath)
    img_tk = ctk.CTkImage(img, size=(1366, 768))
except:
    print("Warning: wallpaper.jpg not found. Background will be empty.")
    img_tk = None

# ----------------- شاشة الترحيب (Splash) -----------------
label = ctk.CTkLabel(frame, text="Welcome", font=("arial", 40, "bold"), text_color="black", image=img_tk, width=700, height=200)
label.pack(pady=0, padx=0)

progress = ctk.CTkProgressBar(label, width=400, height=5, progress_color="black")
progress.place(relx=0.5, rely=0.6, anchor="center")
progress.set(0)

def move():
    value = progress.get()
    if value < 1:
        progress.set(value + 0.01)
        app.after(40, move)
    else:
        label.destroy()
        # عند انتهاء التحميل، نحاول الاتصال ونفتح اللوجن
        connect_to_server()
        open_login_label()

# ----------------- شاشة المكتب (Home/Chat) -----------------
chat_textbox = None # متغير عالمي للشات

def open_home_page():
    # تنظيف الإطار
    for widget in frame.winfo_children():
        widget.destroy()
    
    # الخلفية
    bg_label = ctk.CTkLabel(frame, text="", image=img_tk)
    bg_label.place(relx=0.5, rely=0.5, anchor="center")
    
    # عنوان الغرفة
    title_lbl = ctk.CTkLabel(frame, text=f"House Meet - {username}", font=("Arial", 25, "bold"), fg_color="#ffffff", corner_radius=10)
    title_lbl.pack(pady=20)

    # منطقة الشات
    global chat_textbox
    chat_textbox = ctk.CTkTextbox(frame, width=700, height=350, corner_radius=10, font=("Arial", 14))
    chat_textbox.pack(pady=10)
    chat_textbox.configure(state="disabled") # للقراءة فقط

    # إدخال الرسالة
    msg_entry = ctk.CTkEntry(frame, width=500, placeholder_text="Type your message...")
    msg_entry.pack(side="left", padx=(100, 10), pady=20)
    
    def send_msg_action():
        text = msg_entry.get()
        if text:
            # إرسال الرسالة للسيرفر
            send_json({"command": "SEND_VOICE", "data": text})
            # عرضها محلياً
            update_chat_display(f"Me: {text}")
            msg_entry.delete(0, "end")

    send_btn = ctk.CTkButton(frame, text="Send", width=100, command=send_msg_action)
    send_btn.pack(side="left", pady=20)
    
    # زر تغيير الغرفة
    def join_room_action():
        dialog = ctk.CTkInputDialog(text="Enter Room Name:", title="Change Room")
        new_room = dialog.get_input()
        if new_room:
            send_json({"command": "JOIN", "room": new_room})

    room_btn = ctk.CTkButton(frame, text="Change Room", width=100, fg_color="green", command=join_room_action)
    room_btn.pack(side="left", padx=10, pady=20)

def update_chat_display(text):
    if chat_textbox:
        chat_textbox.configure(state="normal")
        chat_textbox.insert("end", text + "\n")
        chat_textbox.configure(state="disabled")
        chat_textbox.see("end")

# ----------------- شاشة تسجيل الدخول -----------------
def open_login_label():
    login_label = ctk.CTkLabel(frame, text="", image=img_tk, width=900, height=650)
    login_label.pack(fill="both", expand=True)

    center_frame = ctk.CTkFrame(login_label, width=790, height=450, fg_color="white", corner_radius=15)
    center_frame.place(relx=0.50, rely=0.5, anchor="center")

    ctk.CTkLabel(center_frame, text="House Meet", font=("Arial", 30, "bold"), text_color="blue").pack(pady=(10, 10))
    ctk.CTkLabel(center_frame, text="Login", font=("Arial", 20, "bold"), text_color="black").pack(pady=(30, 20))

    email_entry = ctk.CTkEntry(center_frame, placeholder_text="Email")
    email_entry.pack(pady=15, padx=30, fill="x")

    password_entry = ctk.CTkEntry(center_frame, placeholder_text="Password", show="*")
    password_entry.pack(pady=15, padx=30, fill="x")

    def login_action():
        email = email_entry.get()
        password = password_entry.get()
        
        if not email or not password:
            messagebox.showerror("Error", "Enter email and password")
            return
            
        # إرسال طلب الدخول للسيرفر
        command = {"command": "LOGIN", "email": email, "password": password}
        send_json(command)

    ctk.CTkButton(center_frame, text="Login", command=login_action).pack(pady=25)

    # ملاحظة: السيرفر الحالي لا يدعم التسجيل عن بعد، لذا الأزرار مجرد شكل حالياً
    bottom_frame = ctk.CTkFrame(center_frame, fg_color="transparent")
    bottom_frame.pack(padx=30, pady=30)
    
    ctk.CTkLabel(bottom_frame, text="Server Only Mode", text_color="gray").pack()

def perform_login_success(msg):
    """ يتم استدعاؤها عندما يرد السيرفر بنجاح الدخول """
    messagebox.showinfo("Success", msg)
    # تدمير كل شيء في الفريم والانتقال للصفحة الرئيسية
    open_home_page()

# ==========================================================
#                   التشغيل
# ==========================================================
move() # بدء شريط التقدم
app.mainloop()