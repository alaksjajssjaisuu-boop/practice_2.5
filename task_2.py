# -*- coding: utf-8 -*-
"""Задание 2. Приложение 'I love drink' (база данных SQLite)."""
import json
import sqlite3

DB_NAME = "drinks.db"


def get_connection():
    connection = sqlite3.connect(DB_NAME)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS ingredients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            strength REAL NOT NULL,
            stock REAL NOT NULL
        )
    """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS cocktails (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            ingredients TEXT NOT NULL,
            price REAL NOT NULL
        )
    """)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item TEXT NOT NULL,
            quantity REAL NOT NULL,
            total REAL NOT NULL
        )
    """)
    return connection


def input_float(text, minimum=0.0):
    while True:
        value = input(text).strip().replace(",", ".")
        try:
            number = float(value)
        except ValueError:
            print("Нужно число.")
            continue
        if number >= minimum:
            return number
        print(f"Число должно быть не меньше {minimum}.")


def input_text(text):
    while True:
        value = input(text).strip()
        if value:
            return value
        print("Строка не может быть пустой.")


# ---------- Учёт напитков и ингредиентов ----------

def add_ingredient(connection):
    print("\n=== Добавление ингредиента ===")
    name = input_text("Название ингредиента: ")
    strength = input_float("Крепость в процентах (0 для безалкогольного): ")
    stock = input_float("Количество на складе (литры): ", 0)
    try:
        connection.execute(
            "INSERT INTO ingredients (name, strength, stock) "
            "VALUES (?, ?, ?)", (name, strength, stock))
        connection.commit()
        print(f"Ингредиент '{name}' добавлен.")
    except sqlite3.IntegrityError:
        print("Ингредиент с таким названием уже есть.")


def show_stock(connection):
    rows = connection.execute(
        "SELECT name, strength, stock FROM ingredients "
        "ORDER BY name").fetchall()
    print("\n=== Остатки на складе ===")
    if not rows:
        print("Склад пуст, добавьте ингредиенты.")
        return
    for name, strength, stock in rows:
        kind = "алкогольный" if strength > 0 else "безалкогольный"
        print(f"{name} | {strength:.0f}% ({kind}) | {stock:.2f} л")


def restock(connection):
    name = input_text("\nНазвание ингредиента для пополнения: ")
    row = connection.execute(
        "SELECT stock FROM ingredients WHERE name = ?", (name,)).fetchone()
    if row is None:
        print("Такого ингредиента нет. Сначала добавьте его.")
        return
    amount = input_float("Сколько литров добавить: ")
    connection.execute(
        "UPDATE ingredients SET stock = stock + ? WHERE name = ?",
        (amount, name))
    connection.commit()
    print(f"Остаток '{name}' пополнен на {amount:.2f} л.")


# ---------- Коктейли ----------

def cocktail_strength(ingredient_map, composition):
    """Крепость коктейля = средневзвешенная крепость ингредиентов."""
    total_volume = sum(item["volume"] for item in composition)
    if total_volume == 0:
        return 0.0
    alcohol = sum(ingredient_map.get(item["name"], 0) * item["volume"]
                  for item in composition)
    return alcohol / total_volume


def add_cocktail(connection):
    print("\n=== Добавление коктейля ===")
    name = input_text("Название коктейля: ")
    if connection.execute("SELECT 1 FROM cocktails WHERE name = ?",
                          (name,)).fetchone():
        print("Коктейль с таким названием уже есть.")
        return
    rows = connection.execute(
        "SELECT name, strength FROM ingredients").fetchall()
    if not rows:
        print("Сначала добавьте хотя бы один ингредиент.")
        return
    ingredient_map = {row[0]: row[1] for row in rows}
    composition = []
    while True:
        ing_name = input(
            "Ингредиент (название из склада, пусто - закончить): "
        ).strip()
        if not ing_name:
            break
        if ing_name not in ingredient_map:
            print("Такого ингредиента нет на складе.")
            continue
        volume = input_float("Объём в литрах: ")
        composition.append({"name": ing_name, "volume": volume})
    if not composition:
        print("Коктейль без ингредиентов нельзя создать.")
        return
    price = input_float("Цена в рублях: ")
    connection.execute(
        "INSERT INTO cocktails (name, ingredients, price) VALUES (?, ?, ?)",
        (name, json.dumps(composition, ensure_ascii=False), price))
    connection.commit()
    strength = cocktail_strength(ingredient_map, composition)
    print(f"Коктейль '{name}' добавлен. Крепость: {strength:.1f}%.")


def show_cocktails(connection):
    rows = connection.execute(
        "SELECT name, ingredients, price FROM cocktails ORDER BY name"
    ).fetchall()
    print("\n=== Коктейли ===")
    if not rows:
        print("Коктейлей пока нет.")
        return
    ingredient_map = {r[0]: r[1] for r in connection.execute(
        "SELECT name, strength FROM ingredients").fetchall()}
    for name, ingredients_text, price in rows:
        composition = json.loads(ingredients_text)
        strength = cocktail_strength(ingredient_map, composition)
        parts = ", ".join(
            f"{item['name']} {item['volume']} л" for item in composition)
        print(f"{name} | крепость {strength:.1f}% | {parts} | "
              f"{price:.2f} руб.")


# ---------- Продажи ----------

def sell(connection):
    print("\n=== Продажа ===")
    print("1 - коктейль, 2 - алкогольный напиток (ингредиент)")
    choice = input("Что продаём: ").strip()
    if choice == "1":
        name = input_text("Название коктейля: ")
        row = connection.execute(
            "SELECT ingredients, price FROM cocktails WHERE name = ?",
            (name,)).fetchone()
        if row is None:
            print("Такого коктейля нет.")
            return
        composition = json.loads(row[0])
        quantity = input_float("Количество (штук, 1 порция = все объёмы): ",
                               0.01)
        # Проверяем, хватает ли ингредиентов
        for item in composition:
            stock_row = connection.execute(
                "SELECT stock FROM ingredients WHERE name = ?",
                (item["name"],)).fetchone()
            if stock_row is None or stock_row[0] < item["volume"] * quantity:
                print(f"Не хватает ингредиента '{item['name']}'. "
                      "Продажа отменена.")
                return
        for item in composition:
            connection.execute(
                "UPDATE ingredients SET stock = stock - ? WHERE name = ?",
                (item["volume"] * quantity, item["name"]))
        total = row[1] * quantity
        connection.execute(
            "INSERT INTO sales (item, quantity, total) VALUES (?, ?, ?)",
            (name, quantity, total))
        connection.commit()
        print(f"Продано: {name} x {quantity} на сумму {total:.2f} руб.")
    elif choice == "2":
        name = input_text("Название ингредиента: ")
        row = connection.execute(
            "SELECT stock, strength FROM ingredients WHERE name = ?",
            (name,)).fetchone()
        if row is None:
            print("Такого ингредиента нет.")
            return
        if row[1] <= 0:
            print("Это безалкогольный ингредиент, он не продаётся как "
                  "алкогольный напиток.")
            return
        quantity = input_float("Количество в литрах: ", 0.01)
        if row[0] < quantity:
            print(f"На складе только {row[0]:.2f} л. Продажа отменена.")
            return
        # Условная цена: 100 руб. за литр при крепости 40%, пропорционально
        price = 100.0 * row[1] / 40.0
        total = price * quantity
        connection.execute(
            "UPDATE ingredients SET stock = stock - ? WHERE name = ?",
            (quantity, name))
        connection.execute(
            "INSERT INTO sales (item, quantity, total) VALUES (?, ?, ?)",
            (name, quantity, total))
        connection.commit()
        print(f"Продано: {name} x {quantity:.2f} л на сумму {total:.2f} руб.")
    else:
        print("Такого пункта нет.")


def show_sales(connection):
    rows = connection.execute(
        "SELECT item, quantity, total FROM sales ORDER BY id DESC"
    ).fetchall()
    print("\n=== История продаж ===")
    if not rows:
        print("Продаж пока не было.")
        return
    grand_total = 0.0
    for item, quantity, total in rows:
        grand_total += total
        print(f"{item} | {quantity:.2f} | {total:.2f} руб.")
    print(f"Итого выручка: {grand_total:.2f} руб.")


MENU = """
=== Приложение 'I love drink' ===
1 - Добавить ингредиент (напиток)
2 - Остатки на складе
3 - Пополнить запасы
4 - Добавить коктейль
5 - Список коктейлей
6 - Продажа коктейля или напитка
7 - История продаж
0 - Выход
"""


def main():
    connection = get_connection()
    print("База данных drinks.db подключена.")
    while True:
        print(MENU)
        choice = input("Выберите пункт меню: ").strip()
        if choice == "1":
            add_ingredient(connection)
        elif choice == "2":
            show_stock(connection)
        elif choice == "3":
            restock(connection)
        elif choice == "4":
            add_cocktail(connection)
        elif choice == "5":
            show_cocktails(connection)
        elif choice == "6":
            sell(connection)
        elif choice == "7":
            show_sales(connection)
        elif choice == "0":
            print("До свидания!")
            connection.close()
            break
        else:
            print("Такого пункта нет, выберите число от 0 до 7.")


if __name__ == "__main__":
    main()
