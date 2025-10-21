from nicegui import ui
from peewee import *
import asyncio
from datetime import datetime, timedelta
from models import *
from database import create_tables

class LibrarySystem:
    def __init__(self):
        self.current_tab = 'books'
        self.search_query = ''
        self.search_type = 'title'
        self.init_database()
        
    def init_database(self):
        """Инициализация базы данных и создание тестовых данных"""
        create_tables()
        self.create_sample_data()
    
    def create_sample_data(self):
        """Создание тестовых данных"""
        # Создаем жанры если их нет
        if Genre.select().count() == 0:
            genres = ['Художественная литература', 'Научная фантастика', 'Детектив', 
                     'Фэнтези', 'Научно-популярная', 'Биография', 'История']
            for genre_name in genres:
                Genre.create(name=genre_name)
        
        # Создаем несколько авторов если их нет
        if Author.select().count() == 0:
            authors = [
                {'name': 'Лев Толстой', 'bio': 'Русский писатель'},
                {'name': 'Фёдор Достоевский', 'bio': 'Русский писатель'},
                {'name': 'Айзек Азимов', 'bio': 'Американский писатель-фантаст'}
            ]
            for author_data in authors:
                Author.create(**author_data)
        
        # Создаем тестовые книги если их нет
        if Book.select().count() == 0:
            # Создаем книги
            war_and_peace = Book.create(
                title='Война и мир',
                publication_year=1869,
                publisher='Русский вестник',
                description='Роман-эпопея Льва Толстого'
            )
            crime_and_punishment = Book.create(
                title='Преступление и наказание',
                publication_year=1866, 
                publisher='Русский вестник',
                description='Роман Фёдора Достоевского'
            )
            
            # Связываем с авторами
            tolstoy = Author.get(Author.name == 'Лев Толстой')
            dostoevsky = Author.get(Author.name == 'Фёдор Достоевский')
            
            BookAuthor.create(book=war_and_peace, author=tolstoy)
            BookAuthor.create(book=crime_and_punishment, author=dostoevsky)
            
            # Связываем с жанрами
            fiction = Genre.get(Genre.name == 'Художественная литература')
            BookGenre.create(book=war_and_peace, genre=fiction)
            BookGenre.create(book=crime_and_punishment, genre=fiction)
            
            # Создаем экземпляры
            Copy.create(book=war_and_peace, copy_number=1)
            Copy.create(book=crime_and_punishment, copy_number=1)
    
    async def show_main_interface(self):
        """Главный интерфейс системы"""
        with ui.header().classes('bg-blue-800 text-white'):
            with ui.row().classes('w-full justify-between items-center'):
                ui.label('📚 Система учета личной библиотеки').classes('text-2xl font-bold')
                
                with ui.row():
                    ui.button('📖 Книги', on_click=lambda: self.show_books_tab_ui()).classes('bg-blue-600')
                    ui.button('👥 Читатели', on_click=lambda: self.show_readers_tab_ui()).classes('bg-green-600')
                    ui.button('📋 Выдачи', on_click=lambda: self.show_loans_tab_ui()).classes('bg-orange-600')
                    ui.button('⏰ Просрочки', on_click=lambda: self.show_overdue_tab_ui()).classes('bg-red-600')
        
        # Основной контейнер
        self.main_container = ui.column().classes('w-full')
        await self.show_books_tab_ui()
    
    async def show_books_tab_ui(self):
        """Показать вкладку книг"""
        self.main_container.clear()
        self.current_tab = 'books'
        
        with self.main_container.classes('w-full p-4'):
            # Поиск и фильтры
            with ui.card().classes('w-full mb-4'):
                with ui.row().classes('w-full items-end'):
                    with ui.column():
                        ui.label('Поиск книг').classes('font-bold')
                        with ui.row():
                            self.search_input = ui.input('Поиск', placeholder='Введите название, автора или жанр...') \
                                .classes('w-80')
                            
                            # Простой select с правильным форматом
                            self.search_type_select = ui.select(
                                options={
                                    'title': 'По названию',
                                    'author': 'По автору', 
                                    'genre': 'По жанру'
                                },
                                value='title'
                            ).classes('w-40')
                            
                            ui.button('🔍 Поиск', on_click=self.search_books).classes('bg-blue-500 text-white')
                            ui.button('Очистить', on_click=self.clear_search).classes('bg-gray-500 text-white')
                    
                    ui.space()
                    
                    with ui.column():
                        ui.button('➕ Добавить книгу', on_click=self.show_add_book_dialog) \
                            .classes('bg-green-500 text-white')
            
            # Список книг
            self.books_container = ui.column().classes('w-full')
            await self.load_books()
    
    async def load_books(self, search_query=None, search_type='title'):
        """Загрузка списка книг"""
        if hasattr(self, 'books_container'):
            self.books_container.clear()
        else:
            self.books_container = ui.column().classes('w-full')
        
        query = Book.select()
        
        if search_query:
            if search_type == 'title':
                query = query.where(Book.title.contains(search_query))
            elif search_type == 'author':
                query = query.join(BookAuthor).join(Author).where(Author.name.contains(search_query))
            elif search_type == 'genre':
                query = query.join(BookGenre).join(Genre).where(Genre.name.contains(search_query))
        
        books = query.order_by(Book.title)
        
        if books.count() == 0:
            with self.books_container:
                ui.label('Книги не найдены').classes('text-gray-500 text-center p-8')
            return
        
        for book in books:
            with ui.card().classes('w-full mb-2'):
                with ui.row().classes('w-full items-center'):
                    with ui.column().classes('flex-1'):
                        ui.label(book.title).classes('text-lg font-bold')
                        
                        # Авторы
                        authors = [ba.author.name for ba in book.authors]
                        if authors:
                            ui.label(f"Авторы: {', '.join(authors)}").classes('text-sm text-gray-600')
                        
                        # Жанры
                        genres = [bg.genre.name for bg in book.genres]
                        if genres:
                            ui.label(f"Жанры: {', '.join(genres)}").classes('text-sm text-gray-600')
                        
                        # Экземпляры
                        copies = book.copies
                        available_copies = copies.where(Copy.status == 'available').count()
                        total_copies = copies.count()
                        
                        status_text = f"Экземпляры: {available_copies}/{total_copies} доступно"
                        status_class = 'text-sm ' + ('text-green-600' if available_copies > 0 else 'text-red-600')
                        ui.label(status_text).classes(status_class)
                    
                    with ui.column().classes('items-end'):
                        with ui.row():
                            ui.button('👁️', on_click=lambda b=book: self.show_book_details(b)) \
                                .classes('bg-blue-500 text-white')
                            ui.button('📖', on_click=lambda b=book: self.loan_book(b)) \
                                .classes('bg-green-500 text-white')
    
    async def search_books(self):
        """Поиск книг"""
        query = self.search_input.value
        search_type = self.search_type_select.value
        await self.load_books(query, search_type)
    
    async def clear_search(self):
        """Очистка поиска"""
        self.search_input.value = ''
        await self.load_books()
    
    def show_add_book_dialog(self):
        """Диалог добавления новой книги"""
        with ui.dialog() as dialog, ui.card().classes('w-1/2 p-4'):
            ui.label('Добавить новую книгу').classes('text-xl font-bold mb-4')
            
            with ui.column().classes('w-full gap-3'):
                title_input = ui.input('Название книги').classes('w-full')
                isbn_input = ui.input('ISBN').classes('w-full')
                year_input = ui.input('Год издания').classes('w-full')
                publisher_input = ui.input('Издательство').classes('w-full')
                description_input = ui.textarea('Описание').classes('w-full')
                
                # Выбор авторов
                authors = Author.select().order_by(Author.name)
                author_options = {author.id: author.name for author in authors}
                authors_select = ui.select(
                    options=author_options,
                    multiple=True,
                    label='Авторы'
                ).classes('w-full')
                
                # Выбор жанров
                genres = Genre.select().order_by(Genre.name)
                genre_options = {genre.id: genre.name for genre in genres}
                genres_select = ui.select(
                    options=genre_options,
                    multiple=True,
                    label='Жанры'
                ).classes('w-full')
                
                with ui.row().classes('w-full justify-end gap-2'):
                    ui.button('Отмена', on_click=dialog.close).classes('bg-gray-500 text-white')
                    ui.button('Сохранить', on_click=lambda: self.save_new_book(
                        title_input, isbn_input, year_input, publisher_input, 
                        description_input, authors_select, genres_select, dialog
                    )).classes('bg-green-500 text-white')
        
        dialog.open()
    
    async def save_new_book(self, title_input, isbn_input, year_input, publisher_input, 
                           description_input, authors_select, genres_select, dialog):
        """Сохранение новой книги"""
        try:
            if not title_input.value:
                ui.notify('Введите название книги', type='warning')
                return
                
            with db.atomic():
                # Создаем книгу
                book = Book.create(
                    title=title_input.value,
                    isbn=isbn_input.value or None,
                    publication_year=int(year_input.value) if year_input.value else None,
                    publisher=publisher_input.value or None,
                    description=description_input.value or None
                )
                
                # Добавляем авторов
                for author_id in authors_select.value:
                    BookAuthor.create(book=book, author_id=author_id)
                
                # Добавляем жанры
                for genre_id in genres_select.value:
                    BookGenre.create(book=book, genre_id=genre_id)
                
                # Создаем первый экземпляр
                Copy.create(book=book, copy_number=1)
                
                ui.notify(f'Книга "{book.title}" успешно добавлена!')
                dialog.close()
                await self.load_books()
                
        except Exception as e:
            ui.notify(f'Ошибка при добавлении книги: {str(e)}', type='negative')
    
    def show_book_details(self, book):
        """Показать детали книги"""
        with ui.dialog() as dialog, ui.card().classes('w-2/3 p-4'):
            ui.label(f'Детали книги: {book.title}').classes('text-xl font-bold mb-4')
            
            with ui.column().classes('w-full gap-3'):
                # Основная информация
                ui.label(f'Название: {book.title}').classes('font-bold')
                if book.isbn:
                    ui.label(f'ISBN: {book.isbn}')
                if book.publication_year:
                    ui.label(f'Год издания: {book.publication_year}')
                if book.publisher:
                    ui.label(f'Издательство: {book.publisher}')
                if book.description:
                    ui.label(f'Описание: {book.description}')
                
                # Авторы
                authors = [ba.author.name for ba in book.authors]
                if authors:
                    ui.label(f'Авторы: {", ".join(authors)}')
                
                # Жанры
                genres = [bg.genre.name for bg in book.genres]
                if genres:
                    ui.label(f'Жанры: {", ".join(genres)}')
                
                # Экземпляры
                ui.separator()
                ui.label('Экземпляры:').classes('font-bold')
                
                copies = book.copies.order_by(Copy.copy_number)
                for copy in copies:
                    status_color = {
                        'available': 'text-green-600',
                        'loaned': 'text-orange-600',
                        'lost': 'text-red-600'
                    }.get(copy.status, 'text-gray-600')
                    
                    ui.label(f'Экземпляр #{copy.copy_number}: {copy.status}') \
                        .classes(status_color)
            
            with ui.row().classes('w-full justify-end mt-4'):
                ui.button('Закрыть', on_click=dialog.close).classes('bg-gray-500 text-white')
        
        dialog.open()
    
    async def show_readers_tab_ui(self):
        """Показать вкладку читателей"""
        self.main_container.clear()
        self.current_tab = 'readers'
        
        with self.main_container.classes('w-full p-4'):
            with ui.card().classes('w-full mb-4'):
                with ui.row().classes('w-full justify-between'):
                    ui.label('Управление читателями').classes('text-xl font-bold')
                    ui.button('➕ Добавить читателя', on_click=self.show_add_reader_dialog) \
                        .classes('bg-green-500 text-white')
            
            # Список читателей
            self.readers_container = ui.column().classes('w-full')
            await self.load_readers()
    
    async def load_readers(self):
        """Загрузка списка читателей"""
        if hasattr(self, 'readers_container'):
            self.readers_container.clear()
        
        readers = Reader.select().order_by(Reader.name)
        
        if readers.count() == 0:
            with self.readers_container:
                ui.label('Читатели не найдены').classes('text-gray-500 text-center p-8')
            return
        
        for reader in readers:
            active_loans = reader.loans.where(Loan.status == 'active').count()
            
            with ui.card().classes('w-full mb-2'):
                with ui.row().classes('w-full items-center'):
                    with ui.column().classes('flex-1'):
                        ui.label(reader.name).classes('text-lg font-bold')
                        if reader.email:
                            ui.label(f"Email: {reader.email}").classes('text-sm text-gray-600')
                        if reader.phone:
                            ui.label(f"Телефон: {reader.phone}").classes('text-sm text-gray-600')
                        ui.label(f"Активных выдач: {active_loans}") \
                            .classes('text-sm ' + ('text-green-600' if active_loans == 0 else 'text-orange-600'))
                    
                    with ui.column().classes('items-end'):
                        ui.button('📚 Выдать книгу', on_click=lambda r=reader: self.loan_to_reader(r)) \
                            .classes('bg-blue-500 text-white')
    
    def show_add_reader_dialog(self):
        """Диалог добавления нового читателя"""
        with ui.dialog() as dialog, ui.card().classes('w-1/2 p-4'):
            ui.label('Добавить нового читателя').classes('text-xl font-bold mb-4')
            
            with ui.column().classes('w-full gap-3'):
                name_input = ui.input('ФИО').classes('w-full')
                email_input = ui.input('Email').classes('w-full')
                phone_input = ui.input('Телефон').classes('w-full')
                address_input = ui.textarea('Адрес').classes('w-full')
                
                with ui.row().classes('w-full justify-end gap-2'):
                    ui.button('Отмена', on_click=dialog.close).classes('bg-gray-500 text-white')
                    ui.button('Сохранить', on_click=lambda: self.save_new_reader(
                        name_input, email_input, phone_input, address_input, dialog
                    )).classes('bg-green-500 text-white')
        
        dialog.open()
    
    async def save_new_reader(self, name_input, email_input, phone_input, address_input, dialog):
        """Сохранение нового читателя"""
        try:
            if not name_input.value:
                ui.notify('Введите ФИО читателя', type='warning')
                return
                
            reader = Reader.create(
                name=name_input.value,
                email=email_input.value or None,
                phone=phone_input.value or None,
                address=address_input.value or None
            )
            
            ui.notify(f'Читатель "{reader.name}" успешно добавлен!')
            dialog.close()
            await self.load_readers()
            
        except Exception as e:
            ui.notify(f'Ошибка при добавлении читателя: {str(e)}', type='negative')
    
    async def show_loans_tab_ui(self):
        """Показать вкладку выдач"""
        self.main_container.clear()
        self.current_tab = 'loans'
        
        with self.main_container.classes('w-full p-4'):
            with ui.card().classes('w-full mb-4'):
                with ui.row().classes('w-full justify-between'):
                    ui.label('Управление выдачами').classes('text-xl font-bold')
                    ui.button('📖 Новая выдача', on_click=self.show_new_loan_dialog) \
                        .classes('bg-green-500 text-white')
            
            # Список активных выдач
            self.loans_container = ui.column().classes('w-full')
            await self.load_active_loans()
    
    async def load_active_loans(self):
        """Загрузка активных выдач"""
        if hasattr(self, 'loans_container'):
            self.loans_container.clear()
        
        loans = Loan.select().where(Loan.status == 'active').order_by(Loan.due_date)
        
        if loans.count() == 0:
            with self.loans_container:
                ui.label('Активные выдачи не найдены').classes('text-gray-500 text-center p-8')
            return
        
        for loan in loans:
            is_overdue = loan.due_date < datetime.now().date()
            
            with ui.card().classes('w-full mb-2 ' + ('border-red-500 border-2' if is_overdue else '')):
                with ui.row().classes('w-full items-center'):
                    with ui.column().classes('flex-1'):
                        ui.label(f"Книга: {loan.copy.book.title}").classes('font-bold')
                        ui.label(f"Читатель: {loan.reader.name}").classes('text-sm')
                        ui.label(f"Выдана: {loan.loan_date.strftime('%d.%m.%Y')}").classes('text-sm')
                        
                        due_date_text = f"Срок сдачи: {loan.due_date.strftime('%d.%m.%Y')}"
                        due_date_class = 'text-sm ' + ('text-red-600 font-bold' if is_overdue else 'text-gray-600')
                        ui.label(due_date_text).classes(due_date_class)
                    
                    with ui.column().classes('items-end'):
                        ui.button('✅ Вернуть', on_click=lambda l=loan: self.return_book(l)) \
                            .classes('bg-green-500 text-white')
    
    async def show_overdue_tab_ui(self):
        """Показать вкладку просрочек"""
        self.main_container.clear()
        self.current_tab = 'overdue'
        
        with self.main_container.classes('w-full p-4'):
            ui.label('📚 Книги с истекшим сроком сдачи').classes('text-xl font-bold mb-4')
            
            self.overdue_container = ui.column().classes('w-full')
            await self.load_overdue_books()
    
    async def load_overdue_books(self):
        """Загрузка просроченных книг"""
        if hasattr(self, 'overdue_container'):
            self.overdue_container.clear()
        
        today = datetime.now().date()
        overdue_loans = Loan.select().where(
            (Loan.status == 'active') & 
            (Loan.due_date < today)
        ).order_by(Loan.due_date)
        
        if overdue_loans.count() == 0:
            with self.overdue_container:
                ui.label('Просроченных книг нет').classes('text-green-600 text-center p-8 text-lg')
            return
        
        for loan in overdue_loans:
            days_overdue = (today - loan.due_date).days
            
            with ui.card().classes('w-full mb-2 border-red-500 border-2'):
                with ui.row().classes('w-full items-center'):
                    with ui.column().classes('flex-1'):
                        ui.label(f"📖 {loan.copy.book.title}").classes('text-lg font-bold text-red-700')
                        ui.label(f"👤 Читатель: {loan.reader.name}").classes('text-sm')
                        ui.label(f"📅 Срок сдачи: {loan.due_date.strftime('%d.%m.%Y')}").classes('text-sm')
                        ui.label(f"⏰ Просрочено дней: {days_overdue}").classes('text-sm font-bold text-red-700')
                        
                        # Контактная информация
                        if loan.reader.phone:
                            ui.label(f"📞 Телефон: {loan.reader.phone}").classes('text-sm')
                        if loan.reader.email:
                            ui.label(f"✉️ Email: {loan.reader.email}").classes('text-sm')
                    
                    with ui.column().classes('items-end'):
                        ui.button('✅ Вернуть', on_click=lambda l=loan: self.return_book(l)) \
                            .classes('bg-green-500 text-white')
    
    def loan_book(self, book):
        """Выдача конкретной книги"""
        available_copies = book.copies.where(Copy.status == 'available')
        
        if available_copies.count() == 0:
            ui.notify('Нет доступных экземпляров для выдачи', type='warning')
            return
        
        with ui.dialog() as dialog, ui.card().classes('w-1/2 p-4'):
            ui.label(f'Выдача книги: {book.title}').classes('text-xl font-bold mb-4')
            
            with ui.column().classes('w-full gap-3'):
                # Выбор читателя
                readers = Reader.select().order_by(Reader.name)
                reader_options = {reader.id: reader.name for reader in readers}
                reader_select = ui.select(
                    options=reader_options,
                    label='Читатель'
                ).classes('w-full')
                
                # Срок выдачи
                days_options = {'7': '7 дней', '14': '14 дней', '21': '21 день', '30': '30 дней'}
                days_select = ui.select(
                    options=days_options,
                    value='14',
                    label='Срок выдачи'
                ).classes('w-full')
                
                with ui.row().classes('w-full justify-end gap-2'):
                    ui.button('Отмена', on_click=dialog.close).classes('bg-gray-500 text-white')
                    ui.button('Выдать', on_click=lambda: self.process_loan(
                        book, reader_select, days_select, dialog
                    )).classes('bg-green-500 text-white')
        
        dialog.open()
    
    def loan_to_reader(self, reader):
        """Выдача книги конкретному читателю"""
        available_books = Book.select().join(Copy).where(Copy.status == 'available').distinct()
        
        with ui.dialog() as dialog, ui.card().classes('w-1/2 p-4'):
            ui.label(f'Выдача книги читателю: {reader.name}').classes('text-xl font-bold mb-4')
            
            with ui.column().classes('w-full gap-3'):
                # Выбор книги
                book_options = {book.id: book.title for book in available_books}
                book_select = ui.select(
                    options=book_options,
                    label='Книга'
                ).classes('w-full')
                
                # Срок выдачи
                days_options = {'7': '7 дней', '14': '14 дней', '21': '21 день', '30': '30 дней'}
                days_select = ui.select(
                    options=days_options,
                    value='14',
                    label='Срок выдачи'
                ).classes('w-full')
                
                with ui.row().classes('w-full justify-end gap-2'):
                    ui.button('Отмена', on_click=dialog.close).classes('bg-gray-500 text-white')
                    ui.button('Выдать', on_click=lambda: self.process_loan_to_reader(
                        reader, book_select, days_select, dialog
                    )).classes('bg-green-500 text-white')
        
        dialog.open()
    
    async def process_loan(self, book, reader_select, days_select, dialog):
        """Обработка выдачи конкретной книги"""
        try:
            if not reader_select.value:
                ui.notify('Выберите читателя', type='warning')
                return
            
            # Берем первый доступный экземпляр
            available_copy = book.copies.where(Copy.status == 'available').first()
            if not available_copy:
                ui.notify('Нет доступных экземпляров', type='warning')
                return
            
            due_date = datetime.now().date() + timedelta(days=int(days_select.value))
            
            # Создаем запись о выдаче
            Loan.create(
                copy=available_copy,
                reader_id=reader_select.value,
                due_date=due_date
            )
            
            # Обновляем статус экземпляра
            available_copy.status = 'loaned'
            available_copy.save()
            
            ui.notify(f'Книга "{book.title}" успешно выдана!')
            dialog.close()
            await self.load_active_loans()
            
        except Exception as e:
            ui.notify(f'Ошибка при выдаче книги: {str(e)}', type='negative')
    
    async def process_loan_to_reader(self, reader, book_select, days_select, dialog):
        """Обработка выдачи книги конкретному читателю"""
        try:
            if not book_select.value:
                ui.notify('Выберите книгу', type='warning')
                return
            
            # Находим доступный экземпляр выбранной книги
            available_copy = Copy.select().where(
                (Copy.book_id == book_select.value) & 
                (Copy.status == 'available')
            ).first()
            
            if not available_copy:
                ui.notify('Нет доступных экземпляров выбранной книги', type='warning')
                return
            
            due_date = datetime.now().date() + timedelta(days=int(days_select.value))
            
            # Создаем запись о выдаче
            Loan.create(
                copy=available_copy,
                reader=reader,
                due_date=due_date
            )
            
            # Обновляем статус экземпляра
            available_copy.status = 'loaned'
            available_copy.save()
            
            ui.notify(f'Книга успешно выдана читателю {reader.name}!')
            dialog.close()
            await self.load_active_loans()
            
        except Exception as e:
            ui.notify(f'Ошибка при выдаче книги: {str(e)}', type='negative')
    
    def show_new_loan_dialog(self):
        """Диалог новой выдачи"""
        available_books = Book.select().join(Copy).where(Copy.status == 'available').distinct()
        readers = Reader.select().order_by(Reader.name)
        
        with ui.dialog() as dialog, ui.card().classes('w-1/2 p-4'):
            ui.label('Новая выдача книги').classes('text-xl font-bold mb-4')
            
            with ui.column().classes('w-full gap-3'):
                # Выбор книги
                book_options = {book.id: book.title for book in available_books}
                book_select = ui.select(
                    options=book_options,
                    label='Книга'
                ).classes('w-full')
                
                # Выбор читателя
                reader_options = {reader.id: reader.name for reader in readers}
                reader_select = ui.select(
                    options=reader_options,
                    label='Читатель'
                ).classes('w-full')
                
                # Срок выдачи
                days_options = {'7': '7 дней', '14': '14 дней', '21': '21 день', '30': '30 дней'}
                days_select = ui.select(
                    options=days_options,
                    value='14',
                    label='Срок выдачи'
                ).classes('w-full')
                
                with ui.row().classes('w-full justify-end gap-2'):
                    ui.button('Отмена', on_click=dialog.close).classes('bg-gray-500 text-white')
                    ui.button('Выдать', on_click=lambda: self.process_new_loan(
                        book_select, reader_select, days_select, dialog
                    )).classes('bg-green-500 text-white')
        
        dialog.open()
    
    async def process_new_loan(self, book_select, reader_select, days_select, dialog):
        """Обработка новой выдачи"""
        try:
            if not book_select.value or not reader_select.value:
                ui.notify('Выберите книгу и читателя', type='warning')
                return
            
            # Находим доступный экземпляр
            available_copy = Copy.select().where(
                (Copy.book_id == book_select.value) & 
                (Copy.status == 'available')
            ).first()
            
            if not available_copy:
                ui.notify('Нет доступных экземпляров выбранной книги', type='warning')
                return
            
            due_date = datetime.now().date() + timedelta(days=int(days_select.value))
            
            # Создаем запись о выдаче
            Loan.create(
                copy=available_copy,
                reader_id=reader_select.value,
                due_date=due_date
            )
            
            # Обновляем статус экземпляра
            available_copy.status = 'loaned'
            available_copy.save()
            
            ui.notify('Книга успешно выдана!')
            dialog.close()
            await self.load_active_loans()
            
        except Exception as e:
            ui.notify(f'Ошибка при выдаче книги: {str(e)}', type='negative')
    
    async def return_book(self, loan):
        """Возврат книги"""
        try:
            # Обновляем запись о выдаче
            loan.return_date = datetime.now().date()
            loan.status = 'returned'
            loan.save()
            
            # Обновляем статус экземпляра
            loan.copy.status = 'available'
            loan.copy.save()
            
            ui.notify(f'Книга "{loan.copy.book.title}" возвращена!')
            
            # Обновляем интерфейс
            if self.current_tab == 'loans':
                await self.load_active_loans()
            elif self.current_tab == 'overdue':
                await self.load_overdue_books()
            
        except Exception as e:
            ui.notify(f'Ошибка при возврате книги: {str(e)}', type='negative')

# Создаем и запускаем приложение
library_app = LibrarySystem()

@ui.page('/')
async def main_page():
    await library_app.show_main_interface()

if __name__ in {"__main__", "__mp_main__"}:
    ui.run(title="Система учета библиотеки", port=8080, reload=False)