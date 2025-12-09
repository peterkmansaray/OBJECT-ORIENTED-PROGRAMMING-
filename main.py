# smart_library_gui_dark.py
import sys
import hashlib
import psycopg2
from psycopg2 import sql
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QStackedWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem, QMessageBox,
    QComboBox, QSpinBox, QTextEdit, QDateEdit, QDialog, QFormLayout, QListWidget,
    QListWidgetItem, QSizePolicy, QFrame, QSpacerItem, QHeaderView, QAbstractItemView
)
from PyQt5.QtCore import QDate, Qt, QSize
from datetime import date, timedelta

# ---------- DATABASE CONFIGURATION ----------
DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'dbname': 'smart_lib',
    'user': 'postgres',
    'password': 'kalie1234'
}

# ---------- HELPERS ----------
def get_connection():
    conn = psycopg2.connect(
        host=DB_CONFIG['host'],
        port=DB_CONFIG['port'],
        dbname=DB_CONFIG['dbname'],
        user=DB_CONFIG['user'],
        password=DB_CONFIG['password']
    )
    conn.autocommit = True
    return conn

def hash_password(plain: str) -> str:
    return hashlib.sha256(plain.encode('utf-8')).hexdigest()

def create_tables():
    queries = [
        """
        CREATE TABLE IF NOT EXISTS users (
            id SERIAL PRIMARY KEY,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT,
            role TEXT DEFAULT 'staff'
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS author (
            id SERIAL PRIMARY KEY,
            name TEXT NOT NULL,
            bio TEXT,
            nationality TEXT,
            birth_year INTEGER
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS member (
            id SERIAL PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT UNIQUE,
            phone TEXT,
            membership_type TEXT,
            join_date DATE
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS bookclub (
            id SERIAL PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT,
            meeting_day TEXT
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS book (
            id SERIAL PRIMARY KEY,
            title TEXT NOT NULL,
            author_id INTEGER REFERENCES author(id) ON DELETE SET NULL,
            isbn TEXT UNIQUE,
            publisher TEXT,
            published_year INTEGER,
            genre TEXT,
            copies_available INTEGER DEFAULT 1
        );
        """,
        """
        CREATE TABLE IF NOT EXISTS loan (
            id SERIAL PRIMARY KEY,
            book_id INTEGER REFERENCES book(id) ON DELETE CASCADE,
            member_id INTEGER REFERENCES member(id) ON DELETE CASCADE,
            loan_date DATE,
            due_date DATE,
            return_date DATE,
            status TEXT
        );
        """
    ]
    conn = get_connection()
    cur = conn.cursor()
    for q in queries:
        cur.execute(q)

    # create default admin user if not exists
    admin_hash = hash_password("admin")
    cur.execute(
        "INSERT INTO users (username, password_hash, full_name, role) VALUES (%s, %s, %s, %s) ON CONFLICT (username) DO NOTHING;",
        ('admin', admin_hash, 'Administrator', 'admin')
    )
    cur.close()
    conn.close()

# ---------- Base Tab with DB helper ----------
class BaseTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

    def run_query(self, query, params=None, fetch=False):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(query, params or ())
        data = None
        if fetch:
            data = cur.fetchall()
        cur.close()
        conn.close()
        return data

