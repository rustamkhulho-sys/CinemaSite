from flask import Flask, render_template, request, redirect, url_for, flash, session
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'super_secret_key_for_student_project'

def get_db():
    conn = sqlite3.connect('cinema.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        # Пользователи
        conn.execute('''CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            is_admin BOOLEAN DEFAULT 0
        )''')
        
        # Фильмы
        conn.execute('''CREATE TABLE IF NOT EXISTS movies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            poster TEXT,
            price INTEGER
        )''')

        # Сеансы
        conn.execute('''CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            movie_id INTEGER,
            time TEXT,
            FOREIGN KEY(movie_id) REFERENCES movies(id)
        )''')
        
        # Билеты
        conn.execute('''CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            session_id INTEGER,
            seat_row INTEGER,
            seat_col INTEGER,
            purchase_date TEXT,
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(session_id) REFERENCES sessions(id)
        )''')

        # Создаем скрытого админа при первом запуске
        cursor = conn.execute('SELECT COUNT(*) FROM users')
        if cursor.fetchone()[0] == 0:
            hashed_pw = generate_password_hash('admin123')
            conn.execute('INSERT INTO users (username, password, is_admin) VALUES (?, ?, ?)', ('admin', hashed_pw, 1))

        # Тестовые данные (12 фильмов) - БЕЗ КАРТИНОК
        cursor = conn.execute('SELECT COUNT(*) FROM movies')
        if cursor.fetchone()[0] == 0:
            movies = [
                ('Дюна: Часть вторая', 'Пол Атрейдес объединяется с фременами, чтобы отомстить заговорщикам.', '', 500),
                ('Оппенгеймер', 'История создания атомной бомбы и моральные терзания ученого.', '', 450),
                ('Барби', 'Барби и Кен отправляются в путешествие в реальный мир.', '', 400),
                ('Аватар: Путь воды', 'Джейк Салли и Нейтири создают семью и сталкиваются с новой угрозой.', '', 550),
                ('Интерстеллар', 'Путешествие сквозь червоточину ради спасения человечества.', '', 400),
                ('Бэтмен', 'Тёмный рыцарь расследует серию жестоких убийств в Готэме.', '', 450),
                ('Джон Уик 4', 'Легендарный киллер ищет способ одолеть Правление Клана.', '', 500),
                ('Начало', 'Вор, крадущий секреты из снов, получает задание внедрить идею.', '', 350),
                ('Матрица', 'Хакер узнает, что мир — это симуляция, и вступает в борьбу.', '', 400),
                ('Человек-паук: Нет пути домой', 'Питер Паркер просит доктора Стрэнджа стереть память людям.', '', 480),
                ('Властелин колец: Братство Кольца', 'Хоббит Фродо отправляется в опасный поход с Кольцом.', '', 450),
                ('Шрек', 'Огр Шрек и говорящий осёл спасают принцессу Фиону.', '', 300)
            ]
            conn.executemany('INSERT INTO movies (title, description, poster, price) VALUES (?, ?, ?, ?)', movies)
            
            sessions = [
                (1, '10:00'), (1, '15:30'), (1, '21:00'), (2, '12:00'), (2, '18:00'), (2, '21:30'),
                (3, '11:00'), (3, '16:00'), (3, '20:00'), (4, '10:30'), (4, '14:00'), (4, '19:00'),
                (5, '13:00'), (5, '21:30'), (6, '11:30'), (6, '17:00'), (6, '22:00'),
                (7, '12:30'), (7, '18:30'), (7, '23:00'), (8, '09:00'), (8, '15:00'), (8, '20:30'),
                (9, '14:30'), (9, '19:30'), (10, '10:00'), (10, '16:30'), (10, '21:00'),
                (11, '11:00'), (11, '17:30'), (12, '12:00'), (12, '15:00'), (12, '18:00')
            ]
            conn.executemany('INSERT INTO sessions (movie_id, time) VALUES (?, ?)', sessions)

@app.route('/')
def index():
    db = get_db()
    movies = db.execute('SELECT * FROM movies').fetchall()
    return render_template('index.html', movies=movies)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        hashed_pw = generate_password_hash(password)
        db = get_db()
        try:
            db.execute('INSERT INTO users (username, password) VALUES (?, ?)', (username, hashed_pw))
            db.commit()
            flash('Регистрация успешна! Войдите.', 'success')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Это имя уже занято!', 'danger')
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        db = get_db()
        user = db.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['is_admin'] = user['is_admin']
            return redirect(url_for('index'))
        else:
            flash('Неверное имя или пароль', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/movie/<int:movie_id>')
def movie(movie_id):
    db = get_db()
    movie = db.execute('SELECT * FROM movies WHERE id = ?', (movie_id,)).fetchone()
    if not movie:
        return "Фильм не найден", 404
    movie_sessions = db.execute('SELECT * FROM sessions WHERE movie_id = ?', (movie_id,)).fetchall()
    return render_template('movie.html', movie=movie, sessions=movie_sessions)

@app.route('/session/<int:session_id>', methods=['GET', 'POST'])
def session_view(session_id):
    if 'user_id' not in session:
        flash('Для покупки билета нужно войти в систему!', 'warning')
        return redirect(url_for('login'))

    db = get_db()
    sess = db.execute('SELECT s.*, m.title, m.poster, m.price FROM sessions s JOIN movies m ON s.movie_id = m.id WHERE s.id = ?', (session_id,)).fetchone()
    
    if not sess:
        return "Сеанс не найден", 404

    if request.method == 'POST':
        seats = request.form.getlist('seat')
        if not seats:
            flash('Вы не выбрали ни одного места!', 'warning')
            return redirect(url_for('session_view', session_id=session_id))

        for seat in seats:
            row, col = seat.split('-')
            db.execute('INSERT INTO tickets (user_id, session_id, seat_row, seat_col, purchase_date) VALUES (?, ?, ?, ?, ?)',
                       (session['user_id'], session_id, int(row), int(col), datetime.now().strftime("%d.%m.%Y %H:%M")))
        db.commit()
        flash(f'Вы успешно купили {len(seats)} билет(ов)!', 'success')
        return redirect(url_for('profile'))

    occupied = db.execute('SELECT seat_row, seat_col FROM tickets WHERE session_id = ?', (session_id,)).fetchall()
    occupied_set = set((r['seat_row'], r['seat_col']) for r in occupied)

    return render_template('session.html', sess=sess, occupied=occupied_set)

@app.route('/profile')
def profile():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    db = get_db()
    tickets = db.execute('''
        SELECT t.id, t.seat_row, t.seat_col, t.purchase_date, m.title, m.poster, s.time 
        FROM tickets t 
        JOIN sessions s ON t.session_id = s.id 
        JOIN movies m ON s.movie_id = m.id 
        WHERE t.user_id = ?
    ''', (session['user_id'],)).fetchall()
    return render_template('profile.html', tickets=tickets)

@app.route('/delete_ticket/<int:ticket_id>')
def delete_ticket(ticket_id):
    if 'user_id' not in session:
        return redirect(url_for('login'))
    db = get_db()
    db.execute('DELETE FROM tickets WHERE id = ? AND user_id = ?', (ticket_id, session['user_id']))
    db.commit()
    flash('Билет успешно возвращен!', 'success')
    return redirect(url_for('profile'))

# ================= АДМИНКА =================
@app.route('/admin')
def admin():
    if not session.get('is_admin'):
        flash('Доступ запрещен. Вы не администратор.', 'danger')
        return redirect(url_for('index'))
    
    db = get_db()
    movies = db.execute('SELECT * FROM movies').fetchall()
    all_tickets = db.execute('''
        SELECT t.*, u.username, m.title, s.time 
        FROM tickets t
        JOIN users u ON t.user_id = u.id
        JOIN sessions s ON t.session_id = s.id
        JOIN movies m ON s.movie_id = m.id
        ORDER BY t.purchase_date DESC
    ''').fetchall()
    
    return render_template('admin.html', movies=movies, tickets=all_tickets)

@app.route('/admin/add_movie', methods=['POST'])
def add_movie():
    if not session.get('is_admin'):
        return redirect(url_for('index'))
    
    title = request.form['title']
    description = request.form['description']
    poster = request.form['poster']
    price = request.form['price']
    
    db = get_db()
    db.execute('INSERT INTO movies (title, description, poster, price) VALUES (?, ?, ?, ?)', 
               (title, description, poster, price))
    db.commit()
    flash('Фильм успешно добавлен!', 'success')
    return redirect(url_for('admin'))

@app.route('/admin/delete_movie/<int:movie_id>')
def delete_movie(movie_id):
    if not session.get('is_admin'):
        return redirect(url_for('index'))
    
    db = get_db()
    db.execute('DELETE FROM tickets WHERE session_id IN (SELECT id FROM sessions WHERE movie_id = ?)', (movie_id,))
    db.execute('DELETE FROM sessions WHERE movie_id = ?', (movie_id,))
    db.execute('DELETE FROM movies WHERE id = ?', (movie_id,))
    db.commit()
    flash('Фильм и все его сеансы удалены!', 'warning')
    return redirect(url_for('admin'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)