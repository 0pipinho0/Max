import asyncio
import logging

from maxapi import Bot, Dispatcher
from maxapi.filters import F
from maxapi.types import (
    CallbackButton,
    MessageCreated,
    MessageCallback,
    CommandStart,
    Command,
)
from maxapi.utils.inline_keyboard import InlineKeyboardBuilder

logging.basicConfig(level=logging.INFO)

bot = Bot('f9LHodD0cOKtRH6-PxI1lZo6HcWeLZvnTaW0OHrTzCosYwlRBALe82TaSR83VczJ5dUdzHtFifSPsxBQlX4h')
dp = Dispatcher()

# База данных рецептов
RECIPES = {
    "борщ": {
        "ingredients": ["свекла", "капуста", "картошка", "морковь", "лук", "томатная паста", "мясо"],
        "recipe": "1. Сварить бульон\n2. Нарезать овощи\n3. Обжарить свеклу с морковью и луком\n4. Добавить в бульон\n5. Варить до готовности"
    },
    "салат оливье": {
        "ingredients": ["картошка", "морковь", "колбаса", "огурцы", "горошек", "майонез", "яйца"],
        "recipe": "1. Отварить овощи и яйца\n2. Нарезать кубиками\n3. Смешать все\n4. Заправить майонезом"
    },
    "картошка фри": {
        "ingredients": ["картошка", "масло", "соль"],
        "recipe": "1. Нарезать картошку\n2. Обжарить во фритюре\n3. Посолить"
    },
    "гречка с мясом": {
        "ingredients": ["гречка", "мясо", "лук", "морковь", "масло", "соль"],
        "recipe": "1. Обжарить мясо\n2. Добавить лук и морковь\n3. Добавить гречку\n4. Залить водой и тушить"
    }
}


def get_main_keyboard():
    builder = InlineKeyboardBuilder()
    builder.row(CallbackButton(text="📖 О нас", payload="about_us"))
    builder.row(CallbackButton(text="🍲 Рецепты", payload="recipes_list"))
    builder.row(CallbackButton(text="🔍 Поиск по продукту", payload="search_by_product"))
    return builder.as_markup()


def get_recipes_keyboard():
    builder = InlineKeyboardBuilder()
    for recipe_name in RECIPES.keys():
        builder.row(CallbackButton(text=recipe_name.capitalize(), payload=f"recipe_{recipe_name}"))
    builder.row(CallbackButton(text="🔙 Назад", payload="back_to_main"))
    return builder.as_markup()


@dp.message_created(CommandStart())
@dp.message_created(Command('start'))
async def start_command(event: MessageCreated):
    await event.message.answer(
        "🍳 Добро пожаловать в кулинарный бот!\n\nВыберите действие:",
        attachments=[get_main_keyboard()]
    )


@dp.message_callback()
async def handle_callbacks(event: MessageCallback):
    payload = event.callback.payload
    print(f"Нажата кнопка с payload: {payload}")

    if payload == "about_us":
        await event.message.answer(
            "👩‍🍳 Кулинарный бот поможет найти вкусные рецепты!\n\n"
            "📌 Возможности:\n"
            "• Просмотр рецептов\n"
            "• Поиск по продуктам\n"
            "• Подробные инструкции",
            attachments=[get_main_keyboard()]
        )

    elif payload == "recipes_list":
        await event.message.answer(
            "📖 Выберите блюдо:",
            attachments=[get_recipes_keyboard()]
        )

    elif payload == "back_to_main":
        await event.message.answer(
            "🍳 Главное меню:",
            attachments=[get_main_keyboard()]
        )

    elif payload == "search_by_product":
        # ТОЛЬКО ВЫВОДИМ СООБЩЕНИЕ
        await event.message.answer("🔍 Напишите продукт:")

    elif payload.startswith("recipe_"):
        recipe_name = payload.replace("recipe_", "")
        if recipe_name in RECIPES:
            recipe = RECIPES[recipe_name]
            text = f"🍲 {recipe_name.upper()}\n\n📝 Ингредиенты:\n"
            for ing in recipe["ingredients"]:
                text += f"• {ing}\n"
            text += f"\n👨‍🍳 Приготовление:\n{recipe['recipe']}"
            await event.message.answer(text, attachments=[get_recipes_keyboard()])


# Обработчик ВСЕХ текстовых сообщений - ищем рецепты
@dp.message_created(F.message.body.text)
async def search_recipes(event: MessageCreated):
    text = event.message.body.text
    product = text.lower().strip()

    print(f"Поиск рецептов с продуктом: {product}")

    # Ищем рецепты с указанным продуктом
    found_recipes = []
    for recipe_name, recipe_data in RECIPES.items():
        for ingredient in recipe_data["ingredients"]:
            if product in ingredient.lower():
                found_recipes.append(recipe_name)
                break

    if found_recipes:
        builder = InlineKeyboardBuilder()
        for recipe in found_recipes:
            builder.row(CallbackButton(text=recipe.capitalize(), payload=f"recipe_{recipe}"))
        builder.row(CallbackButton(text="🔙 В главное меню", payload="back_to_main"))

        response = f"✅ Найдены рецепты с продуктом '{product}':\n\n"
        for i, recipe in enumerate(found_recipes, 1):
            response += f"{i}. {recipe.capitalize()}\n"

        await event.message.answer(response, attachments=[builder.as_markup()])
    else:
        await event.message.answer(
            f"😔 Ничего не найдено по продукту '{product}'",
            attachments=[get_main_keyboard()]
        )


async def main():
    print("🚀 Бот запущен!")
    print("Теперь любое сообщение будет искать рецепты по продукту")
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())