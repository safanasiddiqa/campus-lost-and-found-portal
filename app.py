import os
import uuid
from werkzeug.utils import secure_filename
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3

app = Flask(__name__)
UPLOAD_FOLDER = os.path.join(app.root_path, 'static', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret-key-change-this")

# Check whether the user is logged in
def login_required(route_function):
    @wraps(route_function)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to continue.')
            return redirect(url_for('login'))

        return route_function(*args, **kwargs)

    return wrapper


# Connect to SQLite database
def get_db_connection():
    conn = sqlite3.connect('lost_found.db')
    conn.row_factory = sqlite3.Row
    return conn

# Create database table


def create_table():
    conn = get_db_connection()

    # Create items table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_name TEXT NOT NULL,
            category TEXT NOT NULL,
            item_type TEXT NOT NULL,
            description TEXT,
            location TEXT NOT NULL,
            date TEXT NOT NULL,
            contact TEXT NOT NULL,
            status TEXT DEFAULT 'Active'
        )
    ''')

    # Create users table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    ''')

    # Add user_id column to existing items table
    columns = conn.execute(
        "PRAGMA table_info(items)"
    ).fetchall()

    if 'user_id' not in [column['name'] for column in columns]:
        conn.execute(
            "ALTER TABLE items ADD COLUMN user_id INTEGER"
        )
    if 'image_path' not in [column['name'] for column in columns]:
        conn.execute("ALTER TABLE items ADD COLUMN image_path TEXT")
    conn.execute(
        "UPDATE items SET user_id = ? WHERE user_id IS NULL",
        (1,)
    )

    conn.commit()
    conn.close()



# Home page
def allowed_file(filename):
    return (
        '.' in filename and
        filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
    )
@app.route('/')
def home():
    search = request.args.get('search', '')
    item_type = request.args.get('item_type', '')
    category = request.args.get('category', '')

    conn = get_db_connection()

    query = "SELECT * FROM items WHERE 1=1"
    params = []

    if search:
        query += " AND item_name LIKE ?"
        params.append('%' + search + '%')

    if item_type:
        query += " AND item_type = ?"
        params.append(item_type)

    if category:
        query += " AND category = ?"
        params.append(category)

    query += " ORDER BY id DESC"

    items = conn.execute(query, params).fetchall()
    total_items = conn.execute(
    "SELECT COUNT(*) FROM items"
    ).fetchone()[0]

    lost_items = conn.execute(
    "SELECT COUNT(*) FROM items WHERE item_type = 'Lost'"
    ).fetchone()[0]

    found_items = conn.execute(
    "SELECT COUNT(*) FROM items WHERE item_type = 'Found'"
    ).fetchone()[0]

    resolved_items = conn.execute(
    "SELECT COUNT(*) FROM items WHERE status = 'Resolved'"
    ).fetchone()[0]
    conn.close()

    return render_template(
    'index.html',
    items=items,
    total_items=total_items,
    lost_items=lost_items,
    found_items=found_items,
    resolved_items=resolved_items
)


# Report an item
@app.route('/report', methods=['GET', 'POST'])
@login_required
def report():
    if request.method == 'POST':
        item_name = request.form['item_name']
        category = request.form['category']
        item_type = request.form['item_type']
        description = request.form['description']
        location = request.form['location']
        date = request.form['date']
        contact = request.form['contact']
        image = request.files.get('image')
        image_path = None
        if image and image.filename:
          if not allowed_file(image.filename):
            flash('Only PNG, JPG, JPEG, GIF and WEBP images are allowed.')
            return redirect(url_for('report'))

          filename = secure_filename(image.filename)
          unique_filename = str(uuid.uuid4()) + '_' + filename

          image.save(os.path.join(app.config['UPLOAD_FOLDER'], unique_filename))
          image_path = unique_filename

        conn = get_db_connection()
        conn.execute('''
            INSERT INTO items
            (item_name, category, item_type, description,
            location, date, contact, user_id, image_path)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (item_name,category,item_type,description,location,date,contact,session['user_id'],image_path))

        conn.commit()
        conn.close()

        return redirect(url_for('home'))

    return render_template('report.html')


# User Registration
@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']

        conn = get_db_connection()

        existing_user = conn.execute(
            'SELECT * FROM users WHERE email = ?',
            (email,)
        ).fetchone()

        if existing_user:
            conn.close()
            flash('Email already registered. Please login.')
            return redirect(url_for('register'))

        hashed_password = generate_password_hash(password)

        conn.execute(
            'INSERT INTO users (name, email, password) VALUES (?, ?, ?)',
            (name, email, hashed_password)
        )

        conn.commit()
        conn.close()

        flash('Registration successful! Please login.')
        return redirect(url_for('login'))

    return render_template('register.html')

# User Login
@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        conn = get_db_connection()

        user = conn.execute(
            'SELECT * FROM users WHERE email = ?',
            (email,)
        ).fetchone()

        conn.close()

        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['user_name'] = user['name']

            flash('Login successful!')
            return redirect(url_for('home'))

        flash('Invalid email or password.')

    return render_template('login.html')

# User Logout
@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully.')
    return redirect(url_for('login'))

# Delete an item
@app.route('/delete/<int:item_id>')
@login_required
def delete(item_id):
    conn = get_db_connection()

    conn.execute(
        "DELETE FROM items WHERE id = ? AND user_id = ?",
        (item_id, session['user_id'])
    )

    conn.commit()
    conn.close()

    flash('Item deleted successfully!')
    return redirect(url_for('home'))


# Edit an item
@app.route('/edit/<int:item_id>', methods=['GET', 'POST'])
@login_required
def edit(item_id):
    conn = get_db_connection()

    item = conn.execute(
        "SELECT * FROM items WHERE id = ? AND user_id = ?",
        (item_id, session['user_id'])
    ).fetchone()

    if item is None:
        conn.close()
        flash('You cannot edit this item.')
        return redirect(url_for('home'))

    if request.method == 'POST':
        conn.execute('''
            UPDATE items
            SET item_name = ?, category = ?, item_type = ?,
                description = ?, location = ?, date = ?, contact = ?
            WHERE id = ? AND user_id = ?
        ''', (
            request.form['item_name'],
            request.form['category'],
            request.form['item_type'],
            request.form['description'],
            request.form['location'],
            request.form['date'],
            request.form['contact'],
            item_id,
            session['user_id']
        ))

        conn.commit()
        conn.close()

        flash('Item updated successfully!')
        return redirect(url_for('home'))

    conn.close()
    return render_template('edit.html', item=item)


# Mark item as resolved
@app.route('/resolve/<int:item_id>')
@login_required
def resolve(item_id):
    conn = get_db_connection()

    conn.execute(
        """UPDATE items
           SET status = 'Resolved'
           WHERE id = ? AND user_id = ?""",
        (item_id, session['user_id'])
    )

    conn.commit()
    conn.close()

    return redirect(url_for('home'))


if __name__ == '__main__':
    create_table()
    app.run(debug=True)
