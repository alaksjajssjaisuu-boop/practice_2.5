# -*- coding: utf-8 -*-
"""Задание 3. Монитор курса валют с хранением групп в базе данных
(вместо файла save.json из практической 2.2)."""
import sqlite3

import requests

URL = "https://www.cbr-xml-daily.ru/daily_json.js"
DB_NAME = "currencies.db"


def get_connection():
    connection = sqlite3.connect(DB_NAME)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS groups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            code TEXT NOT NULL,
            UNIQUE(name, code)
        )
    """)
    return connection


def load_rates():
    """Получаем актуальные курсы с сайта ЦБ."""
    try:
        response = requests.get(URL, timeout=10)
        response.raise_for_status()
        return response.json()["Valute"]
    except requests.exceptions.RequestException:
        print("Ошибка: не удалось получить курсы валют. "
              "Проверьте подключение к интернету.")
        return {}


def rate_line(valute):
    return (f"{valute['CharCode']} ({valute['Name']}): "
            f"{valute['Value']:.4f} руб. за {valute['Nominal']} ед.")


def show_all(rates):
    if not rates:
        print("Нет данных о курсах.")
        return
    print("\nТекущие курсы всех валют:")
    for valute in rates.values():
        print("  " + rate_line(valute))


def show_one(rates):
    code = input("Введите код валюты (например USD): ").strip().upper()
    if code in rates:
        print("\nКурс " + code + ":")
        print("  " + rate_line(rates[code]))
    else:
        print(f"Валюта с кодом {code} не найдена.")


def create_group(connection):
    name = input("Введите название группы: ").strip()
    if not name:
        print("Название не может быть пустым.")
        return
    try:
        connection.execute("INSERT INTO groups (name, code) VALUES (?, ?)",
                           (name, ""))
        connection.commit()
        print(f"Группа '{name}' создана.")
    except sqlite3.IntegrityError:
        print("Группа с таким названием уже существует.")


def group_codes(connection, name):
    rows = connection.execute(
        "SELECT code FROM groups WHERE name = ?", (name,)).fetchall()
    return [row[0] for row in rows if row[0]]


def show_groups(connection, rates):
    names = [row[0] for row in connection.execute(
        "SELECT DISTINCT name FROM groups").fetchall()]
    if not names:
        print("\nСозданных групп пока нет.")
        return
    print("\nВаши группы валют:")
    for name in names:
        print(f"\nГруппа '{name}':")
        codes = group_codes(connection, name)
        if not codes:
            print("  (пусто)")
            continue
        for code in codes:
            if code in rates:
                print("  " + rate_line(rates[code]))
            else:
                print(f"  {code}: курс недоступен")


def add_to_group(connection, rates):
    name = input("Введите название группы: ").strip()
    if not connection.execute(
            "SELECT 1 FROM groups WHERE name = ? LIMIT 1",
            (name,)).fetchone():
        print("Такой группы нет. Сначала создайте её.")
        return
    code = input("Введите код валюты (например USD): ").strip().upper()
    if code not in rates:
        print("Такой валюты нет в списке ЦБ.")
        return
    try:
        connection.execute(
            "INSERT INTO groups (name, code) VALUES (?, ?)", (name, code))
        connection.commit()
        print(f"Валюта {code} добавлена в группу '{name}'.")
    except sqlite3.IntegrityError:
        print("Эта валюта уже есть в группе.")


def remove_from_group(connection):
    name = input("Введите название группы: ").strip()
    if not group_codes(connection, name):
        print("Такой группы нет или она пуста.")
        return
    code = input("Введите код валюты для удаления: ").strip().upper()
    cursor = connection.execute(
        "DELETE FROM groups WHERE name = ? AND code = ?", (name, code))
    connection.commit()
    if cursor.rowcount:
        print(f"Валюта {code} удалена из группы '{name}'.")
    else:
        print("Этой валюты нет в группе.")


MENU = """
=== Монитор курса валют (ЦБ РФ) ===
1 - Курсы всех валют
2 - Курс валюты по коду
3 - Создать группу валют
4 - Посмотреть все группы
5 - Добавить валюту в группу
6 - Удалить валюту из группы
0 - Выход
"""


def main():
    connection = get_connection()
    print(f"База данных {DB_NAME} подключена, группы хранятся в ней.")
    rates = load_rates()
    while True:
        print(MENU)
        choice = input("Выберите пункт меню: ").strip()
        if choice == "1":
            show_all(rates)
        elif choice == "2":
            show_one(rates)
        elif choice == "3":
            create_group(connection)
        elif choice == "4":
            show_groups(connection, rates)
        elif choice == "5":
            add_to_group(connection, rates)
        elif choice == "6":
            remove_from_group(connection)
        elif choice == "0":
            print("До свидания!")
            connection.close()
            break
        else:
            print("Такого пункта нет, выберите число от 0 до 6.")


if __name__ == "__main__":
    main()
