import asyncio
import os
from datetime import datetime

from aiogram import Bot, Dispatcher, F
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import Message, KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove
from dotenv import load_dotenv

import gspread
from google.oauth2.service_account import Credentials

from states import OnboardingStates, ReportStates

# =======================
# ЗАГРУЗКА НАСТРОЕК
# =======================
load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_IDS_RAW = os.getenv("ADMIN_IDS", "")
GROUP_CHAT_ID_RAW = os.getenv("GROUP_CHAT_ID", "")

if not BOT_TOKEN:
    raise SystemExit("Ошибка: BOT_TOKEN не найден в .env")

# Список ID админов (int)
ADMIN_IDS = []
if ADMIN_IDS_RAW:
    for part in ADMIN_IDS_RAW.replace(" ", "").split(","):
        if part:
            try:
                ADMIN_IDS.append(int(part))
            except ValueError:
                pass

# ID группы для уведомлений (int или None)
GROUP_CHAT_ID = None
if GROUP_CHAT_ID_RAW:
    try:
        GROUP_CHAT_ID = int(GROUP_CHAT_ID_RAW.strip())
    except ValueError:
        GROUP_CHAT_ID = None


# =======================
# ИНИЦИАЛИЗАЦИЯ БОТА
# =======================
bot = Bot(token=BOT_TOKEN, parse_mode=ParseMode.HTML)
dp = Dispatcher(storage=MemoryStorage())


# =======================
# GOOGLE SHEETS ПОДКЛЮЧЕНИЕ
# =======================
SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]

creds = Credentials.from_service_account_file("service_account.json", scopes=SCOPES)
gs_client = gspread.authorize(creds)
sheet = gs_client.open("DRJOYS_promoters_reports").sheet1


# =======================
# ГЛАВНОЕ МЕНЮ
# =======================
main_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="Отправить отчёт")],
    ],
    resize_keyboard=True,
)


# =======================
# /start — показывает меню
# =======================
@dp.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()

    greeting = (
        "Здравствуйте! 👋\n"
        "Вас приветствует <b>DR.JOYS</b> — бренд отечественных презервативов.\n\n"
        "Сейчас мы выходим в аптечные сети. Так как о нас пока знают не все, "
        "мы набираем промоутеров, которые будут посещать аптеки и знакомить их с нашим брендом. "
        "За эту работу предусмотрено денежное вознаграждение 💴\n\n"
        "Пожалуйста, обязательно ознакомьтесь с брифом — без этого мы не сможем продолжить:\n"
        "🔗 https://dr-joys.com/baza\n\n"
        "После ознакомления нажмите кнопку ниже:"
    )

    kb = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="Ознакомился")]],
        resize_keyboard=True
    )

    await message.answer(greeting, reply_markup=kb)

    await state.set_state(OnboardingStates.waiting_for_brief_button)

@dp.message(OnboardingStates.waiting_for_brief_button)
async def brief_confirm(message: Message, state: FSMContext):
    if message.text != "Ознакомился":
        await message.answer("Пожалуйста, нажмите кнопку «Ознакомился».")
        return

    kb = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="Да"), KeyboardButton(text="Нет")]],
        resize_keyboard=True
    )

    await message.answer("Точно ознакомился?", reply_markup=kb)
    await state.set_state(OnboardingStates.waiting_for_sure_confirm)

@dp.message(OnboardingStates.waiting_for_sure_confirm)
async def brief_sure(message: Message, state: FSMContext):
    text = message.text.lower()

    if text == "нет":
        await message.answer(
            "Пожалуйста, изучите бриф ещё раз:\n🔗 https://dr-joys.com/baza"
        )
        return  # остаётся в этом же состоянии

    if text == "да":
        kb = ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text="Да"), KeyboardButton(text="Нет")]],
            resize_keyboard=True
        )
        await message.answer(
            "Наши утиль-мешочки биоразлагаемые?",
            reply_markup=kb
        )
        await state.set_state(OnboardingStates.waiting_for_util_bags_answer)
        return

    await message.answer("Выберите: Да или Нет.")

