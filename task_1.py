# -*- coding: utf-8 -*-
"""Задание 1. Приложение по работе со студентами (база данных SQLite)."""
import sqlite3

DB_NAME = "students.db"


class Student:
    """Сущность студента."""

    def __init__(self, student_id, first_name, last_name, patronymic,
                 group, grades):
        self.id = student_id
        self.first_name = first_name
        self.last_name = last_name
        self.patronymic = patronymic
        self.group = group
        self.grades = grades  # массив из 4 оценок

    def average(self):
        if not self.grades:
            return 0.0
        return sum(self.grades) / len(self.grades)

    def __str__(self):
        grades = ", ".join(str(g) for g in self.grades)
        return (f"ID {self.id}: {self.last_name} {self.first_name} "
                f"{self.patronymic}, группа {self.group}, "
                f"оценки [{grades}], средний балл {self.average():.2f}")


def get_connection():
    connection = sqlite3.connect(DB_NAME)
    connection.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            patronymic TEXT NOT NULL,
            group_name TEXT NOT NULL,
            grades TEXT NOT NULL
        )
    """)
    return connection


def input_int(text, low, high):
    """Безопасный ввод целого числа в диапазоне."""
    while True:
