from flask import Blueprint, render_template
from flask_login import login_required, current_user
from app import db
from app.models import Task, ContentIdea
from datetime import date, timedelta

dashboard_bp = Blueprint("dashboard", __name__)

SUMMER_START = date(2026, 6, 15)
SUMMER_END   = date(2026, 8, 14)

# Week boundaries (Monday of each week)
WEEKS = [
    (date(2026, 6, 15), "Week 1 — Setup"),
    (date(2026, 6, 22), "Week 2 — Build"),
    (date(2026, 6, 29), "Week 3 — Refine"),
    (date(2026, 7, 6),  "Week 4 — Ship Project 1"),
    (date(2026, 7, 13), "Week 5 — Project 2 Start"),
    (date(2026, 7, 20), "Week 6 — Project 2 Mid"),
    (date(2026, 7, 27), "Week 7 — Ship Project 2"),
    (date(2026, 8, 3),  "Week 8 — Consolidate"),
    (date(2026, 8, 10), "Week 9 — Final Push"),
]

# Per-week LinkedIn post ideas
WEEK_CONTENT = {
    0: [
        ("Intro: my 60-day public build — gym, GitHub, freelancing, German", "Story"),
        ("Why I'm starting this summer differently (freelancing setup + gym restart)", "Story"),
    ],
    1: [
        ("Atomic Habits insight I'm actually applying to my routine right now", "Tip"),
        ("Week 2 progress update — gym streak, first outreach replies", "Social proof"),
    ],
    2: [
        ("GitHub project teaser/preview — what I'm building and why", "Case study"),
        ("Psychology of Money insight tied to my goal of moving to Germany", "Story"),
    ],
    3: [
        ("Shipped Project 1 — here's what it does, what I learned, link inside", "Case study"),
        ("Freelancing update — first real client conversation (honest account)", "Social proof"),
    ],
    4: [
        ("Ego Is The Enemy: the lesson that hit hardest as a 20-year-old", "Story"),
        ("5 weeks of gym — visible progress and what actually worked", "Social proof"),
    ],
    5: [
        ("Project 2 preview — different angle from Project 1, here's why", "Case study"),
        ("Learning German at 20 while building a career — A1 progress update", "Story"),
    ],
    6: [
        ("Shipped Project 2 — breakdown + GitHub link", "Case study"),
        ("Freelancing milestone update — client results or editor relationship", "Social proof"),
    ],
    7: [
        ("60-day honest reflection — what worked, what didn't, what I'd change", "Story"),
        ("German A1 complete — how I did it in 8 weeks alongside everything else", "Story"),
    ],
    8: [
        ("Portfolio recap — 3 projects, links, what each one shows", "Case study"),
        ("Full 60-day wrap: gym, freelancing, German A1, 3 GitHub projects, books read", "Story"),
    ],
}

