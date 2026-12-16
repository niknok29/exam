$env:FLASK_DEBUG = "0"
if (-not $env:SECRET_KEY) { throw "SECRET_KEY must be set before starting the server." }
& .\.venv\Scripts\waitress-serve.exe --host=127.0.0.1 --port=5000 --threads=8 app:app
