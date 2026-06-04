import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import LabeledPrice, PreCheckoutQuery
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.utils.keyboard import ReplyKeyboardBuilder
from openai import AsyncOpenAI

from config import BOT_TOKEN, OPENAI_API_KEY, PAYMENT_PROVIDER_TOKEN

# Включаем логирование
logging.basicConfig(level=logging.INFO)

# Инициализируем бота и диспетчер
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

# Инициализируем OpenAI (если есть ключ)
client = None
if OPENAI_API_KEY:
    client = AsyncOpenAI(api_key=OPENAI_API_KEY)

class Briefing(StatesGroup):
    waiting_for_product = State()
    waiting_for_audience = State()
    waiting_for_budget = State()

class ChatState(StatesGroup):
    conversing = State()

def main_menu_keyboard():
    builder = ReplyKeyboardBuilder()
    builder.row(types.KeyboardButton(text="💬 Пообщаться с ИИ"))
    builder.row(types.KeyboardButton(text="🚀 Начать бриф"))
    builder.row(types.KeyboardButton(text="🚀 Запустить рекламу (Sim)"))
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
        "Этот бот — твой ИИ-напарник в мире трафика! 🚀\n\n"
        "🔥 **Что я умею:**\n"
        "- Общаться как реальный таргетолог (кнопка 'Пообщаться с ИИ')\n"
        "- Собирать брифы и анализировать ЦА через GPT-4\n"
        "- Генерировать взрывные рекламные тексты\n"
        "- Симулировать запуск рекламы для тестов\n\n"
        "💳 Поддержите проект через команду /pay"
    )

@dp.message(Command("pay"))
async def buy_premium(message: types.Message):
    if not PAYMENT_PROVIDER_TOKEN:
        await message.answer("💳 Оплата временно недоступна (не настроен токен провайдера).")
        return

    await bot.send_invoice(
        chat_id=message.chat.id,
        title="Премиум анализ проекта",
        description="Глубокий аудит вашего проекта от ИИ-таргетолога с экспертными рекомендациями.",
        payload="premium_analysis",
        provider_token=PAYMENT_PROVIDER_TOKEN,
        currency="RUB",
        prices=[LabeledPrice(label="Премиум доступ", amount=49900)], # 499.00 RUB
        start_parameter="premium-buy"
    )

@dp.pre_checkout_query()
async def process_pre_checkout_query(pre_checkout_query: PreCheckoutQuery):
    await bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)

@dp.message(F.successful_payment)
async def process_successful_payment(message: types.Message):
    await message.answer(
        "🎉 Спасибо за оплату! Вам открыт доступ к расширенному анализу проекта.\n"
        "Теперь наш ИИ будет давать еще более детальные стратегии запуска."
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

@dp.message(F.text == "💬 Пообщаться с ИИ")
async def start_chatting(message: types.Message, state: FSMContext):
    if not client:
        await message.answer("🤖 ИИ не настроен (нужен OPENAI_API_KEY). Попробуйте обычный бриф.")
        return
    await state.set_state(ChatState.conversing)
    await state.update_data(messages=[
        {"role": "system", "content": "Ты опытный таргетолог. Твоя задача — общаться с клиентом вежливо и профессионально. Выясни все детали его проекта (продукт, цели, аудитория, бюджет), давай советы по ходу дела. Когда соберешь всю информацию, предложи сделать глубокий анализ."}
    ])
    await message.answer("Привет! Я твой личный таргетолог. Расскажи, какой проект хочешь запустить? Я внимательно слушаю.", reply_markup=types.ReplyKeyboardRemove())

@dp.message(ChatState.conversing)
async def chat_with_ai(message: types.Message, state: FSMContext):
    if message.text == "🏠 В главное меню":
        await state.clear()
        await message.answer("Возвращаемся в главное меню.", reply_markup=main_menu_keyboard())
        return

    data = await state.get_data()
    messages = data.get("messages", [])
    messages.append({"role": "user", "content": message.text})

    await message.answer("🤖 ИИ думает...")

    try:
        response = await client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=messages
        )
        ai_message = response.choices[0].message.content
        messages.append({"role": "assistant", "content": ai_message})
        await state.update_data(messages=messages)

        builder = ReplyKeyboardBuilder()
        builder.row(types.KeyboardButton(text="🏠 В главное меню"))
        await message.answer(ai_message, reply_markup=builder.as_markup(resize_keyboard=True))
    except Exception as e:
        logging.error(f"OpenAI chat error: {e}")
        await message.answer("Упс, что-то пошло не так при общении с ИИ.")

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