@dp.message(OnboardingStates.waiting_for_util_bags_answer)
async def util_bags(message: Message, state: FSMContext):
    text = (message.text or "").strip().lower()

    # 1) Первый ответ "нет" — показываем бриф и кнопку "Теперь точно ознакомился"
    if text == "нет":
        kb = ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text="Теперь точно ознакомился")]],
            resize_keyboard=True
        )
        await message.answer(
            "Наши мешочки биоразлагаемые.\n"
            "Пожалуйста, прочитай бриф внимательнее:\n🔗 https://dr-joys.com/baza\n\n"
            "Обманывать нехорошо 🙂",
            reply_markup=kb
        )
        # остаёмся в этом же состоянии OnboardingStates.waiting_for_util_bags_answer
        return

    # 2) Нажал "Теперь точно ознакомился" — снова задаём вопрос с вариантами Да/Нет
    if text == "теперь точно ознакомился":
        kb = ReplyKeyboardMarkup(
            keyboard=[[KeyboardButton(text="Да"), KeyboardButton(text="Нет")]],
            resize_keyboard=True
        )
        await message.answer(
            "Наши утиль-мешочки биоразлагаемые?",
            reply_markup=kb
        )
        # состояние то же самое
        return

    # 3) Правильный ответ "да" — идём дальше
    if text == "да":
        await message.answer(
            "Ты с нами познакомился, теперь твоя очередь рассказать о себе:\n\n"
            "- Как тебя зовут?\n"
            "- Сколько тебе лет?\n"
            "- В каком университете ты учишься?\n"
            "- Твои сильные стороны?\n\n"
            "Напиши одним сообщением.",
            reply_markup=ReplyKeyboardRemove()
        )
        await state.set_state(OnboardingStates.waiting_for_about_self)
        return

    # 4) Любой другой текст
    await message.answer('Ответь «Да» или «Нет», либо нажми «Теперь точно ознакомился».')




@dp.message(OnboardingStates.waiting_for_about_self)
async def about_self(message: Message, state: FSMContext):
    text = message.text.strip()
    await state.update_data(about_self=text)

    # Пытаемся вытащить имя (берём первые слова)
    name = text.split("\n")[0].split()[0] if text else "Друг"

    rules_text = (
        f"Приятно познакомиться, {name}!\n\n"
        "Теперь ознакомлю тебя с условиями и правилами.\n\n"
        "<b>Что нужно делать:</b>\n"
        "- посещать аптеки по списку\n"
        "- спрашивать DR.JOYS по простому сценарию:\n"
        "  «Здравствуйте, вы продаете доктор джойс? которые 002 толщина?»\n"
        "  «А когда они появятся?»\n"
        "- отправлять отчёт в бот\n"
        "- ничего не продавать, не уговаривать, не работать на полке\n\n"
        "<b>Что НЕ нужно:</b>\n"
        "- объяснять, что ты промоутер\n"
        "- оставлять материалы\n"
        "- много говорить\n"
        "- спорить с персоналом\n\n"
        "<b>Условия:</b>\n"
        "- гибкий график\n"
        "- оплата за блок аптек + бонусы\n"
        "- отчётность через бота\n\n"
        "1 визит занимает 45–90 секунд.\n"
        "Ты просто создаёшь спрос.\n\n"
        "<b>По оплате:</b>\n"
        "1 блок аптек = 100 аптек = 20 000 тг\n"
        "Если аптека согласится заказать — бонус 5000 тг\n\n"
        "Все ли понятно?\n"
        "Если есть вопросы — поддержка: @dr_salta\n"

    )

    kb = ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="Все понятно")]],
        resize_keyboard=True
    )

    await message.answer(rules_text, reply_markup=kb)
    await state.set_state(OnboardingStates.waiting_for_rules_confirm)