# ---------- Author Tab ----------
class AuthorTab(BaseTab):
    def __init__(self):
        super().__init__()
        self.build_ui()
        self.load_authors()

    def build_ui(self):
        layout = QVBoxLayout()
        header = QLabel("Authors")
        header.setObjectName("sectionHeader")
        layout.addWidget(header)

        form_row = QHBoxLayout()

        form_left = QVBoxLayout()
        self.name_input = QLineEdit()
        self.nationality_input = QLineEdit()
        form_left.addWidget(QLabel("Name"))
        form_left.addWidget(self.name_input)
        form_left.addWidget(QLabel("Nationality"))
        form_left.addWidget(self.nationality_input)

        form_right = QVBoxLayout()
        self.birthyear_input = QSpinBox()
        self.birthyear_input.setRange(0, 2200)
        self.bio_input = QTextEdit()
        form_right.addWidget(QLabel("Birth Year"))
        form_right.addWidget(self.birthyear_input)
        form_right.addWidget(QLabel("Bio"))
        form_right.addWidget(self.bio_input)

        form_row.addLayout(form_left)
        form_row.addLayout(form_right)
        layout.addLayout(form_row)

        btn_row = QHBoxLayout()
        self.add_btn = QPushButton("Add")
        self.update_btn = QPushButton("Update")
        self.delete_btn = QPushButton("Delete")
        self.refresh_btn = QPushButton("Refresh")
        btn_row.addWidget(self.add_btn)
        btn_row.addWidget(self.update_btn)
        btn_row.addWidget(self.delete_btn)
        btn_row.addWidget(self.refresh_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        # table
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(['ID','Name','Nationality','Birth Year','Bio'])
        self.table.setColumnHidden(0, True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setStyleSheet("""
            QTableWidget { border-radius: 8px; }
            QTableWidget::item { padding: 8px; }
        """)
        layout.addWidget(self.table)

        self.setLayout(layout)

        # signals
        self.add_btn.clicked.connect(self.add_author)
        self.update_btn.clicked.connect(self.update_author)
        self.delete_btn.clicked.connect(self.delete_author)
        self.refresh_btn.clicked.connect(self.load_authors)
        self.table.cellClicked.connect(self.on_row_selected)

    def add_author(self):
        name = self.name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Validation", "Author name required")
            return
        q = "INSERT INTO author (name, bio, nationality, birth_year) VALUES (%s,%s,%s,%s)"
        self.run_query(q, (name, self.bio_input.toPlainText().strip(), self.nationality_input.text().strip(), self.birthyear_input.value()))
        self.load_authors()
        self.clear_form()

    def load_authors(self):
        rows = self.run_query("SELECT id,name,nationality,birth_year,bio FROM author ORDER BY id", fetch=True) or []
        self.table.setRowCount(0)
        for r in rows:
            row = self.table.rowCount()
            self.table.insertRow(row)
            for i, v in enumerate(r):
                self.table.setItem(row, i, QTableWidgetItem(str(v) if v is not None else ""))

    def on_row_selected(self, row, col):
        if not self.table.item(row,0): return
        self.name_input.setText(self.table.item(row,1).text())
        self.nationality_input.setText(self.table.item(row,2).text())
        try:
            self.birthyear_input.setValue(int(self.table.item(row,3).text()) if self.table.item(row,3).text() else 0)
        except Exception:
            self.birthyear_input.setValue(0)
        self.bio_input.setText(self.table.item(row,4).text())

    def get_selected_id(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows: return None
        r = rows[0].row()
        return int(self.table.item(r,0).text())

    def update_author(self):
        sel = self.get_selected_id()
        if not sel:
            QMessageBox.warning(self, "Selection", "Select an author")
            return
        q = "UPDATE author SET name=%s, bio=%s, nationality=%s, birth_year=%s WHERE id=%s"
        self.run_query(q, (self.name_input.text().strip(), self.bio_input.toPlainText().strip(),
                           self.nationality_input.text().strip(), self.birthyear_input.value(), sel))
        self.load_authors()

    def delete_author(self):
        sel = self.get_selected_id()
        if not sel:
            QMessageBox.warning(self, "Selection", "Select an author")
            return
        r = QMessageBox.question(self, "Confirm", "Delete selected author?")
        if r != QMessageBox.Yes:
            return
        self.run_query("DELETE FROM author WHERE id=%s", (sel,))
        self.load_authors()

    def clear_form(self):
        self.name_input.clear()
        self.nationality_input.clear()
        self.birthyear_input.setValue(0)
        self.bio_input.clear()

# ---------- Book Tab ----------
class BookTab(BaseTab):
    def __init__(self, author_tab: AuthorTab):
        super().__init__()
        self.author_tab = author_tab
        self.build_ui()
        self.load_authors()
        self.load_books()

    def build_ui(self):
        layout = QVBoxLayout()
        header = QLabel("Books")
        header.setObjectName("sectionHeader")
        layout.addWidget(header)

        form_row = QHBoxLayout()
        left = QVBoxLayout()
        right = QVBoxLayout()

        self.title_input = QLineEdit()
        self.isbn_input = QLineEdit()
        self.publisher_input = QLineEdit()
        left.addWidget(QLabel("Title")); left.addWidget(self.title_input)
        left.addWidget(QLabel("ISBN")); left.addWidget(self.isbn_input)
        left.addWidget(QLabel("Publisher")); left.addWidget(self.publisher_input)

        self.author_combo = QComboBox()
        self.pubyear = QSpinBox(); self.pubyear.setRange(0,9999)
        self.genre_input = QLineEdit()
        self.copies_spin = QSpinBox(); self.copies_spin.setRange(0,9999); self.copies_spin.setValue(1)
        right.addWidget(QLabel("Author")); right.addWidget(self.author_combo)
        right.addWidget(QLabel("Published Year")); right.addWidget(self.pubyear)
        right.addWidget(QLabel("Genre")); right.addWidget(self.genre_input)
        right.addWidget(QLabel("Copies")); right.addWidget(self.copies_spin)

        form_row.addLayout(left); form_row.addLayout(right)
        layout.addLayout(form_row)

        btn_row = QHBoxLayout()
        self.add_btn = QPushButton("Add")
        self.update_btn = QPushButton("Update")
        self.delete_btn = QPushButton("Delete")
        self.refresh_btn = QPushButton("Refresh")
        btn_row.addWidget(self.add_btn); btn_row.addWidget(self.update_btn)
        btn_row.addWidget(self.delete_btn); btn_row.addWidget(self.refresh_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        # search + table
        search_row = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search by title or ISBN...")
        self.search_input.textChanged.connect(self.filter_books)
        search_row.addWidget(self.search_input)
        layout.addLayout(search_row)

        self.table = QTableWidget(0,8)
        self.table.setHorizontalHeaderLabels(['ID','Title','Author','ISBN','Publisher','Year','Genre','Copies'])
        self.table.setColumnHidden(0, True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        layout.addWidget(self.table)

        self.setLayout(layout)

        self.add_btn.clicked.connect(self.add_book)
        self.update_btn.clicked.connect(self.update_book)
        self.delete_btn.clicked.connect(self.delete_book)
        self.refresh_btn.clicked.connect(self.reload_all)

        self.table.cellClicked.connect(self.on_row_selected)

    def run_query(self, q, params=None, fetch=False):
        return super().run_query(q, params, fetch)

    def load_authors(self):
        rows = self.run_query("SELECT id,name FROM author ORDER BY name", fetch=True) or []
        self.author_combo.clear()
        self.author_combo.addItem("--- None ---", None)
        for r in rows:
            self.author_combo.addItem(r[1], r[0])

    def add_book(self):
        title = self.title_input.text().strip()
        if not title:
            QMessageBox.warning(self, "Validation","Title required")
            return
        q = "INSERT INTO book (title, author_id, isbn, publisher, published_year, genre, copies_available) VALUES (%s,%s,%s,%s,%s,%s,%s)"
        self.run_query(q, (title, self.author_combo.currentData(), self.isbn_input.text().strip(),
                           self.publisher_input.text().strip(), self.pubyear.value(),
                           self.genre_input.text().strip(), self.copies_spin.value()))
        self.reload_all()
        self.clear_form()

    def load_books(self):
        q = """SELECT b.id,b.title,a.name,b.isbn,b.publisher,b.published_year,b.genre,b.copies_available
               FROM book b LEFT JOIN author a ON b.author_id=a.id ORDER BY b.id"""
        rows = self.run_query(q, fetch=True) or []
        self._books_cache = rows
        self.populate_table(rows)

    def populate_table(self, rows):
        self.table.setRowCount(0)
        for r in rows:
            row = self.table.rowCount()
            self.table.insertRow(row)
            for i, v in enumerate(r):
                self.table.setItem(row, i, QTableWidgetItem(str(v) if v is not None else ""))

    def filter_books(self, text):
        text = text.lower().strip()
        if not hasattr(self, '_books_cache'):
            return
        if not text:
            self.populate_table(self._books_cache)
            return
        filtered = [r for r in self._books_cache if text in (str(r[1]) + " " + str(r[3])).lower()]
        self.populate_table(filtered)

    def on_row_selected(self, row, col):
        if not self.table.item(row,0): return
        self.title_input.setText(self.table.item(row,1).text())
        # set author combo
        author_name = self.table.item(row,2).text()
        idx = self.author_combo.findText(author_name)
        if idx >= 0:
            self.author_combo.setCurrentIndex(idx)
        else:
            self.author_combo.setCurrentIndex(0)
        self.isbn_input.setText(self.table.item(row,3).text())
        self.publisher_input.setText(self.table.item(row,4).text())
        try:
            self.pubyear.setValue(int(self.table.item(row,5).text()) if self.table.item(row,5).text() else 0)
        except Exception:
            self.pubyear.setValue(0)
        self.genre_input.setText(self.table.item(row,6).text())
        try:
            self.copies_spin.setValue(int(self.table.item(row,7).text()))
        except Exception:
            self.copies_spin.setValue(1)

    def get_selected_id(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows: return None
        return int(self.table.item(rows[0].row(), 0).text())

    def update_book(self):
        sel = self.get_selected_id()
        if not sel:
            QMessageBox.warning(self, "Selection", "Select a book")
            return
        q = """UPDATE book SET title=%s, author_id=%s,isbn=%s,publisher=%s,published_year=%s,genre=%s,copies_available=%s WHERE id=%s"""
        self.run_query(q, (self.title_input.text().strip(), self.author_combo.currentData(),
                           self.isbn_input.text().strip(), self.publisher_input.text().strip(),
                           self.pubyear.value(), self.genre_input.text().strip(), self.copies_spin.value(), sel))
        self.reload_all()

    def delete_book(self):
        sel = self.get_selected_id()
        if not sel:
            QMessageBox.warning(self, "Selection", "Select a book")
            return
        r = QMessageBox.question(self, "Confirm", "Delete selected book?")
        if r != QMessageBox.Yes: return
        self.run_query("DELETE FROM book WHERE id=%s", (sel,))
        self.reload_all()

    def reload_all(self):
        self.load_authors()
        self.load_books()

    def clear_form(self):
        self.title_input.clear(); self.isbn_input.clear(); self.publisher_input.clear()
        self.pubyear.setValue(0); self.genre_input.clear(); self.copies_spin.setValue(1)
        self.author_combo.setCurrentIndex(0)

# ---------- Member Tab ----------
class MemberTab(BaseTab):
    def __init__(self):
        super().__init__()
        self.build_ui()
        self.load_members()

    def build_ui(self):
        layout = QVBoxLayout()
        header = QLabel("Members")
        header.setObjectName("sectionHeader")
        layout.addWidget(header)

        form = QHBoxLayout()
        left = QVBoxLayout()
        right = QVBoxLayout()

        self.name_input = QLineEdit(); self.email_input = QLineEdit(); self.phone_input = QLineEdit()
        left.addWidget(QLabel("Name")); left.addWidget(self.name_input)
        left.addWidget(QLabel("Email")); left.addWidget(self.email_input)
        left.addWidget(QLabel("Phone")); left.addWidget(self.phone_input)

        self.membership_input = QComboBox(); self.membership_input.addItems(['Standard','Premium','Student','Senior'])
        self.join_date = QDateEdit(); self.join_date.setCalendarPopup(True); self.join_date.setDate(QDate.currentDate())
        right.addWidget(QLabel("Membership")); right.addWidget(self.membership_input)
        right.addWidget(QLabel("Join Date")); right.addWidget(self.join_date)

        form.addLayout(left); form.addLayout(right)
        layout.addLayout(form)

        btn_row = QHBoxLayout()
        self.add_btn = QPushButton("Add"); self.update_btn = QPushButton("Update")
        self.delete_btn = QPushButton("Delete"); self.refresh_btn = QPushButton("Refresh")
        btn_row.addWidget(self.add_btn); btn_row.addWidget(self.update_btn)
        btn_row.addWidget(self.delete_btn); btn_row.addWidget(self.refresh_btn); btn_row.addStretch()
        layout.addLayout(btn_row)

        self.table = QTableWidget(0,6)
        self.table.setHorizontalHeaderLabels(['ID','Name','Email','Phone','Membership','Join Date'])
        self.table.setColumnHidden(0, True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        layout.addWidget(self.table)

        self.setLayout(layout)

        self.add_btn.clicked.connect(self.add_member); self.update_btn.clicked.connect(self.update_member)
        self.delete_btn.clicked.connect(self.delete_member); self.refresh_btn.clicked.connect(self.load_members)
        self.table.cellClicked.connect(self.on_row_selected)

    def add_member(self):
        if not self.name_input.text().strip():
            QMessageBox.warning(self, "Validation","Member name required"); return
        q = "INSERT INTO member (name,email,phone,membership_type,join_date) VALUES (%s,%s,%s,%s,%s)"
        self.run_query(q, (self.name_input.text().strip(), self.email_input.text().strip(),
                           self.phone_input.text().strip(), self.membership_input.currentText(),
                           self.join_date.date().toPyDate()))
        self.load_members(); self.clear_form()

    def load_members(self):
        rows = self.run_query("SELECT id,name,email,phone,membership_type,join_date FROM member ORDER BY id", fetch=True) or []
        self.table.setRowCount(0)
        for r in rows:
            row = self.table.rowCount(); self.table.insertRow(row)
            for i, v in enumerate(r):
                self.table.setItem(row, i, QTableWidgetItem(str(v) if v is not None else ""))

    def on_row_selected(self, row, col):
        if not self.table.item(row,0): return
        self.name_input.setText(self.table.item(row,1).text())
        self.email_input.setText(self.table.item(row,2).text())
        self.phone_input.setText(self.table.item(row,3).text())
        idx = self.membership_input.findText(self.table.item(row,4).text())
        if idx >= 0: self.membership_input.setCurrentIndex(idx)
        try:
            qdate = QDate.fromString(self.table.item(row,5).text(),'yyyy-MM-dd')
            if qdate.isValid(): self.join_date.setDate(qdate)
        except Exception:
            pass

    def get_selected_id(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows: return None
        return int(self.table.item(rows[0].row(),0).text())

    def update_member(self):
        sel = self.get_selected_id()
        if not sel: QMessageBox.warning(self, "Selection","Select a member"); return
        q = "UPDATE member SET name=%s,email=%s,phone=%s,membership_type=%s,join_date=%s WHERE id=%s"
        self.run_query(q, (self.name_input.text().strip(), self.email_input.text().strip(),
                           self.phone_input.text().strip(), self.membership_input.currentText(),
                           self.join_date.date().toPyDate(), sel))
        self.load_members()

    def delete_member(self):
        sel = self.get_selected_id()
        if not sel: QMessageBox.warning(self, "Selection","Select a member"); return
        r = QMessageBox.question(self,"Confirm","Delete selected member?"); 
        if r != QMessageBox.Yes: return
        self.run_query("DELETE FROM member WHERE id=%s",(sel,))
        self.load_members()

    def clear_form(self):
        self.name_input.clear(); self.email_input.clear(); self.phone_input.clear()
        self.membership_input.setCurrentIndex(0); self.join_date.setDate(QDate.currentDate())

# ---------- Bookclub Tab ----------
class BookclubTab(BaseTab):
    def __init__(self):
        super().__init__()
        self.build_ui()
        self.load_bookclubs()

    def build_ui(self):
        layout = QVBoxLayout()
        header = QLabel("Bookclubs")
        header.setObjectName("sectionHeader")
        layout.addWidget(header)

        form = QHBoxLayout()
        left = QVBoxLayout(); right = QVBoxLayout()
        self.name_input = QLineEdit(); self.meeting_input = QLineEdit(); self.desc_input = QTextEdit()
        left.addWidget(QLabel("Name")); left.addWidget(self.name_input)
        left.addWidget(QLabel("Meeting Day")); left.addWidget(self.meeting_input)
        right.addWidget(QLabel("Description")); right.addWidget(self.desc_input)
        form.addLayout(left); form.addLayout(right)
        layout.addLayout(form)

        btn_row = QHBoxLayout()
        self.add_btn = QPushButton("Add"); self.update_btn = QPushButton("Update")
        self.delete_btn = QPushButton("Delete"); self.refresh_btn = QPushButton("Refresh")
        btn_row.addWidget(self.add_btn); btn_row.addWidget(self.update_btn)
        btn_row.addWidget(self.delete_btn); btn_row.addWidget(self.refresh_btn); btn_row.addStretch()
        layout.addLayout(btn_row)

        self.table = QTableWidget(0,4)
        self.table.setHorizontalHeaderLabels(['ID','Name','Meeting Day','Description'])
        self.table.setColumnHidden(0, True)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        layout.addWidget(self.table)

        self.setLayout(layout)

        self.add_btn.clicked.connect(self.add_bookclub); self.update_btn.clicked.connect(self.update_bookclub)
        self.delete_btn.clicked.connect(self.delete_bookclub); self.refresh_btn.clicked.connect(self.load_bookclubs)
        self.table.cellClicked.connect(self.on_row_selected)

    def add_bookclub(self):
        name = self.name_input.text().strip()
        if not name: QMessageBox.warning(self,"Validation","Name required"); return
        self.run_query("INSERT INTO bookclub (name,description,meeting_day) VALUES (%s,%s,%s)",
                       (name, self.desc_input.toPlainText().strip(), self.meeting_input.text().strip()))
        self.load_bookclubs(); self.clear_form()

    def load_bookclubs(self):
        rows = self.run_query("SELECT id,name,meeting_day,description FROM bookclub ORDER BY id", fetch=True) or []
        self.table.setRowCount(0)
        for r in rows:
            row = self.table.rowCount(); self.table.insertRow(row)
            for i,v in enumerate(r):
                self.table.setItem(row,i,QTableWidgetItem(str(v) if v is not None else ""))

    def on_row_selected(self,row,col):
        if not self.table.item(row,0): return
        self.name_input.setText(self.table.item(row,1).text())
        self.meeting_input.setText(self.table.item(row,2).text())
        self.desc_input.setText(self.table.item(row,3).text())

    def get_selected_id(self):
        rows = self.table.selectionModel().selectedRows()
        if not rows: return None
        return int(self.table.item(rows[0].row(),0).text())

    def update_bookclub(self):
        sel = self.get_selected_id(); 
        if not sel: QMessageBox.warning(self,"Selection","Select a bookclub"); return
        self.run_query("UPDATE bookclub SET name=%s,description=%s,meeting_day=%s WHERE id=%s",
                       (self.name_input.text().strip(), self.desc_input.toPlainText().strip(), self.meeting_input.text().strip(), sel))
        self.load_bookclubs()

    def delete_bookclub(self):
        sel = self.get_selected_id()
        if not sel: QMessageBox.warning(self,"Selection","Select a bookclub"); return
        r = QMessageBox.question(self,"Confirm","Delete selected bookclub?"); 
        if r != QMessageBox.Yes: return
        self.run_query("DELETE FROM bookclub WHERE id=%s",(sel,))
        self.load_bookclubs()

    def clear_form(self):
        self.name_input.clear(); self.meeting_input.clear(); self.desc_input.clear()

# ---------- Loan Tab ----------
class LoanTab(BaseTab):
    def __init__(self, book_tab: BookTab, member_tab: MemberTab):
        super().__init__()
        self.book_tab = book_tab; self.member_tab = member_tab
        self.build_ui()
        self.load_books_members(); self.load_loans()

    def build_ui(self):
        layout = QVBoxLayout()
        header = QLabel("Loans")
        header.setObjectName("sectionHeader")
        layout.addWidget(header)

        form = QHBoxLayout()
        left = QVBoxLayout(); right = QVBoxLayout()
        self.book_combo = QComboBox(); self.member_combo = QComboBox()
        self.loan_date = QDateEdit(); self.loan_date.setCalendarPopup(True); self.loan_date.setDate(QDate.currentDate())
        self.due_days = QSpinBox(); self.due_days.setRange(1,365); self.due_days.setValue(14)
        self.status_combo = QComboBox(); self.status_combo.addItems(['On Loan','Returned','Overdue'])
        left.addWidget(QLabel("Book")); left.addWidget(self.book_combo); left.addWidget(QLabel("Member")); left.addWidget(self.member_combo)
        right.addWidget(QLabel("Loan Date")); right.addWidget(self.loan_date); right.addWidget(QLabel("Due in days")); right.addWidget(self.due_days)
        right.addWidget(QLabel("Status")); right.addWidget(self.status_combo)
        form.addLayout(left); form.addLayout(right)
        layout.addLayout(form)

        btn_row = QHBoxLayout()
        self.add_btn = QPushButton("Add Loan"); self.return_btn = QPushButton("Mark Returned")
        self.delete_btn = QPushButton("Delete Loan"); self.refresh_btn = QPushButton("Refresh")
        btn_row.addWidget(self.add_btn); btn_row.addWidget(self.return_btn); btn_row.addWidget(self.delete_btn); btn_row.addWidget(self.refresh_btn); btn_row.addStretch()
        layout.addLayout(btn_row)

        self.table = QTableWidget(0,7)
        self.table.setHorizontalHeaderLabels(['ID','Book','Member','Loan Date','Due Date','Return Date','Status'])
        self.table.setColumnHidden(0, True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setAlternatingRowColors(True)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        layout.addWidget(self.table)

        self.setLayout(layout)

        self.add_btn.clicked.connect(self.add_loan); self.return_btn.clicked.connect(self.mark_returned)
        self.delete_btn.clicked.connect(self.delete_loan); self.refresh_btn.clicked.connect(self.reload_all)
        self.table.cellClicked.connect(lambda r,c: None)

    def load_books_members(self):
        books = self.run_query("SELECT id,title,copies_available FROM book ORDER BY title", fetch=True) or []
        self.book_combo.clear(); self.book_combo.addItem("--- Select ---", None)
        for b in books:
            self.book_combo.addItem(f"{b[1]} (copies:{b[2]})", b[0])
        members = self.run_query("SELECT id,name FROM member ORDER BY name", fetch=True) or []
        self.member_combo.clear(); self.member_combo.addItem("--- Select ---", None)
        for m in members:
            self.member_combo.addItem(m[1], m[0])

    def add_loan(self):
        book_id = self.book_combo.currentData()
        member_id = self.member_combo.currentData()
        if not book_id or not member_id:
            QMessageBox.warning(self,"Validation","Select book and member"); return
        loan_date = self.loan_date.date().toPyDate()
        due_date = loan_date + timedelta(days=self.due_days.value())
        # check copies
        row = self.run_query("SELECT copies_available FROM book WHERE id=%s",(book_id,), fetch=True)
        copies = row[0][0] if row else 0
        if copies < 1:
            QMessageBox.warning(self,"Unavailable","No copies available"); return
        self.run_query("INSERT INTO loan (book_id,member_id,loan_date,due_date,status) VALUES (%s,%s,%s,%s,%s)",
                       (book_id, member_id, loan_date, due_date, self.status_combo.currentText()))
        self.run_query("UPDATE book SET copies_available = copies_available - 1 WHERE id=%s",(book_id,))
        self.reload_all()

    def load_loans(self):
        rows = self.run_query(
            """SELECT l.id,b.title,m.name,l.loan_date,l.due_date,l.return_date,l.status
               FROM loan l LEFT JOIN book b ON l.book_id=b.id LEFT JOIN member m ON l.member_id=m.id ORDER BY l.id""",
            fetch=True) or []
        self.table.setRowCount(0)
        for r in rows:
            row = self.table.rowCount(); self.table.insertRow(row)
            for i,v in enumerate(r): self.table.setItem(row,i,QTableWidgetItem(str(v) if v is not None else ""))

    def get_selected_id(self):
        rows = self.table.selectionModel().selectedRows(); 
        if not rows: return None
        return int(self.table.item(rows[0].row(),0).text())

    def mark_returned(self):
        sel = self.get_selected_id()
        if not sel: QMessageBox.warning(self,"Selection","Select a loan"); return
        try:
            b = self.run_query("SELECT book_id FROM loan WHERE id=%s",(sel,), fetch=True)
            book_id = b[0][0] if b else None
            self.run_query("UPDATE loan SET return_date=%s,status=%s WHERE id=%s",(date.today(),'Returned',sel))
            if book_id:
                self.run_query("UPDATE book SET copies_available = copies_available + 1 WHERE id=%s",(book_id,))
        except Exception as e:
            QMessageBox.critical(self,"Error", f"Could not mark returned: {e}")
        self.reload_all()

    def delete_loan(self):
        sel = self.get_selected_id(); 
        if not sel: QMessageBox.warning(self,"Selection","Select a loan"); return
        r = QMessageBox.question(self,"Confirm","Delete selected loan? (copies not auto-restored)")
        if r != QMessageBox.Yes: return
        self.run_query("DELETE FROM loan WHERE id=%s",(sel,))
        self.reload_all()

    def reload_all(self):
        self.load_books_members(); self.load_loans()

# ---------- Dashboard ----------
class DashboardTab(QWidget):
    def __init__(self):
        super().__init__()
        self.build_ui()

    def build_ui(self):
        layout = QVBoxLayout()
        header = QLabel("Dashboard")
        header.setObjectName("sectionHeader")
        layout.addWidget(header)

        # simple cards row
        cards_row = QHBoxLayout()
        self.cards = {}
        for title in ["Total Books","Authors","Members","Active Loans","Overdue Loans","Out of Stock"]:
            card = QFrame()
            card.setObjectName("metricCard")
            v = QVBoxLayout()
            lbl_title = QLabel(title)
            lbl_title.setObjectName("cardTitle")
            lbl_value = QLabel("0")
            lbl_value.setObjectName("cardValue")
            v.addWidget(lbl_title); v.addWidget(lbl_value); v.addStretch()
            card.setLayout(v)
            cards_row.addWidget(card)
            self.cards[title] = lbl_value
        layout.addLayout(cards_row)

        refresh_btn = QPushButton("Refresh")
        refresh_btn.clicked.connect(self.refresh)
        layout.addWidget(refresh_btn, alignment=Qt.AlignRight)
        layout.addStretch()
        self.setLayout(layout)

    def refresh(self):
        # connect quickly and fetch metrics
        conn = get_connection()
        cur = conn.cursor()
        try:
            cur.execute("SELECT COUNT(*) FROM book"); self.cards["Total Books"].setText(str(cur.fetchone()[0]))
            cur.execute("SELECT COUNT(*) FROM author"); self.cards["Authors"].setText(str(cur.fetchone()[0]))
            cur.execute("SELECT COUNT(*) FROM member"); self.cards["Members"].setText(str(cur.fetchone()[0]))
            cur.execute("SELECT COUNT(*) FROM loan WHERE status='On Loan'"); self.cards["Active Loans"].setText(str(cur.fetchone()[0]))
            cur.execute("SELECT COUNT(*) FROM loan WHERE status='Overdue'"); self.cards["Overdue Loans"].setText(str(cur.fetchone()[0]))
            cur.execute("SELECT COUNT(*) FROM book WHERE copies_available=0"); self.cards["Out of Stock"].setText(str(cur.fetchone()[0]))
        except Exception as e:
            print("Dashboard error:", e)
        finally:
            cur.close(); conn.close()

# ---------- Login Dialog (fixed hashing) ----------
class LoginDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Login - Smart Library")
        self.resize(360,140)
        layout = QVBoxLayout()
        form = QFormLayout()
        self.username_input = QLineEdit(); self.password_input = QLineEdit(); self.password_input.setEchoMode(QLineEdit.Password)
        form.addRow("Username:", self.username_input); form.addRow("Password:", self.password_input)
        layout.addLayout(form)
        btn_row = QHBoxLayout()
        self.login_btn = QPushButton("Login"); self.cancel_btn = QPushButton("Cancel")
        btn_row.addWidget(self.login_btn); btn_row.addWidget(self.cancel_btn)
        layout.addLayout(btn_row)
        self.setLayout(layout)
        self.login_btn.clicked.connect(self.attempt_login); self.cancel_btn.clicked.connect(self.reject)
        self.authenticated = False; self.user = None

    def attempt_login(self):
        u = self.username_input.text().strip()
        p = self.password_input.text()
        if not u or not p:
            QMessageBox.warning(self,"Validation","Enter username and password"); return
        hashed = hash_password(p)
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT id,username,full_name,role FROM users WHERE username=%s AND password_hash=%s",(u,hashed))
        row = cur.fetchone()
        cur.close(); conn.close()
        if row:
            self.authenticated = True
            self.user = {'id':row[0],'username':row[1],'full_name':row[2],'role':row[3]}
            self.accept()
        else:
            QMessageBox.warning(self,"Login Failed","Invalid credentials")

# ---------- Main Window with Sidebar ----------
class MainWindow(QMainWindow):
    def __init__(self, current_user=None):
        super().__init__()
        self.current_user = current_user
        self.setWindowTitle("Smart Library — Dark Modern")
        self.resize(1100,700)
        self.build_ui()
        # initialize dashboard stats
        self.dashboard_tab.refresh()

    def build_ui(self):
        central = QWidget()
        h = QHBoxLayout()
        central.setLayout(h)
        self.setCentralWidget(central)

        # sidebar
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(220)
        side_layout = QVBoxLayout()
        sidebar.setLayout(side_layout)

        title = QLabel("Smart Library")
        title.setObjectName("appTitle")
        side_layout.addWidget(title, alignment=Qt.AlignHCenter)
        user_lbl = QLabel(f"User: {self.current_user['username'] if self.current_user else 'Unknown'}")
        user_lbl.setObjectName("userLabel")
        side_layout.addWidget(user_lbl, alignment=Qt.AlignHCenter)

        side_layout.addSpacing(10)
        self.menu = QListWidget()
        self.menu.setObjectName("menuList")
        for name in ["Dashboard","Books","Authors","Members","Bookclubs","Loans"]:
            it = QListWidgetItem(name)
            it.setSizeHint(QSize(200,40))
            self.menu.addItem(it)
        self.menu.setCurrentRow(0)
        side_layout.addWidget(self.menu)

        side_layout.addStretch()
        logout_btn = QPushButton("Logout")
        logout_btn.clicked.connect(self.logout)
        side_layout.addWidget(logout_btn)

        # content area (stack)
        self.stack = QStackedWidget()
        # instantiate tabs
        self.dashboard_tab = DashboardTab()
        self.author_tab = AuthorTab()
        self.book_tab = BookTab(self.author_tab)
        self.member_tab = MemberTab()
        self.bookclub_tab = BookclubTab()
        self.loan_tab = LoanTab(self.book_tab, self.member_tab)

        self.stack.addWidget(self.dashboard_tab)
        self.stack.addWidget(self.book_tab)
        self.stack.addWidget(self.author_tab)
        self.stack.addWidget(self.member_tab)
        self.stack.addWidget(self.bookclub_tab)
        self.stack.addWidget(self.loan_tab)

        # wire menu switching
        self.menu.currentRowChanged.connect(self.stack.setCurrentIndex)
        # refresh connections between components
        self.author_tab.refresh_btn.clicked.connect(self.book_tab.load_authors)
        self.book_tab.refresh_btn.clicked.connect(self.loan_tab.load_books_members)
        self.member_tab.refresh_btn.clicked.connect(self.loan_tab.load_books_members)
        # top-level layout
        h.addWidget(sidebar)
        h.addWidget(self.stack, stretch=1)

        # apply stylesheet
        self.apply_styles()

    def logout(self):
        r = QMessageBox.question(self,"Logout","Are you sure you want to logout?")
        if r != QMessageBox.Yes: return
        self.close()
        main()  # restart login

    def apply_styles(self):
        # Dark cyan theme
        self.setStyleSheet("""
            QWidget { background: #0f1115; color: #dbe9ee; font-family: Arial; font-size: 13px; }
            #sidebar { background: #0b0d10; border-right: 1px solid #182026; }
            #appTitle { font-size: 18px; font-weight: bold; color: #9be7ff; margin-top: 10px; }
            #userLabel { color: #9aa6af; font-size: 12px; margin-bottom: 8px; }
            #menuList { background: transparent; border: none; color: #cfeff8; }
            #menuList::item { padding: 10px; }
            #menuList::item:selected { background: #08232a; color: #9be7ff; border-left: 4px solid #00e5ff; }
            QPushButton { background: #062028; border: 1px solid #0f5060; padding: 8px 12px; border-radius: 8px; color: #dff9ff; }
            QPushButton:hover { background: #09424a; }
            #sectionHeader { font-size: 18px; font-weight: bold; margin: 8px 0; color: #bfefff; }
            QLineEdit, QSpinBox, QComboBox, QTextEdit, QDateEdit { background: #081217; border: 1px solid #16353b; padding: 6px; border-radius: 6px; color: #e0f7ff; }
            QTableWidget { background: #071015; border: 1px solid #12343a; border-radius: 10px; }
            QTableWidget::item:selected { background: #073a41; color: #e8ffff; }
            QHeaderView::section { background: #051014; color: #9be7ff; padding: 6px; border: none; }
            #metricCard { background: #071218; border: 1px solid #163c42; border-radius: 12px; padding: 14px; min-width: 140px; }
            #cardTitle { color: #9be7ff; font-weight: bold; }
            #cardValue { font-size: 20px; font-weight: bold; color: #cfefff; }
            QTableWidget { alternate-background-color: #071418; }
        """)

# ---------- App Entrypoint ----------
def main():
    app = QApplication(sys.argv)
    create_tables()  # ensure tables and admin created

    login = LoginDialog()
    if login.exec_() == QDialog.Accepted and login.authenticated:
        w = MainWindow(current_user=login.user)
        w.show()
        sys.exit(app.exec_())
    else:
        sys.exit(0)

if __name__ == "__main__":
    main()
