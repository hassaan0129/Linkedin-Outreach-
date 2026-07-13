# PHEENTI

Personal ops system. Weekly planner, habit streak tracker, LinkedIn prospect pipeline, content bank.

## Stack
- Python / Flask
- PostgreSQL (SQLAlchemy ORM)
- Flask-Login (auth)
- Vanilla JS + Jinja2 (no framework)
- Deployed on Render

---

## Run locally

```bash
# 1. Clone and enter
git clone <your-repo-url>
cd pheenti

# 2. Create virtual env
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install deps
pip install -r requirements.txt

# 4. Set env vars
cp .env.example .env
# Edit .env — set SECRET_KEY and DATABASE_URL

# 5. Create local DB (if using PostgreSQL locally)
createdb pheenti

# 6. Run
python run.py
```

App runs at http://localhost:5000

---

## Deploy to Render (free)

1. Push this repo to GitHub

2. Go to https://render.com → New → Web Service
   - Connect your GitHub repo
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn run:app`

3. Add environment variables in Render dashboard:
   - `SECRET_KEY` → any long random string
   - `DATABASE_URL` → copy from Render PostgreSQL instance

4. Go to Render → New → PostgreSQL
   - Create a free PostgreSQL database
   - Copy the "Internal Database URL" into your web service env vars

5. Deploy. Tables are created automatically on first boot.

---

## Project structure

```
pheenti/
├── app/
│   ├── __init__.py       # App factory, extensions
│   ├── models.py         # User, Task, HabitLog, Prospect, ContentIdea
│   └── routes/
│       ├── auth.py       # /login /register /logout
│       ├── dashboard.py  # /dashboard (main page + seed data)
│       ├── tasks.py      # /api/tasks/
│       ├── habits.py     # /api/habits/
│       ├── prospects.py  # /api/prospects/
│       └── content.py    # /api/content/
├── templates/
│   ├── base.html
│   ├── dashboard.html
│   └── auth/
│       ├── login.html
│       └── register.html
├── static/
│   ├── css/main.css
│   └── js/app.js
├── run.py
├── Procfile
└── requirements.txt
```