@dp.message(F.text == "🏠 В главное меню")
async def back_to_main(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("Возвращаемся в главное меню.", reply_markup=main_menu_keyboard())

@dp.message(F.text == "🎯 Анализ ЦА")
async def analyze_audience(message: types.Message, state: FSMContext):
    user_data = await state.get_data()
    project_desc = f"Продукт: {user_data.get('product')}, ЦА: {user_data.get('audience')}, Бюджет: {user_data.get('budget')}"

    if client:
        await message.answer("🤖 ИИ анализирует вашу аудиторию, подождите немного...")
        try:
            response = await client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "Ты эксперт-таргетолог. Проанализируй ЦА и дай конкретные советы по настройке рекламы в Facebook/Instagram."},
                    {"role": "user", "content": f"Дай рекомендации по настройке аудитории для следующего проекта. {project_desc}"}
                ]
            )
            analysis_text = response.choices[0].message.content
        except Exception as e:
            logging.error(f"OpenAI error: {e}")
            analysis_text = "Ошибка при обращении к ИИ. Используйте шаблоны."
    else:
        analysis_text = (
            "🎯 **Рекомендации по настройке аудитории (Шаблон):**\n\n"
            "1. **Интересы:** Используйте 'Узкие интересы' (например, конкретные бренды конкурентов).\n"
            "2. **Гео:** Начните с крупных городов, если бюджет ограничен.\n"
            "3. **Look-a-like:** Если есть база клиентов от 1000 чел., создайте похожую аудиторию (1%).\n"
            "4. **Ретаргетинг:** Обязательно настройте показ рекламы тем, кто посещал сайт, но не купил."
        )
    await message.answer(analysis_text)

@dp.message(F.text == "🚀 Запустить рекламу (Sim)")
async def simulate_launch(message: types.Message, state: FSMContext):
    user_data = await state.get_data()

    # Формируем структуру данных для API
    api_payload = {
        "campaign_name": f"Ad_{user_data.get('product', 'Project')}",
        "objective": "OUTCOME_TRAFFIC",
        "status": "PAUSED",
        "adset": {
            "name": "Main_Targeting",
            "optimization_goal": "LINK_CLICKS",
            "billing_event": "IMPRESSIONS",
            "bid_strategy": "LOWEST_COST_WITHOUT_CAP",
            "targeting": {
                "geo_locations": {"countries": ["RU"]},
                "description": user_data.get('audience', 'Broad')
            },
            "daily_budget": user_data.get('budget', '1000')
        }
    }

    import json
    json_payload = json.dumps(api_payload, indent=2, ensure_ascii=False)

    sim_text = (
        "🚀 **Симуляция запуска рекламной кампании**\n\n"
        "Сформирован запрос к Facebook Marketing API:\n"
        f"```json\n{json_payload}\n```\n"
        "⚠️ *Внимание: Это демонстрационный режим. Для реального запуска требуется привязка бизнес-менеджера.*"
    )
    await message.answer(sim_text, parse_mode="Markdown")

@dp.message(F.text == "📝 Сгенерировать тексты")
async def generate_ads(message: types.Message, state: FSMContext):
    user_data = await state.get_data()
    project_desc = f"Продукт: {user_data.get('product')}, ЦА: {user_data.get('audience')}, Бюджет: {user_data.get('budget')}"

    if client:
        await message.answer("🤖 ИИ генерирует рекламные тексты...")
        try:
            response = await client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "Ты креативный копирайтер-таргетолог. Напиши 3 варианта рекламных объявлений: 1. Проблема-решение, 2. Эмоциональный, 3. Короткий и дерзкий."},
                    {"role": "user", "content": f"Напиши тексты для проекта: {project_desc}"}
                ]
            )
            ads_text = response.choices[0].message.content
        except Exception as e:
            logging.error(f"OpenAI error: {e}")
            ads_text = "Ошибка при обращении к ИИ. Используйте шаблоны."
    else:
        ads_text = (
            "📝 **Варианты рекламных текстов (Шаблон):**\n\n"
            "**Вариант 1 (Проблема-Решение):**\n"
            "Устали от [Проблема]? Наше решение поможет вам [Результат] уже через неделю! Жмите 'Подробнее'.\n\n"
            "**Вариант 2 (Эмоциональный):**\n"
            "Мечтаете о [Результат]? Сделайте первый шаг к своей мечте с [Продукт]. Ограниченное предложение только до конца недели!\n\n"
            "**Вариант 3 (Короткий/Стильный):**\n"
            "[Продукт] — твой идеальный выбор для [Цель]. Премиальное качество. Заказывай сейчас."
        )
    await message.answer(ads_text)

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Бот остановлен")
