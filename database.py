from peewee import SqliteDatabase
import os

# Создаем директорию для базы данных
if not os.path.exists('data'):
    os.makedirs('data')

# Подключение к базе данных
db = SqliteDatabase('data/library.db')

def create_tables():
    """Создание таблиц в базе данных"""
    from models import Author, Book, BookAuthor, Genre, BookGenre, Copy, Reader, Loan
    db.create_tables([Author, Book, BookAuthor, Genre, BookGenre, Copy, Reader, Loan])