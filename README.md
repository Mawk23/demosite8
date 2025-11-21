# Flask Profiles (minimal)

This is a minimal Flask application that allows users to register, view, and update their profiles. Data is stored in a local SQLite database (`users.db`).

Quick start (Windows PowerShell):

```powershell
# create and activate a virtual env
> python -m venv .venv
> .\.venv\Scripts\Activate

# install dependencies
> pip install -r requirements.txt

# run the app
> python app.py
```

Open http://127.0.0.1:5000 in your browser. The database is initialized automatically on first run.

Notes:
- Replace `app.config['SECRET_KEY']` in `app.py` with a secure random value for production.
- Input validation is performed server-side in `validate_user_data`.