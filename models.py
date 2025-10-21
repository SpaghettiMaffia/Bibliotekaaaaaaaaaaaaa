from peewee import *
from database import db
from datetime import datetime, timedelta

class BaseModel(Model):
    class Meta:
        database = db

class Author(BaseModel):
    name = CharField(max_length=100, unique=True)
    bio = TextField(null=True)
    created_at = DateTimeField(default=datetime.now)

class Genre(BaseModel):
    name = CharField(max_length=50, unique=True)
    description = TextField(null=True)

class Book(BaseModel):
    title = CharField(max_length=200)
    isbn = CharField(max_length=20, null=True, unique=True)
    publication_year = IntegerField(null=True)
    publisher = CharField(max_length=100, null=True)
    description = TextField(null=True)
    created_at = DateTimeField(default=datetime.now)

class BookAuthor(BaseModel):
    book = ForeignKeyField(Book, backref='authors')
    author = ForeignKeyField(Author, backref='books')

class BookGenre(BaseModel):
    book = ForeignKeyField(Book, backref='genres')
    genre = ForeignKeyField(Genre, backref='books')

class Copy(BaseModel):
    book = ForeignKeyField(Book, backref='copies')
    copy_number = IntegerField(default=1)
    barcode = CharField(max_length=50, null=True, unique=True)
    acquisition_date = DateField(default=datetime.now)
    condition = CharField(max_length=20, default='good')  # good, fair, poor
    status = CharField(max_length=20, default='available')  # available, loaned, lost

class Reader(BaseModel):
    name = CharField(max_length=100)
    email = CharField(max_length=100, null=True, unique=True)
    phone = CharField(max_length=20, null=True)
    address = TextField(null=True)
    created_at = DateTimeField(default=datetime.now)

class Loan(BaseModel):
    copy = ForeignKeyField(Copy, backref='loans')
    reader = ForeignKeyField(Reader, backref='loans')
    loan_date = DateField(default=datetime.now)
    due_date = DateField()
    return_date = DateField(null=True)
    status = CharField(max_length=20, default='active')  # active, returned, overdue