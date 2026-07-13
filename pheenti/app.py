import os
from datetime import datetime, date, timedelta
from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_bcrypt import Bcrypt
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-change-in-prod')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///pheenti.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Fix for Render's postgres:// vs postgresql://
if app.config['SQLALCHEMY_DATABASE_URI'].startswith('postgres://'):
    app.config['SQLALCHEMY_DATABASE_URI'] = app.config['SQLALCHEMY_DATABASE_URI'].replace('postgres://', 'postgresql://', 1)

db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = ''


# ─────────────────────────────────────────
# MODELS
# ─────────────────────────────────────────

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id            = db.Column(db.Integer, primary_key=True)
    username      = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)

    tasks         = db.relationship('Task', backref='user', lazy=True, cascade='all, delete-orphan')
    habit_logs    = db.relationship('HabitLog', backref='user', lazy=True, cascade='all, delete-orphan')
    prospects     = db.relationship('Prospect', backref='user', lazy=True, cascade='all, delete-orphan')
    content_ideas = db.relationship('ContentIdea', backref='user', lazy=True, cascade='all, delete-orphan')


class Task(db.Model):
    __tablename__ = 'tasks'
    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    week_start = db.Column(db.Date, nullable=False)
    day_index  = db.Column(db.Integer, nullable=False)  # 0=Mon..6=Sun
    label      = db.Column(db.String(200), nullable=False)
    task_type  = db.Column(db.String(30), default='habit')  # post,connect,dm,upwork,habit
    done       = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class HabitLog(db.Model):
    __tablename__ = 'habit_logs'
    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    habit_key  = db.Column(db.String(50), nullable=False)  # gym, reading, etc.
    log_date   = db.Column(db.Date, nullable=False)
    done       = db.Column(db.Boolean, default=False)
    __table_args__ = (db.UniqueConstraint('user_id', 'habit_key', 'log_date'),)


class Prospect(db.Model):
    __tablename__ = 'prospects'
    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    name       = db.Column(db.String(150), nullable=False)
    role       = db.Column(db.String(150))
    status     = db.Column(db.String(30), default='new')  # new,connected,engaged,dmd,replied
    niche      = db.Column(db.String(200))
    note       = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class ContentIdea(db.Model):
    __tablename__ = 'content_ideas'
    id         = db.Column(db.Integer, primary_key=True)
    user_id    = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    text       = db.Column(db.Text, nullable=False)
    idea_type  = db.Column(db.String(50), default='Tip')
    used       = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# ─────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────

def get_monday(d=None):
    d = d or date.today()
    return d - timedelta(days=d.weekday())

def seed_default_tasks(user_id, week_start):
    daily = [
        ('Post on LinkedIn', 'post'),
        ('Send 10+ connections', 'connect'),
        ('Gym', 'habit'),
        ('Read 10 pages', 'habit'),
    ]
    extra = {
        0: [('Plan the week', 'habit')],
        1: [('Upwork proposals x3', 'upwork')],
        3: [('DM warm prospects', 'dm')],
        4: [('Upwork proposals x3', 'upwork')],
        6: [('Weekly review', 'habit'), ('Prep next week content', 'post')],
    }
    for day_idx in range(7):
        for label, ttype in daily:
            db.session.add(Task(user_id=user_id, week_start=week_start,
                                day_index=day_idx, label=label, task_type=ttype))
        for label, ttype in extra.get(day_idx, []):
            db.session.add(Task(user_id=user_id, week_start=week_start,
                                day_index=day_idx, label=label, task_type=ttype))
    db.session.commit()

def seed_default_ideas(user_id):
    ideas = [
        ('Why most video editors never get B2B clients (and what I changed)', 'Story'),
        ('Before/after: SaaS ad edit that boosted CTR — breakdown', 'Case study'),
        ('3 things I look for in a DTC brand before pitching a free edit', 'Tip'),
        ('Why your ad editor matters more than your ad copy in 2026', 'Hook'),
        ('What running ads for 6 months taught me about video pacing', 'Story'),
        ('Free edit → paid client: the exact message sequence I use', 'Social proof'),
        ('LinkedIn outreach: what I said vs. what actually got a reply', 'Tip'),
        ('The 30-second rule for SaaS UGC ads — most editors ignore this', 'Tip'),
    ]
    for text, itype in ideas:
        db.session.add(ContentIdea(user_id=user_id, text=text, idea_type=itype))
    db.session.commit()


