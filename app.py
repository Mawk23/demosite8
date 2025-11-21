from flask import Flask, g, render_template, request, redirect, url_for, flash
import sqlite3
import re
from typing import Dict, Tuple

DATABASE = 'users.db'

app = Flask(__name__)
app.config['SECRET_KEY'] = 'change-me-to-a-random-secret'  # Replace in production


def get_db():
    """Return a SQLite connection for the current request (cached on `g`)."""
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db


def init_db() -> None:
    """Create the `users` table if it doesn't exist."""
    with app.app_context():
        db = get_db()
        db.execute(
            '''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL UNIQUE,
                bio TEXT
            )
            '''
        )
        db.commit()


@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()


def validate_user_data(username: str, email: str, bio: str) -> Tuple[bool, Dict[str, str]]:
    """
    Validate user input for registration / profile update.

    Returns (is_valid, errors) where `errors` maps field -> error message.
    """
    errors: Dict[str, str] = {}

    if not username or not username.strip():
        errors['username'] = 'Username is required.'
    else:
        if not re.fullmatch(r'[A-Za-z0-9_\-]{3,30}', username):
            errors['username'] = 'Username must be 3-30 chars and contain only letters, numbers, - or _.'

    if not email or not email.strip():
        errors['email'] = 'Email is required.'
    else:
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            errors['email'] = 'Invalid email address.'

    if bio and len(bio) > 1000:
        errors['bio'] = 'Bio must be 1000 characters or fewer.'

    return (len(errors) == 0, errors)


@app.route('/')
def index():
    """Show a list of registered users with links to their profiles."""
    db = get_db()
    users = db.execute('SELECT id, username FROM users ORDER BY username').fetchall()
    return render_template('index.html', users=users)


@app.route('/register', methods=['GET', 'POST'])
def register():
    """Register a new user. Validates input and stores user in the database."""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        bio = request.form.get('bio', '').strip()

        valid, errors = validate_user_data(username, email, bio)
        if not valid:
            for field, msg in errors.items():
                flash(f'{field}: {msg}', 'error')
            return render_template('register.html', username=username, email=email, bio=bio)

        db = get_db()
        try:
            cur = db.execute('INSERT INTO users (username, email, bio) VALUES (?, ?, ?)', (username, email, bio))
            db.commit()
            user_id = cur.lastrowid
            flash('Registration successful!', 'success')
            return redirect(url_for('profile', user_id=user_id))
        except sqlite3.IntegrityError as e:
            # Handle unique constraints on username/email
            msg = str(e).lower()
            if 'username' in msg:
                flash('Username already taken.', 'error')
            elif 'email' in msg:
                flash('Email already registered.', 'error')
            else:
                flash('Database error: could not register user.', 'error')
            return render_template('register.html', username=username, email=email, bio=bio)

    # GET
    return render_template('register.html')


@app.route('/profile/<int:user_id>')
def profile(user_id: int):
    """Display a user's profile by id."""
    db = get_db()
    user = db.execute('SELECT id, username, email, bio FROM users WHERE id = ?', (user_id,)).fetchone()
    if user is None:
        flash('User not found.', 'error')
        return redirect(url_for('index'))
    return render_template('profile.html', user=user)


@app.route('/profile/<int:user_id>/edit', methods=['GET', 'POST'])
def edit_profile(user_id: int):
    """Edit an existing user's profile. Username and email uniqueness enforced."""
    db = get_db()
    user = db.execute('SELECT id, username, email, bio FROM users WHERE id = ?', (user_id,)).fetchone()
    if user is None:
        flash('User not found.', 'error')
        return redirect(url_for('index'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        bio = request.form.get('bio', '').strip()

        valid, errors = validate_user_data(username, email, bio)
        if not valid:
            for field, msg in errors.items():
                flash(f'{field}: {msg}', 'error')
            return render_template('edit_profile.html', user=user)

        try:
            db.execute('UPDATE users SET username = ?, email = ?, bio = ? WHERE id = ?', (username, email, bio, user_id))
            db.commit()
            flash('Profile updated.', 'success')
            return redirect(url_for('profile', user_id=user_id))
        except sqlite3.IntegrityError as e:
            msg = str(e).lower()
            if 'username' in msg:
                flash('Username already taken.', 'error')
            elif 'email' in msg:
                flash('Email already registered.', 'error')
            else:
                flash('Database error: could not update profile.', 'error')
            return render_template('edit_profile.html', user=user)

    # GET
    return render_template('edit_profile.html', user=user)


if __name__ == '__main__':
    init_db()
    app.run(debug=True)
