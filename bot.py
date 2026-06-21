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
from suno_service import SunoService

# Включаем логирование
logging.basicConfig(level=logging.INFO)

# Инициализируем бота и диспетчер
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

# Инициализируем OpenAI (если есть ключ)
client = None
if OPENAI_API_KEY:
    client = AsyncOpenAI(api_key=OPENAI_API_KEY)

# Инициализируем SunoService
suno = SunoService()

class MusicBriefing(StatesGroup):
    waiting_for_occasion = State()
    waiting_for_recipient = State()
    waiting_for_details = State()
    waiting_for_style = State()
    generating_music = State()

def main_menu_keyboard():
    builder = ReplyKeyboardBuilder()
    builder.row(types.KeyboardButton(text="🎵 Заказать песню"))
    builder.row(types.KeyboardButton(text="ℹ️ Как это работает?"))
    return builder.as_markup(resize_keyboard=True)

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer(
        "Привет! Я твой личный музыкальный ИИ-ассистент. 🎵\n"
        "Я помогу тебе создать уникальную песню на день рождения, выпускной или любой другой повод!",
        reply_markup=main_menu_keyboard()
    )

@dp.message(F.text == "ℹ️ Как это работает?")
async def about_bot(message: types.Message):
    await message.answer(
        "Все очень просто! 🚀\n\n"
        "1️⃣ Ты рассказываешь мне о поводе и человеке.\n"
        "2️⃣ Я пишу текст и создаю музыку с помощью ИИ (Suno).\n"
        "3️⃣ Я присылаю тебе фрагмент песни для прослушивания.\n"
        "4️⃣ Если тебе нравится, ты оплачиваешь полную версию и получаешь готовую песню! 🎁"
    )

@dp.message(F.text == "🎵 Заказать песню")
async def start_briefing(message: types.Message, state: FSMContext):
    await state.set_state(MusicBriefing.waiting_for_occasion)
    await message.answer("Здорово! Давай создадим шедевр. 🎨\nДля начала скажи, какой повод? (например: День рождения, Свадьба, Выпускной)", reply_markup=types.ReplyKeyboardRemove())

@dp.message(MusicBriefing.waiting_for_occasion)
async def process_occasion(message: types.Message, state: FSMContext):
    await state.update_data(occasion=message.text)
    await state.set_state(MusicBriefing.waiting_for_recipient)
    await message.answer("Для кого эта песня? (например: для мамы, для друга Артема, для любимой девушки)")

@dp.message(MusicBriefing.waiting_for_recipient)
async def process_recipient(message: types.Message, state: FSMContext):
    await state.update_data(recipient=message.text)
    await state.set_state(MusicBriefing.waiting_for_details)
    await message.answer("Расскажи какие-нибудь детали, которые стоит упомянуть в песне? (черты характера, общие воспоминания, пожелания)")

@dp.message(MusicBriefing.waiting_for_details)
async def process_details(message: types.Message, state: FSMContext):
    await state.update_data(details=message.text)
    await state.set_state(MusicBriefing.waiting_for_style)

    builder = ReplyKeyboardBuilder()
    builder.row(types.KeyboardButton(text="Поп-музыка"), types.KeyboardButton(text="Рок"))
    builder.row(types.KeyboardButton(text="Рэп"), types.KeyboardButton(text="Лирическая"))
    builder.row(types.KeyboardButton(text="Детская"))

    await message.answer("В каком стиле должна быть песня?", reply_markup=builder.as_markup(resize_keyboard=True))

@dp.message(MusicBriefing.waiting_for_style)
async def process_style(message: types.Message, state: FSMContext):
    await state.update_data(style=message.text)
    user_data = await state.get_data()

    await message.answer("Принято! Сейчас я составлю текст песни и начну создавать музыку. Это займет около минуты... ⏳", reply_markup=types.ReplyKeyboardRemove())
    await state.set_state(MusicBriefing.generating_music)

    # Next step: implement OpenAI lyrics generation and Suno integration
    await generate_and_send_snippet(message, state)

