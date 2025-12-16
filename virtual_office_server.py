from flask import Flask
from flask_socketio import SocketIO, emit, join_room, leave_room
import csv, os, hashlib, json

app = Flask(__name__)
# التعديل الجوهري: تحويل السيرفر لـ SocketIO
socketio = SocketIO(app, cors_allowed_origins="*") 

NAME_FILE = "users_database.csv"
FIELD_NAMES = ['email', 'username', 'password']

# --- وظائف قاعدة البيانات (نفس منطق كودك) ---
def load_database():
    if not os.path.exists(NAME_FILE):
        with open(NAME_FILE, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=FIELD_NAMES)
            writer.writeheader()
    users = []
    with open(NAME_FILE, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader: users.append(row)
    return users

# --- التعامل مع الأحداث (Events) بدل الأوامر العادية ---

@socketio.on('LOGIN')
def handle_login(data):
    email = data.get('email')
    password = hashlib.sha256(data.get('password').encode()).hexdigest()
    users = load_database()
    
    for user in users:
        if user['email'] == email and user['password'] == password:
            emit('Status', {"Status": "SUCCESS_AUTH", "Message": f"Welcome, {user['username']}."})
            return
    emit('Status', {"Status": "AUTH_FAILED", "Message": "Check credentials."})

@socketio.on('SIGNUP')
def handle_signup(data):
    email = data.get('email')
    users = load_database()
    if any(u['email'] == email for u in users):
        emit('Status', {"Status": "SIGNUP_FAILED", "Message": "Email exists!"})
        return
    
    hashed_pw = hashlib.sha256(data.get('password').encode()).hexdigest()
    with open(NAME_FILE, 'a', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=FIELD_NAMES)
        writer.writerow({'email': email, 'username': data.get('username'), 'password': hashed_pw})
    
    emit('Status', {"Status": "SUCCESS_SIGNUP", "Message": "Account created!"})

@socketio.on('JOIN')
def on_join(data):
    room = data.get('room', 'Lobby')
    join_room(room) # وظيفة جاهزة في SocketIO لإدارة الغرف
    emit('Status', {"Status": "ROOM_UPDATE", "Message": f"Joined {room}."}, room=room)

if __name__ == '__main__':
    # السيرفر هيشتغل على بورت 5000 (بورت الويب الافتراضي)
    socketio.run(app, host='0.0.0.0', port=5000)