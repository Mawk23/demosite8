from flask import Flask, g, render_template, request, redirect, url_for, flash, session
import sqlite3
from typing import Dict, Tuple
from werkzeug.security import generate_password_hash, check_password_hash
from forms import RegistrationForm, EditProfileForm, LoginForm

# --- Configuration ---
DATABASE = 'users.db'

def create_app(test_config: Dict = None):
    """Application factory: create and configure the Flask app instance.

    Using an application factory is a recommended Flask best practice: it makes the
    app easier to configure for testing, development, and production.
    """
    app = Flask(__name__)
    # IMPORTANT: replace this for production with a secure random value
    app.config['SECRET_KEY'] = 'change-me-to-a-random-secret'
    # Use Flask-WTF CSRF protection; can be disabled in tests via config override
    app.config.setdefault('WTF_CSRF_ENABLED', True)

    # Allow overriding configuration for tests
    if test_config:
        app.config.update(test_config)

    # Register routes on the app instance
    register_routes(app)

    # Initialize the database file if needed
    with app.app_context():
        init_db(app)

    return app


# Note: the app instance is created at module import time after routes are defined.
# We create the app at the end of this file to ensure `register_routes` exists.


def get_db(app: Flask = None):
    """Return a SQLite connection for the current request (cached on `g`).

    The connection is stored on `flask.g` so it is reused during a request and
    closed at the end of the request lifecycle.
    """
    # get current app if not provided
    from flask import current_app
    app = app or current_app
    # Use flask.g to cache the DB connection for the request lifecycle.
    db = getattr(g, '_database', None)
    if db is None:
        db = sqlite3.connect(app.config.get('DATABASE', DATABASE))
        db.row_factory = sqlite3.Row
        g._database = db
    return db


def init_db(app: Flask):
    """Create the `users` table if it doesn't exist. Idempotent.

    This is safe to run on startup and during tests to ensure the schema exists.
    """
    db = get_db(app)
    db.execute(
        '''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL UNIQUE,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            bio TEXT
        )
        '''
    )
    db.commit()


def close_connection(exception):
    """Close the SQLite connection at the end of the request, if it exists."""
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()


def register_routes(app: Flask):
    """Attach view functions (routes) to the provided Flask app.

    Encapsulating route registration makes the app factory clearer and keeps
    routing logic together for maintainability.
    """

    @app.route('/')
    def index():
        """Show a list of registered users with links to their profiles."""
        db = get_db()
        users = db.execute('SELECT id, username FROM users ORDER BY username').fetchall()
        return render_template('index.html', users=users)


    @app.route('/register', methods=['GET', 'POST'])
    def register():
        """Register a new user using `RegistrationForm` (Flask-WTF).

        The form handles validation of required fields and email format.
        On successful validation the user is inserted into the database.
        """
        form = RegistrationForm()
        if form.validate_on_submit():
            username = form.username.data.strip()
            email = form.email.data.strip()
            bio = (form.bio.data or '').strip()
            password = form.password.data

            # Hash the password before storing it
            password_hash = generate_password_hash(password)

            db = get_db()
            try:
                # Insert the new user; unique constraints may raise IntegrityError
                cur = db.execute('INSERT INTO users (username, email, password_hash, bio) VALUES (?, ?, ?, ?)', (username, email, password_hash, bio))
                db.commit()
                user_id = cur.lastrowid
                # Log the user in by storing their id in the session
                session['user_id'] = user_id
                session['username'] = username
                flash('Registration successful!', 'success')
                return redirect(url_for('profile', user_id=user_id))
            except sqlite3.IntegrityError as e:
                # Unique constraint failed for username or email
                msg = str(e).lower()
                if 'username' in msg:
                    flash('Username already taken.', 'error')
                elif 'email' in msg:
                    flash('Email already registered.', 'error')
                else:
                    flash('Database error: could not register user.', 'error')

        # Render form (either GET or validation failure)
        return render_template('register.html', form=form)


    @app.route('/profile/<int:user_id>')
    def profile(user_id: int):
        """Display a user's profile by id."""
        db = get_db()
        user = db.execute('SELECT id, username, email, bio FROM users WHERE id = ?', (user_id,)).fetchone()
        if user is None:
            flash('User not found.', 'error')
            return redirect(url_for('index'))
        return render_template('profile.html', user=user)


    @app.route('/login', methods=['GET', 'POST'])
    def login():
        """Authenticate a user by username or email and password.

        Successful login stores `user_id` and `username` in the session.
        """
        form = LoginForm()
        if form.validate_on_submit():
            identifier = form.username.data.strip()
            password = form.password.data
            db = get_db()
            # Try to find user by username first, then by email
            user = db.execute('SELECT id, username, email, password_hash FROM users WHERE username = ? OR email = ?', (identifier, identifier)).fetchone()
            if user and check_password_hash(user['password_hash'], password):
                session['user_id'] = user['id']
                session['username'] = user['username']
                flash('Signed in successfully.', 'success')
                return redirect(url_for('profile', user_id=user['id']))
            else:
                flash('Invalid credentials.', 'error')
        return render_template('login.html', form=form)


    @app.route('/logout')
    def logout():
        """Clear the user session to log out."""
        session.pop('user_id', None)
        session.pop('username', None)
        flash('You have been logged out.', 'success')
        return redirect(url_for('index'))


    @app.route('/profile/<int:user_id>/edit', methods=['GET', 'POST'])
    def edit_profile(user_id: int):
        """Edit an existing user's profile. Preloads user data into the form.

        The `EditProfileForm` handles validation; on GET the form is pre-populated
        from the database so the user sees current values when editing.
        """
        db = get_db()
        user = db.execute('SELECT id, username, email, bio FROM users WHERE id = ?', (user_id,)).fetchone()
        if user is None:
            flash('User not found.', 'error')
            return redirect(url_for('index'))

        # Only allow the signed-in user to edit their own profile
        if 'user_id' not in session or session.get('user_id') != user_id:
            flash('You are not authorized to edit this profile.', 'error')
            return redirect(url_for('profile', user_id=user_id))

        form = EditProfileForm()
        if request.method == 'POST' and form.validate_on_submit():
            username = form.username.data.strip()
            email = form.email.data.strip()
            bio = (form.bio.data or '').strip()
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

        # On GET populate form fields from the user record so the form is preloaded
        if request.method == 'GET':
            form.username.data = user['username']
            form.email.data = user['email']
            form.bio.data = user['bio']

        return render_template('edit_profile.html', form=form, user=user)


# Create the app instance now that routes and teardown functions exist
app = create_app()
# Register the teardown function with the app so DB connections close cleanly
app.teardown_appcontext(close_connection)


if __name__ == '__main__':
    # When running directly, start the dev server.
    app.run(debug=True)

