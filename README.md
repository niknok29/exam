# AzTU İmtahan Təlim Simulyatoru

Flask və SQLite əsasında, yalnız sintetik məlumatlarla işləyən lokal təlim tətbiqidir. Real AzTU/KOICA sisteminə qoşulmur.

## Quraşdırma

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

`.env` daxilində güclü `SECRET_KEY` təyin edin. Mövcud verilənlər bazası ilk işə salınmada `instance/exam.sqlite3` altında yaradılır.

## Lokal işə salma

```powershell
.venv\Scripts\python.exe app.py
```

Brauzerdə [http://127.0.0.1:5000](http://127.0.0.1:5000) açın.

Demo hesab: `demo` / `Demo123!`

## Synthetic hesablar

```powershell
.venv\Scripts\python.exe app.py seed --count 10
.venv\Scripts\python.exe app.py seed --count 10 --csv instance\demo-credentials.csv
```

Credential CSV faylları və `instance/` Git-dən kənardır.

## Testlər

```powershell
.venv\Scripts\python.exe -m pytest -q
```

Testlər müvəqqəti SQLite database və upload qovluğundan istifadə edir; real `instance/exam.sqlite3` dəyişdirilmir.

## Waitress

Windows üçün lokal WSGI server:

```powershell
.\start-server.ps1
```

Script yalnız `127.0.0.1:5000` üzərində işləyir və debug rejimini aktiv etmir.

## Backup və bərpa

Tətbiqi dayandırdıqdan sonra `instance/exam.sqlite3` və `instance/uploads/` qovluğunu birlikdə backup edin. Bərpa zamanı hər ikisini eyni `instance/` qovluğuna qaytarın.

## Təhlükəsizlik və məhdudiyyətlər

CSRF, password hashing, session ownership, attachment ownership, rate limiting, server-side timer və expired/completed session qoruması tətbiq olunub. Bu lokal təlim MVP-sidir; internetə açıq production deployment, reverse proxy, mərkəzləşdirilmiş audit və PostgreSQL miqyaslandırması ayrıca tələb olunur.
