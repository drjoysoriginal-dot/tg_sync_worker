from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
import os

# Папка на Google Drive, куда будут загружаться фото (вставь свою!)
FOLDER_ID = "1luZB8xJHWfOEN_joneWa9kZ8uD6WVSzY"

SCOPES = [
    "https://www.googleapis.com/auth/drive",
]

creds = Credentials.from_service_account_file("service_account.json", scopes=SCOPES)

drive_service = build("drive", "v3", credentials=creds)

# Создадим тестовый файл локально
test_filename = "test_photo.txt"
with open(test_filename, "w", encoding="utf-8") as f:
    f.write("Это тестовый файл для проверки загрузки.")

# Готовим запрос для загрузки
file_metadata = {
    "name": test_filename,
    "parents": [FOLDER_ID]
}

media = MediaFileUpload(test_filename, mimetype="text/plain")

uploaded_file = drive_service.files().create(
    body=file_metadata,
    media_body=media,
    fields="id"
).execute()

file_id = uploaded_file.get("id")

# Делаем файл видимым по ссылке (как фото будет)
drive_service.permissions().create(
    fileId=file_id,
    body={"role": "reader", "type": "anyone"},
).execute()

file_link = f"https://drive.google.com/uc?id={file_id}"

print("Файл успешно загружен!")
print("Ссылка:", file_link)

# Удаляем тестовый локальный файл
os.remove(test_filename)