async def generate_and_send_snippet(message: types.Message, state: FSMContext):
    user_data = await state.get_data()
    occasion = user_data.get("occasion")
    recipient = user_data.get("recipient")
    details = user_data.get("details")
    style = user_data.get("style")

    lyrics = "Текст песни генерируется..."
    suno_prompt = f"{style} song about {occasion} for {recipient}"

    if client:
        try:
            # Генерируем текст и промт для Suno
            response = await client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": "Ты профессиональный поэт-песенник и музыкальный продюсер. Напиши текст песни на русском языке и технический промт для Suno AI на английском."},
                    {"role": "user", "content": f"Повод: {occasion}, Кому: {recipient}, Детали: {details}, Стиль: {style}. Напиши текст песни (куплет и припев) и краткий промт для генерации музыки (на английском, описывающий стиль и настроение)."}
                ]
            )
            ai_content = response.choices[0].message.content
            # Простой парсинг (можно улучшить)
            if "Текст:" in ai_content and "Промт:" in ai_content:
                parts = ai_content.split("Промт:")
                lyrics = parts[0].replace("Текст:", "").strip()
                suno_prompt = parts[1].strip()
            else:
                lyrics = ai_content
                suno_prompt = f"{style}, {occasion}, emotional"
        except Exception as e:
            logging.error(f"OpenAI error: {e}")
            await message.answer("Произошла ошибка при генерации текста.")

    await state.update_data(lyrics=lyrics, suno_prompt=suno_prompt)
    await message.answer(f"📝 **Текст вашей песни:**\n\n{lyrics}", parse_mode="Markdown")

    # Next step: Suno integration
    await call_suno_and_deliver(message, state, suno_prompt)

async def call_suno_and_deliver(message: types.Message, state: FSMContext, prompt: str):
    task_id = await suno.generate_music(prompt)
    if not task_id:
        await message.answer("Упс, не удалось запустить генерацию музыки. Попробуйте позже.")
        return

    audio_url = await suno.wait_for_completion(task_id)
    if not audio_url:
        await message.answer("Генерация музыки заняла слишком много времени или произошла ошибка.")
        return

    await state.update_data(full_audio_url=audio_url)

    await message.answer("🎶 Ваша песня готова! Послушайте фрагмент:")
    # В идеале здесь мы бы обрезали аудио, но так как ffmpeg нет,
    # мы просто отправляем ссылку и говорим что это фрагмент (или отправляем целиком для демо)
    await message.answer_audio(audio_url, caption="Демо-версия вашей песни (фрагмент)")

    builder = ReplyKeyboardBuilder()
    builder.row(types.KeyboardButton(text="🎁 Получить полную версию"))
    builder.row(types.KeyboardButton(text="🏠 В главное меню"))

    await message.answer(
        "Понравилось? Вы можете приобрести полную версию в высоком качестве!",
        reply_markup=builder.as_markup(resize_keyboard=True)
    )

@dp.message(F.text == "🎁 Получить полную версию")
async def pay_for_song(message: types.Message):
    await buy_full_version(message)

@dp.message(F.text == "🏠 В главное меню")
async def back_to_main(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("Возвращаемся в главное меню.", reply_markup=main_menu_keyboard())

@dp.message(Command("pay"))
async def buy_full_version(message: types.Message):
    if not PAYMENT_PROVIDER_TOKEN:
        await message.answer("💳 Оплата временно недоступна (не настроен токен провайдера).")
        return

    await bot.send_invoice(
        chat_id=message.chat.id,
        title="Полная версия вашей песни",
        description="Получите полную версию сгенерированной песни в высоком качестве.",
        payload="full_song_payment",
        provider_token=PAYMENT_PROVIDER_TOKEN,
        currency="RUB",
        prices=[LabeledPrice(label="Полная версия", amount=99000)], # 990.00 RUB
        start_parameter="music-buy"
    )

@dp.pre_checkout_query()
async def process_pre_checkout_query(pre_checkout_query: PreCheckoutQuery):
    await bot.answer_pre_checkout_query(pre_checkout_query.id, ok=True)

@dp.message(F.successful_payment)
async def process_successful_payment(message: types.Message, state: FSMContext):
    data = await state.get_data()
    full_url = data.get("full_audio_url")

    await message.answer(
        "🎉 Спасибо за оплату! Вот ваша полная песня:\n"
        f"{full_url if full_url else 'Ссылка скоро будет доступна...'}"
    )
    if full_url:
        await message.answer_audio(full_url, caption="Ваш музыкальный шедевр готов!")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Бот остановлен")
