import asyncio
import logging
import aiosqlite
from typing import Dict, List, Optional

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

# ТОКЕН БОТА
BOT_TOKEN = 'f9LHodD0cOKtRH6-PxI1lZo6HcWeLZvnTaW0OHrTzCosYwlRBALe82TaSR83VczJ5dUdzHtFifSPsxBQlX4h'

bot = Bot(BOT_TOKEN)
dp = Dispatcher()


# ============= БАЗА ДАННЫХ SQLITE =============
class Database:
    def __init__(self):
        self.conn = None

    async def init_pool(self):
        self.conn = await aiosqlite.connect('recipes.db')
        await self.create_tables()
        print("✅ Подключение к SQLite установлено!")

    async def create_tables(self):
        await self.conn.execute('''
            CREATE TABLE IF NOT EXISTS recipes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                instructions TEXT NOT NULL
            )
        ''')
        await self.conn.execute('''
            CREATE TABLE IF NOT EXISTS ingredients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL
            )
        ''')
        await self.conn.execute('''
            CREATE TABLE IF NOT EXISTS recipe_ingredients (
                recipe_id INTEGER,
                ingredient_id INTEGER,
                FOREIGN KEY (recipe_id) REFERENCES recipes(id),
                FOREIGN KEY (ingredient_id) REFERENCES ingredients(id),
                PRIMARY KEY (recipe_id, ingredient_id)
            )
        ''')
        await self.conn.commit()
        print("✅ Таблицы созданы!")

    async def add_recipe(self, name: str, instructions: str, ingredients: List[str]):
        cursor = await self.conn.execute(
            'INSERT OR IGNORE INTO recipes (name, instructions) VALUES (?, ?)',
            (name, instructions)
        )

        cursor = await self.conn.execute('SELECT id FROM recipes WHERE name = ?', (name,))
        recipe_id = (await cursor.fetchone())[0]

        for ing_name in ingredients:
            await self.conn.execute(
                'INSERT OR IGNORE INTO ingredients (name) VALUES (?)',
                (ing_name.lower(),)
            )
            cursor = await self.conn.execute('SELECT id FROM ingredients WHERE name = ?', (ing_name.lower(),))
            ing_id = (await cursor.fetchone())[0]

            await self.conn.execute(
                'INSERT OR IGNORE INTO recipe_ingredients (recipe_id, ingredient_id) VALUES (?, ?)',
                (recipe_id, ing_id)
            )
        await self.conn.commit()

    async def get_all_recipes(self) -> List[str]:
        cursor = await self.conn.execute('SELECT name FROM recipes ORDER BY name')
        rows = await cursor.fetchall()
        return [row[0] for row in rows]

    async def get_recipe(self, name: str) -> Optional[Dict]:
        cursor = await self.conn.execute('SELECT id, name, instructions FROM recipes WHERE name = ?', (name,))
        recipe = await cursor.fetchone()
        if not recipe:
            return None

        cursor = await self.conn.execute('''
            SELECT i.name FROM ingredients i
            JOIN recipe_ingredients ri ON i.id = ri.ingredient_id
            WHERE ri.recipe_id = ?
        ''', (recipe[0],))
        ingredients = await cursor.fetchall()

        return {
            'name': recipe[1],
            'ingredients': [ing[0] for ing in ingredients],
            'recipe': recipe[2]
        }

    async def search_by_ingredient(self, product: str) -> List[str]:
        cursor = await self.conn.execute('''
            SELECT DISTINCT r.name FROM recipes r
            JOIN recipe_ingredients ri ON r.id = ri.recipe_id
            JOIN ingredients i ON ri.ingredient_id = i.id
            WHERE i.name LIKE ?
            ORDER BY r.name
        ''', (f'%{product.lower()}%',))
        rows = await cursor.fetchall()
        return [row[0] for row in rows]

    async def load_initial_recipes(self):
        cursor = await self.conn.execute('SELECT COUNT(*) FROM recipes')
        count = (await cursor.fetchone())[0]

        if count == 0:
            recipes_data = {
                "борщ": {
                    "ingredients": ["свекла", "капуста", "картошка", "морковь", "лук", "томатная паста", "мясо"],
                    "recipe": "1. Сварить бульон\n2. Нарезать овощи\n3. Обжарить свеклу с морковью и луком\n4. Добавить в бульон\n5. Варить до готовности"
                },
                "салат оливье": {
                    "ingredients": ["картошка", "морковь", "колбаса", "огурцы", "горошек", "майонез", "яйца"],
                    "recipe": "1. Отварить овощи и яйца\n2. Нарезать кубиками\n3. Смешать всё\n4. Заправить майонезом"
                },
                "картошка фри": {
                    "ingredients": ["картошка", "масло", "соль"],
                    "recipe": "1. Нарезать картошку\n2. Обжарить во фритюре\n3. Посолить"
                }
            }
            for name, data in recipes_data.items():
                await self.add_recipe(name, data['recipe'], data['ingredients'])
            print(f"✅ Загружено {len(recipes_data)} рецептов")


db = Database()


# ============= КЛАВИАТУРЫ =============
def get_main_keyboard():
    builder = InlineKeyboardBuilder()
    builder.row(CallbackButton(text="📖 О нас", payload="about_us"))
    builder.row(CallbackButton(text="🍲 Рецепты", payload="recipes_list"))
    builder.row(CallbackButton(text="🔍 Поиск по продукту", payload="search_by_product"))
    return builder.as_markup()


async def get_recipes_keyboard():
    builder = InlineKeyboardBuilder()
    recipes = await db.get_all_recipes()
    for recipe_name in recipes:
        builder.row(CallbackButton(text=recipe_name.capitalize(), payload=f"recipe_{recipe_name}"))
    builder.row(CallbackButton(text="🔙 Назад", payload="back_to_main"))
    return builder.as_markup()


# ============= ОБРАБОТЧИКИ =============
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

    if payload == "about_us":
        await event.message.answer(
            "👩‍🍳 Кулинарный бот с SQLite!\nРецепты хранятся локально.",
            attachments=[get_main_keyboard()]
        )

    elif payload == "recipes_list":
        keyboard = await get_recipes_keyboard()
        await event.message.answer("📖 Выберите блюдо:", attachments=[keyboard])

    elif payload == "back_to_main":
        await event.message.answer("🍳 Главное меню:", attachments=[get_main_keyboard()])

    elif payload == "search_by_product":
        await event.message.answer("🔍 Напишите продукт:")

    elif payload.startswith("recipe_"):
        recipe_name = payload.replace("recipe_", "")
        recipe = await db.get_recipe(recipe_name)

        if recipe:
            text = f"🍲 {recipe['name'].upper()}\n\n📝 Ингредиенты:\n"
            for ing in recipe['ingredients']:
                text += f"• {ing}\n"
            text += f"\n👨‍🍳 Приготовление:\n{recipe['recipe']}"
            keyboard = await get_recipes_keyboard()
            await event.message.answer(text, attachments=[keyboard])
        else:
            await event.message.answer("❌ Рецепт не найден", attachments=[get_main_keyboard()])


@dp.message_created(F.message.body.text)
async def search_recipes(event: MessageCreated):
    product = event.message.body.text.lower().strip()
    found_recipes = await db.search_by_ingredient(product)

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


# ============= ЗАПУСК =============
async def main():
    await db.init_pool()
    await db.load_initial_recipes()
    print("🚀 Бот запущен с SQLite!")
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())