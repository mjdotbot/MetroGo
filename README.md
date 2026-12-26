# MetroGo

A metro ticketing web app for Pune's Purple and Aqua lines. Pick two stations to see the route and fare, book a ticket, and use a metro card for a discount. It works on phones and laptops.

It's a student project: payments are simulated and tickets aren't valid for travel.

## Run it

You need [Python](https://www.python.org/downloads/) 3.10 or newer. Open this folder in VS Code, then open **Terminal > New Terminal** and run these one at a time.

**Windows**

```
python -m venv .venv
.venv\Scripts\python -m pip install -r backend/requirements.txt
.venv\Scripts\python backend/app.py
```

**Mac or Linux**

```
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
.venv/bin/python backend/app.py
```

Open http://127.0.0.1:5000. Press Ctrl+C in the terminal to stop. Next time, only the last command is needed.

**Admin login:** the first run prints an admin email and password in the terminal. Save them, because they're shown once. To choose your own, copy `backend/.env.example` to `backend/.env` and fill it in before the first run.

**Start again with an empty app:** stop it and delete the `backend/storage` folder.

## What's where

```
metrogo/
  frontend/               What people see
    index.html            Book a ticket (home page)
    login.html, signup.html, card.html, history.html, admin.html
    css/styles.css        All colours and layout
    js/shared.js          Menu and helpers used by every page
    js/map.js             The metro map on the home page
    js/book.js ...        One script per page
  backend/                What does the work
    app.py                Start here: the web server and every /api route
    fares.py              Routes, fares and discounts
    models.py             The database tables
    data/stations.json    Lines and stations
    data/students.csv     Emails that can sign up as a student
    tests/                Automatic checks
```

The pages ask the backend for data through addresses that start with `/api`. The backend works out every price itself and is the only part that touches the database.

## Fares

| Stations travelled | 1 | 2 | 3 | 4 | 5 or more |
|---|---|---|---|---|---|
| Fare | ₹10 | ₹15 | ₹20 | ₹25 | ₹30 |

A General card gives 10% off and a Student card gives 25% off. Change these at the top of `backend/fares.py`.

To try a Student account, sign up with `student1@example.edu`.

## Use MySQL instead of SQLite

SQLite is the default because it needs no setup. To use MySQL, create an empty database, then set this in `backend/.env` and start the app. The tables are created for you.

```
DATABASE_URL=mysql+pymysql://USER:PASSWORD@localhost/metrogo
```

## Put it online (PythonAnywhere)

GitHub only stores the code. To get a live link, run the app on a Python host such as [PythonAnywhere](https://www.pythonanywhere.com). Replace `YOUR-GITHUB-NAME` and `YOUR-PA-NAME` with your own usernames.

1. Create an account, open a **Bash** console and run:

   ```
   git clone https://github.com/YOUR-GITHUB-NAME/metrogo.git
   cd metrogo
   python3 -m venv .venv
   .venv/bin/python -m pip install -r backend/requirements.txt
   cp backend/.env.example backend/.env
   nano backend/.env
   .venv/bin/python --version
   ```

   In `.env`, set a long `ADMIN_PASSWORD` and `HTTPS_ONLY=1`. Save with Ctrl+O, Enter, then Ctrl+X. Note the Python version that the last command prints.

2. On the **Web** tab, add a new web app. Choose **Manual configuration** and that same Python version.
3. Set **Virtualenv** to `/home/YOUR-PA-NAME/metrogo/.venv`.
4. Open the **WSGI configuration file**, delete everything in it and paste:

   ```python
   import sys
   sys.path.insert(0, "/home/YOUR-PA-NAME/metrogo/backend")
   from app import create_app
   application = create_app()
   ```

5. Turn on **Force HTTPS**, then press **Reload**. The app is at `https://YOUR-PA-NAME.pythonanywhere.com`.

To update it later, run `git pull` in the `metrogo` folder there and press **Reload**.

## Run the tests

```
.venv\Scripts\python -m pytest backend/tests        (Windows)
.venv/bin/python -m pytest backend/tests            (Mac or Linux)
```
