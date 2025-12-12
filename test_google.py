import gspread
from google.oauth2.service_account import Credentials

# Подключаемся к Google Sheets
SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

creds = Credentials.from_service_account_file(
    "service_account.json",
    scopes=SCOPES
)

client = gspread.authorize(creds)

# Открываем таблицу по названию (нужно точное совпадение)
sheet = client.open("DRJOYS_promoters_reports").sheet1

# Добавляем тестовую строку
sheet.append_row(["TEST", "username", "2gis_link", "url1", "url2", "yes", "comment"])

print("УСПЕХ: строка добавлена в Google Sheets")
