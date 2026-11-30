# Event Manager — Flask + MySQL

This Windows-ready version uses MySQL via Flask-SQLAlchemy and PyMySQL. Database
credentials are separate environment variables assembled with SQLAlchemy URL.create,
so special characters in passwords are handled safely.

## Setup
1. Install Python 3.10+ and MySQL Server 8.x / MySQL Workbench.
2. Run `mysql_setup.sql` in Workbench as an administrator after replacing its sample
   app-user password with a strong unique password.
3. Copy `.env.example` to `.env`.
4. Generate a secret: `python -c "import secrets; print(secrets.token_hex(32))"`
   Put it in `SECRET_KEY`. Put the MySQL app user's password in `DB_PASSWORD`.
5. Double-click `run_windows.bat`, then visit http://127.0.0.1:5000.

The MySQL dialect uses `mysql+pymysql`, `utf8mb4`, pool pre-ping and connection recycling.
See [Flask-SQLAlchemy configuration](https://flask-sqlalchemy.palletsprojects.com/en/stable/config/)
and [SQLAlchemy MySQL dialect](https://docs.sqlalchemy.org/en/20/dialects/mysql.html).

## Security notes
- Never share or commit `.env`; it contains your secret and database password.
- The app database user is separate from the MySQL administrator and scoped to
  `event_manager`.
- Use `COOKIE_SECURE=1` only over HTTPS.
- Existing SQLite records are not automatically migrated.
- Checkout remains demo-only. This starter is not a substitute for a production audit.