@dp.message(OnboardingStates.waiting_for_rules_confirm)
async def rules_confirm(message: Message, state: FSMContext):
    if message.text != "Все понятно":
        await message.answer("Пожалуйста, нажми кнопку «Все понятно».")
        return

    final_text = (
        "Отлично! Если вопросов нет, можем приступать.\n\n"
        "<b>Как работать с ботом:</b>\n"
        "В меню ты увидишь кнопку «Отправить отчет». После нажатия бот задаст вопросы по посещённой аптеке. "
        "Отчёт сразу улетает в базу данных и изменить его нельзя — будь внимателен.\n\n"
        "Не стоит пытаться нас обмануть: все отчёты проверяются вручную.\n\n"
        "<b>Для отчёта тебе нужно:</b>\n"
        "- Фото фасада аптеки\n"
        "- Фото полки с презервативами\n\n"
        "Желаю удачной работы!\n"
        "Если есть вопросы — поддержка: @dr_salta\n"
        "График поддержки: 9:00–18:00 по Астане"
    )

    await message.answer(final_text, reply_markup=main_kb)
    await state.clear()


    username = message.from_user.username or "без username"

    await message.answer(
        f"Здравствуйте, <b>{username}</b>!\n\n"
        f"Этот бот собирает отчёты промоутеров.\n"
        f"Чтобы начать, нажмите кнопку <b>«Отправить отчёт»</b> ниже.",
        reply_markup=main_kb,
    )


# =======================
# НАЖАТИЕ «Отправить отчёт» — старт опроса
# =======================
@dp.message(F.text == "Отправить отчёт")
async def start_report(message: Message, state: FSMContext):
    await state.clear()

    await message.answer(
        "Начинаем отчёт.\n\n"
        "Пришлите, пожалуйста, <b>2ГИС ссылку на аптеку</b>.",
        reply_markup=None,
    )

    await state.set_state(ReportStates.waiting_for_2gis)


# =======================
# 1 — 2ГИС
# =======================
@dp.message(ReportStates.waiting_for_2gis)
async def get_2gis(message: Message, state: FSMContext):
    text = message.text or ""

    if "2gis" not in text.lower():
        await message.answer("Пожалуйста, пришлите корректную 2ГИС ссылку.")
        return

    await state.update_data(two_gis=text)

    await message.answer("Отлично! Теперь отправьте <b>фото фасада аптеки</b>.")
    await state.set_state(ReportStates.waiting_for_facade_photo)


# =======================
# 2 — ФОТО ФАСАДА
# =======================
@dp.message(ReportStates.waiting_for_facade_photo, F.photo)
async def get_facade_photo(message: Message, state: FSMContext):
    file_id = message.photo[-1].file_id
    await state.update_data(facade_photo=file_id)

    await message.answer("Принял. Теперь отправьте <b>фото внутри аптеки</b>.")
    await state.set_state(ReportStates.waiting_for_inside_photo)


@dp.message(ReportStates.waiting_for_facade_photo)
async def no_photo_facade(message: Message):
    await message.answer("Пожалуйста, отправьте именно фото фасада аптеки.")


# =======================
# 3 — ФОТО ВНУТРИ
# =======================
@dp.message(ReportStates.waiting_for_inside_photo, F.photo)
async def get_inside_photo(message: Message, state: FSMContext):
    file_id = message.photo[-1].file_id
    await state.update_data(inside_photo=file_id)

    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Да")],
            [KeyboardButton(text="Нет")],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )

    await message.answer("Продавец знаком с DR.JOYS?", reply_markup=kb)
    await state.set_state(ReportStates.waiting_for_knowing)


@dp.message(ReportStates.waiting_for_inside_photo)
async def no_photo_inside(message: Message):
    await message.answer("Пожалуйста, отправьте фото внутри аптеки.")


# =======================
# 4 — ЗНАНИЕ DR.JOYS
# =======================
@dp.message(ReportStates.waiting_for_knowing)
async def get_knowing(message: Message, state: FSMContext):
    text = (message.text or "").strip().lower()

    if text not in ("да", "нет"):
        await message.answer("Пожалуйста, выберите: Да или Нет.")
        return

    await state.update_data(knows=text)

    await message.answer("Добавьте комментарий (или напишите «нет»):")
    await state.set_state(ReportStates.waiting_for_comment)