# Default daily tasks — same core every day, adjusted by week
def build_week_tasks(week_start, week_num):
    # day_index: 0=Mon, 6=Sun
    # Determine which week-specific tasks apply

    german_episodes = {
        0: "Nicos Weg ep 1–3",
        1: "Nicos Weg ep 4–6",
        2: "Nicos Weg ep 7–9",
        3: "Nicos Weg ep 10–12",
        4: "Nicos Weg ep 13–15",
        5: "Nicos Weg ep 16–18",
        6: "Nicos Weg ep 19–21",
        7: "Nicos Weg ep 22–24",
        8: "Nicos Weg ep 25–26",
    }

    reading_goals = {
        0: "Ego Is The Enemy",
        1: "Atomic Habits → finish + start Psychology of Money",
        2: "Psychology of Money",
        3: "Finish Psychology of Money → start Ego Is The Enemy",
        4: "Ego Is The Enemy",
        5: "Finish Ego Is The Enemy → start Seerat-un-Nabi",
        6: "Seerat-un-Nabi",
        7: "Seerat-un-Nabi",
        8: "Seerat-un-Nabi",
    }

    github_tasks = {
        0: "Create DS/AI repo — README + data exploration",
        1: "Core feature/analysis work — daily commit",
        2: "Refine Project 1 — start documenting results",
        3: "Finish Project 1 — clean README + push final",
        4: "Start Project 2 — setup + first commit",
        5: "Project 2 mid-build — daily commit",
        6: "Finish Project 2 — document + push",
        7: "Project 3 or significant addition to P1/P2",
        8: "Final cleanup — all 3 READMEs polished",
    }

    freelance_tasks = {
        0: "Send first 5–7 LinkedIn outreach messages",
        1: "Follow up Week 1 messages + send 5–7 new",
        2: "Aim for first real reply/conversation",
        3: "Push toward closing first small client",
        4: "Client work begins OR reassess pitch",
        5: "Client work or continued outreach push",
        6: "Push for 2nd client or editor commitment",
        7: "Consolidate — review what's working",
        8: "End-of-period review — clients, lessons, next phase",
    }

    wn = min(week_num, 8)
    german  = german_episodes.get(wn, "Nicos Weg")
    reading = reading_goals.get(wn, "Reading")
    github  = github_tasks.get(wn, "Daily commit")
    freelance = freelance_tasks.get(wn, "LinkedIn outreach")

    tasks = {
        0: [  # Monday
            ("Gym", "habit"),
            ("No phone before/after sleep", "habit"),
            ("Read 20 pages — " + reading, "habit"),
            (github, "habit"),
            ("LinkedIn: send 10+ connection requests", "connect"),
            (freelance, "dm"),
            (german, "habit"),
        ],
        1: [  # Tuesday
            ("Gym", "habit"),
            ("No phone before/after sleep", "habit"),
            ("Read 20 pages", "habit"),
            (github, "habit"),
            ("LinkedIn: engage with 5 posts in your niche", "connect"),
            ("Upwork: send 2–3 proposals", "upwork"),
        ],
        2: [  # Wednesday
            ("Gym", "habit"),
            ("No phone before/after sleep", "habit"),
            ("Read 20 pages", "habit"),
            (github, "habit"),
            ("LinkedIn: Post 1 of week — " + (WEEK_CONTENT[wn][0][0] if WEEK_CONTENT.get(wn) else "Weekly post"), "post"),
            ("LinkedIn: send 10+ connection requests", "connect"),
            (freelance, "dm"),
        ],
        3: [  # Thursday
            ("Gym", "habit"),
            ("No phone before/after sleep", "habit"),
            ("Read 20 pages", "habit"),
            (github, "habit"),
            ("LinkedIn: DM warm prospects (engaged 3+ days ago)", "dm"),
            ("Upwork: send 2–3 proposals", "upwork"),
            (german, "habit"),
        ],
        4: [  # Friday
            ("Gym", "habit"),
            ("No phone before/after sleep", "habit"),
            ("Read 20 pages", "habit"),
            (github, "habit"),
            ("LinkedIn: Post 2 of week — " + (WEEK_CONTENT[wn][1][0] if WEEK_CONTENT.get(wn) and len(WEEK_CONTENT[wn]) > 1 else "Weekly post 2"), "post"),
            ("LinkedIn: send 10+ connection requests", "connect"),
        ],
        5: [  # Saturday
            ("Gym", "habit"),
            ("No phone before/after sleep", "habit"),
            ("Read 20 pages", "habit"),
            (github, "habit"),
            ("Freelancing: free time block — outreach or client work", "dm"),
            (german, "habit"),
        ],
        6: [  # Sunday
            ("No phone before/after sleep", "habit"),
            ("Read 20 pages", "habit"),
            ("Weekly review — what worked, what didn't", "habit"),
            ("Plan next week tasks", "habit"),
            ("Prep both LinkedIn posts for next week", "post"),
            ("GitHub: ensure every day this week had a commit", "habit"),
        ],
    }
    return tasks


def get_monday(d):
    return d - timedelta(days=d.weekday())


def get_week_num(week_start):
    for i, (ws, _) in enumerate(WEEKS):
        if ws == week_start:
            return i
    # fallback: compute from summer start
    delta = (week_start - SUMMER_START).days
    return max(0, min(8, delta // 7))


def seed_week(user, week_start):
    week_num = get_week_num(week_start)
    task_map = build_week_tasks(week_start, week_num)
    for day_idx, tasks in task_map.items():
        for label, task_type in tasks:
            t = Task(
                user_id=user.id,
                week_start=week_start,
                day_index=day_idx,
                label=label,
                task_type=task_type,
            )
            db.session.add(t)


def seed_content(user):
    for week_ideas in WEEK_CONTENT.values():
        for text, idea_type in week_ideas:
            idea = ContentIdea(user_id=user.id, text=text, idea_type=idea_type)
            db.session.add(idea)


@dashboard_bp.route("/dashboard")
@login_required
def dashboard():
    week_start = get_monday(date.today())

    existing = Task.query.filter_by(user_id=current_user.id, week_start=week_start).first()
    if not existing:
        seed_week(current_user, week_start)
        db.session.commit()

    if not current_user.content_ideas:
        seed_content(current_user)
        db.session.commit()

    week_num = get_week_num(week_start)
    week_label = WEEKS[min(week_num, 8)][1] if 0 <= week_num <= 8 else ""

    return render_template(
        "dashboard.html",
        week_start=week_start.isoformat(),
        week_label=week_label,
        summer_start=SUMMER_START.isoformat(),
        summer_end=SUMMER_END.isoformat(),
    )
