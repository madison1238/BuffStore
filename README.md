# The Buff Shop

**The Buff Shop** is a campus bookstore ordering platform where customers can browse textbooks, clothing, and lab supplies, manage a shopping cart, place orders for in-person pickup, and track order statuses. Administrators can manage inventory, process orders, verify pickup codes, enable/disable customer accounts, and view store analytics and notifications.

## Technology Stack

- **Backend:** Python 3.12, Flask
- **Frontend:** HTML, CSS, Jinja2 server-rendered templates
- **Database & ORM:** SQLite (`instance/buff_shop.db`), Flask-SQLAlchemy / SQLAlchemy
- **Migrations:** Flask-Migrate / Alembic
- **Authentication & Security:** Flask-Login, Flask-WTF (CSRF protection), Werkzeug password hashing
- **Configuration:** python-dotenv
- **Testing:** Python `unittest` / `pytest` with Flask's test client

## Installation

1. Create and activate a virtual environment:
   ```zsh
   python3 -m venv .venv
   source .venv/bin/activate
   ```
2. Install dependencies:
   ```zsh
   pip install -r requirements.txt
   ```

## Environment Variables

Copy `.env.example` to `.env` and set a strong, unique `SECRET_KEY`:

```zsh
cp .env.example .env
```

Example `.env`:
```dotenv
SECRET_KEY=replace-with-a-secure-random-secret-key
FLASK_ENV=development
```

Do not commit `.env` to version control.

## Database Initialization & Migrations

Initialize/apply database migrations to create the SQLite database in `instance/buff_shop.db`:

```zsh
flask --app run db upgrade
```

(If creating a new migration after model changes: `flask --app run db migrate -m "Description"` followed by `flask --app run db upgrade`.)

## Creating the Initial Administrator Account

Public administrator registration is disabled. Create an administrator account securely from the command line without hardcoding credentials:

```zsh
flask --app run create-admin
```

You will be prompted for the administrator's name, email, and password (minimum 8 characters).

## Running the Application

Start the Flask development server:

```zsh
flask --app run run --port 5001
```

Then open `http://127.0.0.1:5001` in your web browser.

## Running Tests

Run the full automated test suite:

```zsh
.venv/bin/python -m unittest discover -s tests -v
```