# ─────────────────────────────────────────
# AUTH ROUTES
# ─────────────────────────────────────────

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        user = User.query.filter_by(username=username).first()
        if user and bcrypt.check_password_hash(user.password_hash, password):
            login_user(user, remember=True)
            return redirect(url_for('dashboard'))
        flash('Wrong username or password.')
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    # Only allow one account — check if any user exists
    if User.query.count() > 0:
        flash('Registration is closed.')
        return redirect(url_for('login'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        if not username or not password:
            flash('Username and password required.')
        elif len(password) < 6:
            flash('Password must be at least 6 characters.')
        else:
            pw_hash = bcrypt.generate_password_hash(password).decode('utf-8')
            user = User(username=username, password_hash=pw_hash)
            db.session.add(user)
            db.session.commit()
            seed_default_ideas(user.id)
            login_user(user, remember=True)
            return redirect(url_for('dashboard'))
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))


# ─────────────────────────────────────────
# PAGE ROUTES
# ─────────────────────────────────────────

@app.route('/')
@login_required
def dashboard():
    return render_template('dashboard.html')

@app.route('/habits')
@login_required
def habits():
    return render_template('habits.html')

@app.route('/prospects')
@login_required
def prospects():
    return render_template('prospects.html')

@app.route('/content')
@login_required
def content():
    return render_template('content.html')


# ─────────────────────────────────────────
# API — TASKS
# ─────────────────────────────────────────

@app.route('/api/tasks')
@login_required
def get_tasks():
    week_start = get_monday()
    tasks = Task.query.filter_by(user_id=current_user.id, week_start=week_start).all()
    if not tasks:
        seed_default_tasks(current_user.id, week_start)
        tasks = Task.query.filter_by(user_id=current_user.id, week_start=week_start).all()
    result = {}
    for t in tasks:
        result.setdefault(t.day_index, []).append({
            'id': t.id, 'label': t.label, 'type': t.task_type, 'done': t.done
        })
    return jsonify(result)

@app.route('/api/tasks', methods=['POST'])
@login_required
def add_task():
    data = request.json
    week_start = get_monday()
    task = Task(
        user_id=current_user.id,
        week_start=week_start,
        day_index=data['day_index'],
        label=data['label'],
        task_type=data.get('task_type', 'habit')
    )
    db.session.add(task)
    db.session.commit()
    return jsonify({'id': task.id, 'label': task.label, 'type': task.task_type, 'done': task.done}), 201

@app.route('/api/tasks/<int:task_id>', methods=['PATCH'])
@login_required
def toggle_task(task_id):
    task = Task.query.filter_by(id=task_id, user_id=current_user.id).first_or_404()
    task.done = not task.done
    db.session.commit()
    return jsonify({'id': task.id, 'done': task.done})

@app.route('/api/tasks/<int:task_id>', methods=['DELETE'])
@login_required
def delete_task(task_id):
    task = Task.query.filter_by(id=task_id, user_id=current_user.id).first_or_404()
    db.session.delete(task)
    db.session.commit()
    return jsonify({'deleted': True})

@app.route('/api/tasks/stats')
@login_required
def task_stats():
    week_start = get_monday()
    tasks = Task.query.filter_by(user_id=current_user.id, week_start=week_start).all()
    total = len(tasks)
    done = sum(1 for t in tasks if t.done)
    posts = sum(1 for t in tasks if t.task_type == 'post' and t.done)
    connects = sum(1 for t in tasks if t.task_type == 'connect' and t.done)
    dms = sum(1 for t in tasks if t.task_type == 'dm' and t.done)
    return jsonify({'total': total, 'done': done, 'posts': posts, 'connects': connects, 'dms': dms})


# ─────────────────────────────────────────
# API — HABITS
# ─────────────────────────────────────────

HABIT_KEYS = ['gym', 'reading', 'linkedin_post', 'outreach', 'sleep_fixed']

