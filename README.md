# ProyekAkhir_F16

## Live Application

The deployed web application can be accessed online at:

- **Login Page:** [https://muhridho.pythonanywhere.com/login](https://muhridho.pythonanywhere.com/login)

## Running the Application

### Windows PowerShell

Create a virtual environment if it does not exist:

```powershell
python -m venv .venv
```

Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install the required dependencies:

```powershell
python -m pip install -r requirements.txt
```

Generate a local development secret key:

```powershell
$env:SECRET_KEY = (python -c "import secrets; print(secrets.token_hex(32))")
```

Start the Flask application:

```powershell
python app.py
```

Open http://127.0.0.1:5000 in your browser.

The SQLite database is initialized automatically.

## Authentication

- User registration
- Password hashing
- Login and logout
- Session validation
- CSRF protection
- Role-based access control
- Protected dashboard and application modules

New accounts are assigned the user role by default.

## Running Authentication Tests

Make sure the virtual environment is active and
SECRET_KEY is available.

```powershell
python -m unittest discover -s tests -p "test_auth.py" -v
```

The authentication tests use temporary databases
to avoid modifying existing user records.

## Security Notes

- Never commit secret keys or local databases.
- Never store passwords in plain text.
- All POST forms must include a valid CSRF token.
- Administrative routes must enforce admin authorization.
- Flask debug mode is for local development only.

## AI Usage Declaration

Documentation regarding the use of Artificial Intelligence (AI) tools during the development of this project is available at:

- **AI Usage Statement:** [https://docs.google.com/document/d/1H62SnMEj-j09wWkptb1_G_wyjSFDKjSWyGlvemGbJc8/edit?usp=sharing](https://docs.google.com/document/d/1H62SnMEj-j09wWkptb1_G_wyjSFDKjSWyGlvemGbJc8/edit?usp=sharing)
