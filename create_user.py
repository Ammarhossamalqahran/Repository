import csv
import hashlib
import os

# اسم الملف اللي السيرفر بيدور عليه ومش لاقيه
filename = "users_database.csv"

# بياناتك الجديدة
my_email = "amar0000@gemail.com"
my_username = "Ammar"
raw_password = "123"  # الباسورد بتاعك

# تشفير الباسورد
hashed_password = hashlib.sha256(raw_password.encode('utf-8')).hexdigest()

# إنشاء الملف
try:
    with open(filename, 'w', newline='', encoding='utf-8') as f:
        fieldnames = ['email', 'username', 'password']
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        
        # كتابة العناوين
        writer.writeheader()
        
        # كتابة بياناتك
        writer.writerow({
            'email': my_email, 
            'username': my_username, 
            'password': hashed_password
        })
        
    print(f"✅ Success! Created {filename}")
    print(f"👉 Login with: {my_email} | Pass: {raw_password}")

except Exception as e:
    print(f"❌ Error: {e}")