@app.route('/api/habits')
@login_required
def get_habits():
    logs = HabitLog.query.filter_by(user_id=current_user.id).all()
    result = {k: {} for k in HABIT_KEYS}
    for log in logs:
        if log.habit_key in result:
            result[log.habit_key][log.log_date.isoformat()] = log.done
    return jsonify(result)

@app.route('/api/habits', methods=['POST'])
@login_required
def toggle_habit():
    data = request.json
    habit_key = data['habit_key']
    log_date  = date.fromisoformat(data['date'])
    log = HabitLog.query.filter_by(
        user_id=current_user.id, habit_key=habit_key, log_date=log_date
    ).first()
    if log:
        log.done = not log.done
    else:
        log = HabitLog(user_id=current_user.id, habit_key=habit_key, log_date=log_date, done=True)
        db.session.add(log)
    db.session.commit()
    return jsonify({'habit_key': habit_key, 'date': data['date'], 'done': log.done})


# ─────────────────────────────────────────
# API — PROSPECTS
# ─────────────────────────────────────────

STATUS_ORDER = {'replied': 0, 'dmd': 1, 'engaged': 2, 'connected': 3, 'new': 4}

def prospect_to_dict(p):
    return {
        'id': p.id, 'name': p.name, 'role': p.role,
        'status': p.status, 'niche': p.niche, 'note': p.note,
        'created_at': p.created_at.isoformat()
    }

@app.route('/api/prospects')
@login_required
def get_prospects():
    prospects = Prospect.query.filter_by(user_id=current_user.id).all()
    prospects.sort(key=lambda p: STATUS_ORDER.get(p.status, 99))
    return jsonify([prospect_to_dict(p) for p in prospects])

@app.route('/api/prospects', methods=['POST'])
@login_required
def add_prospect():
    data = request.json
    p = Prospect(
        user_id=current_user.id,
        name=data['name'],
        role=data.get('role', ''),
        status=data.get('status', 'new'),
        niche=data.get('niche', ''),
        note=data.get('note', '')
    )
    db.session.add(p)
    db.session.commit()
    return jsonify(prospect_to_dict(p)), 201

@app.route('/api/prospects/<int:pid>', methods=['PATCH'])
@login_required
def update_prospect(pid):
    p = Prospect.query.filter_by(id=pid, user_id=current_user.id).first_or_404()
    data = request.json
    for field in ['name', 'role', 'status', 'niche', 'note']:
        if field in data:
            setattr(p, field, data[field])
    p.updated_at = datetime.utcnow()
    db.session.commit()
    return jsonify(prospect_to_dict(p))

@app.route('/api/prospects/<int:pid>', methods=['DELETE'])
@login_required
def delete_prospect(pid):
    p = Prospect.query.filter_by(id=pid, user_id=current_user.id).first_or_404()
    db.session.delete(p)
    db.session.commit()
    return jsonify({'deleted': True})


# ─────────────────────────────────────────
# API — CONTENT IDEAS
# ─────────────────────────────────────────

def idea_to_dict(i):
    return {'id': i.id, 'text': i.text, 'type': i.idea_type, 'used': i.used}

@app.route('/api/content')
@login_required
def get_content():
    ideas = ContentIdea.query.filter_by(user_id=current_user.id).order_by(ContentIdea.created_at).all()
    return jsonify([idea_to_dict(i) for i in ideas])

@app.route('/api/content', methods=['POST'])
@login_required
def add_content():
    data = request.json
    idea = ContentIdea(user_id=current_user.id, text=data['text'], idea_type=data.get('type', 'Tip'))
    db.session.add(idea)
    db.session.commit()
    return jsonify(idea_to_dict(idea)), 201

@app.route('/api/content/<int:iid>', methods=['PATCH'])
@login_required
def toggle_content(iid):
    idea = ContentIdea.query.filter_by(id=iid, user_id=current_user.id).first_or_404()
    idea.used = not idea.used
    db.session.commit()
    return jsonify(idea_to_dict(idea))

@app.route('/api/content/<int:iid>', methods=['DELETE'])
@login_required
def delete_content(iid):
    idea = ContentIdea.query.filter_by(id=iid, user_id=current_user.id).first_or_404()
    db.session.delete(idea)
    db.session.commit()
    return jsonify({'deleted': True})


# ─────────────────────────────────────────
# INIT
# ─────────────────────────────────────────

with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(debug=True)
