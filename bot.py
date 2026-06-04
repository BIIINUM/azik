import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.utils.keyboard import ReplyKeyboardBuilder

from config import BOT_TOKEN

# Включаем логирование
logging.basicConfig(level=logging.INFO)

# Инициализируем бота и диспетчер
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

class Briefing(StatesGroup):
    waiting_for_product = State()
    waiting_for_audience = State()
    waiting_for_budget = State()

def main_menu_keyboard():
    builder = ReplyKeyboardBuilder()
    builder.row(types.KeyboardButton(text="🚀 Начать бриф"))
    builder.row(types.KeyboardButton(text="📋 Чек-лист запуска"))
    builder.row(types.KeyboardButton(text="ℹ️ О боте"))
    return builder.as_markup(resize_keyboard=True)

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer(
        "Привет! Я твой личный бот-таргетолог. 🎯\n"
        "Я помогу тебе составить бриф, проанализировать целевую аудиторию и подготовить рекламные тексты.",
        reply_markup=main_menu_keyboard()
    )

@dp.message(F.text == "ℹ️ О боте")
async def about_bot(message: types.Message):
    await message.answer(
        "Этот бот создан для автоматизации рутинных задач таргетолога.\n"
        "Доступные функции:\n"
        "- Сбор информации о проекте (Бриф)\n"
        "- Рекомендации по ЦА\n"
        "- Генерация идей для креативов\n"
        "- Чек-лист перед запуском"
    )

@dp.message(F.text == "📋 Чек-лист запуска")
async def checklist(message: types.Message):
    checklist_text = (
        "✅ **Чек-лист перед запуском рекламы:**\n\n"
        "1. Установлен и настроен Pixel/API конверсий.\n"
        "2. Проверена работа всех ссылок.\n"
        "3. Созданы минимум 3 варианта креативов.\n"
        "4. Подготовлено УТП (Уникальное Торговое Предложение).\n"
        "5. Выбрана стратегия ставок.\n"
        "6. Настроена аналитика (UTM-метки)."
    )
    await message.answer(checklist_text, parse_mode="Markdown")

@dp.message(F.text == "🚀 Начать бриф")
async def start_briefing(message: types.Message, state: FSMContext):
    await state.set_state(Briefing.waiting_for_product)
    await message.answer("Давай начнем! Расскажи, какой продукт или услугу ты хочешь рекламировать?", reply_markup=types.ReplyKeyboardRemove())

@dp.message(Briefing.waiting_for_product)
async def process_product(message: types.Message, state: FSMContext):
    await state.update_data(product=message.text)
    await state.set_state(Briefing.waiting_for_audience)
    await message.answer("Отлично. Кто твоя основная целевая аудитория? (Опиши кратко, например: 'Женщины 25-35, интересуются йогой')")

@dp.message(Briefing.waiting_for_audience)
async def process_audience(message: types.Message, state: FSMContext):
    await state.update_data(audience=message.text)
    await state.set_state(Briefing.waiting_for_budget)
    await message.answer("Понял. Какой планируемый бюджет на тестовый запуск (в рублях)?")

@dp.message(Briefing.waiting_for_budget)
async def process_budget(message: types.Message, state: FSMContext):
    await state.update_data(budget=message.text)
    user_data = await state.get_data()

    summary = (
        "📊 **Итоги брифинга:**\n"
        f"🔹 **Продукт:** {user_data['product']}\n"
        f"🔹 **Аудитория:** {user_data['audience']}\n"
        f"🔹 **Бюджет:** {user_data['budget']} руб.\n\n"
        "Теперь я могу подготовить для тебя рекомендации!"
    )

    builder = ReplyKeyboardBuilder()
    builder.row(types.KeyboardButton(text="🎯 Анализ ЦА"))
    builder.row(types.KeyboardButton(text="📝 Сгенерировать тексты"))
    builder.row(types.KeyboardButton(text="🏠 В главное меню"))

    await message.answer(summary, parse_mode="Markdown", reply_markup=builder.as_markup(resize_keyboard=True))
    await state.clear()

@dp.message(F.text == "🏠 В главное меню")
async def back_to_main(message: types.Message):
    await message.answer("Возвращаемся в главное меню.", reply_markup=main_menu_keyboard())

@dp.message(F.text == "🎯 Анализ ЦА")
async def analyze_audience(message: types.Message):
    # В реальном приложении здесь могла бы быть логика анализа данных
    analysis_text = (
        "🎯 **Рекомендации по настройке аудитории:**\n\n"
        "1. **Интересы:** Используйте 'Узкие интересы' (например, конкретные бренды конкурентов).\n"
        "2. **Гео:** Начните с крупных городов, если бюджет ограничен.\n"
        "3. **Look-a-like:** Если есть база клиентов от 1000 чел., создайте похожую аудиторию (1%).\n"
        "4. **Ретаргетинг:** Обязательно настройте показ рекламы тем, кто посещал сайт, но не купил."
    )
    await message.answer(analysis_text, parse_mode="Markdown")

@dp.message(F.text == "📝 Сгенерировать тексты")
async def generate_ads(message: types.Message):
    ads_text = (
        "📝 **Варианты рекламных текстов:**\n\n"
        "**Вариант 1 (Проблема-Решение):**\n"
        "Устали от [Проблема]? Наше решение поможет вам [Результат] уже через неделю! Жмите 'Подробнее'.\n\n"
        "**Вариант 2 (Эмоциональный):**\n"
        "Мечтаете о [Результат]? Сделайте первый шаг к своей мечте с [Продукт]. Ограниченное предложение только до конца недели!\n\n"
        "**Вариант 3 (Короткий/Стильный):**\n"
        "[Продукт] — твой идеальный выбор для [Цель]. Премиальное качество. Заказывай сейчас."
    )
    await message.answer(ads_text, parse_mode="Markdown")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Бот остановлен")