# =======================
# 5 — КОММЕНТАРИЙ + ЗАПИСЬ В GOOGLE SHEETS + УВЕДОМЛЕНИЕ В ГРУППУ
# =======================
@dp.message(ReportStates.waiting_for_comment)
async def get_comment(message: Message, state: FSMContext):
    data = await state.get_data()

    username = message.from_user.username or "без username"
    two_gis = data.get("two_gis")
    facade = data.get("facade_photo")
    inside = data.get("inside_photo")
    knows = data.get("knows")
    comment = message.text or "нет"

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Записываем строку в таблицу
    sheet.append_row([
        timestamp,
        username,
        two_gis,
        facade,
        inside,
        knows,
        comment,
    ])

    # Уведомление в группу (если настроен GROUP_CHAT_ID)
       # Уведомление в группу (если настроен GROUP_CHAT_ID)
    if GROUP_CHAT_ID is not None:
        notify_text = (
            "<b>Новый отчёт промоутера</b>\n\n"
            f"<b>Время:</b> {timestamp}\n"
            f"<b>Промоутер:</b> {username}\n"
            f"<b>2ГИС ссылка:</b> {two_gis}\n"
            f"<b>Знает DR.JOYS:</b> {knows}\n"
            f"<b>Комментарий:</b> {comment}"
        )

        # Если здесь будет ошибка, мы её увидим в терминале
        await bot.send_message(GROUP_CHAT_ID, notify_text)

        if facade:
            await bot.send_photo(
                chat_id=GROUP_CHAT_ID,
                photo=facade,
                caption="Фото фасада",
            )

        if inside:
            await bot.send_photo(
                chat_id=GROUP_CHAT_ID,
                photo=inside,
                caption="Фото внутри",
            )

    await message.answer(
        "Отчёт принят! Данные успешно записаны в Google Таблицу.\n\n"
        "Чтобы отправить ещё один отчёт, нажмите кнопку <b>«Отправить отчёт»</b>.",
        reply_markup=main_kb,
    )

    await state.clear()


# =======================
# /report N — просмотр отчёта по номеру строки (ТОЛЬКО ДЛЯ АДМИНОВ)
# =======================
@dp.message(Command("report"))
async def cmd_report(message: Message):
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("У вас нет прав для просмотра отчётов.")
        return

    parts = (message.text or "").strip().split()
    if len(parts) < 2:
        await message.answer("Использование: <code>/report НОМЕР_СТРОКИ</code>\nНапример: <code>/report 2</code>")
        return

    try:
        row_number = int(parts[1])
    except ValueError:
        await message.answer("Номер строки должен быть числом. Пример: <code>/report 2</code>")
        return

    if row_number < 2:
        await message.answer("Номер строки должен быть 2 или больше (1-я строка — заголовки).")
        return

    try:
        row = sheet.row_values(row_number)
    except Exception as e:
        await message.answer(f"Не удалось получить строку {row_number}: {e}")
        return

    if not row:
        await message.answer(f"Строка {row_number} пуста.")
        return

    while len(row) < 7:
        row.append("")

    timestamp, username_r, two_gis, facade_file_id, inside_file_id, knows, comment = row[:7]

    text = (
        f"<b>Строка:</b> {row_number}\n"
        f"<b>Время:</b> {timestamp}\n"
        f"<b>Промоутер:</b> {username_r}\n"
        f"<b>2ГИС ссылка:</b> {two_gis}\n"
        f"<b>Знает DR.JOYS:</b> {knows}\n"
        f"<b>Комментарий:</b> {comment}"
    )

    await message.answer(text)

    if facade_file_id:
        try:
            await bot.send_photo(
                chat_id=message.chat.id,
                photo=facade_file_id,
                caption="Фото фасада",
            )
        except Exception:
            await message.answer("Не получилось отправить фото фасада.")

    if inside_file_id:
        try:
            await bot.send_photo(
                chat_id=message.chat.id,
                photo=inside_file_id,
                caption="Фото внутри",
            )
        except Exception:
            await message.answer("Не получилось отправить фото внутри.")

# =======================
# /chatid — показать ID текущего чата
# =======================
@dp.message(Command("chatid"))
async def cmd_chatid(message: Message):
    await message.answer(f"ID этого чата: <code>{message.chat.id}</code>")


# =======================
# ЗАПУСК БОТА
# =======================
async def main():
    print("Бот запущен.")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
