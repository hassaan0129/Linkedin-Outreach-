from app import db, login_manager
from flask_login import UserMixin
from datetime import datetime, date


class User(UserMixin, db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    tasks = db.relationship("Task", backref="user", lazy=True, cascade="all, delete-orphan")
    habit_logs = db.relationship("HabitLog", backref="user", lazy=True, cascade="all, delete-orphan")
    prospects = db.relationship("Prospect", backref="user", lazy=True, cascade="all, delete-orphan")
    content_ideas = db.relationship("ContentIdea", backref="user", lazy=True, cascade="all, delete-orphan")


class Task(db.Model):
    __tablename__ = "tasks"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    week_start = db.Column(db.Date, nullable=False)   # Monday of the week
    day_index = db.Column(db.Integer, nullable=False)  # 0=Mon, 6=Sun
    label = db.Column(db.String(200), nullable=False)
    task_type = db.Column(db.String(30), default="habit")  # post|connect|dm|upwork|habit
    done = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "day_index": self.day_index,
            "label": self.label,
            "task_type": self.task_type,
            "done": self.done,
        }


class HabitLog(db.Model):
    __tablename__ = "habit_logs"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    habit_key = db.Column(db.String(50), nullable=False)  # gym|reading|linkedin_post|outreach|sleep_fixed
    log_date = db.Column(db.Date, nullable=False)
    done = db.Column(db.Boolean, default=False)

    __table_args__ = (
        db.UniqueConstraint("user_id", "habit_key", "log_date", name="uq_habit_log"),
    )

    def to_dict(self):
        return {
            "id": self.id,
            "habit_key": self.habit_key,
            "log_date": self.log_date.isoformat(),
            "done": self.done,
        }


class Prospect(db.Model):
    __tablename__ = "prospects"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    name = db.Column(db.String(150), nullable=False)
    role = db.Column(db.String(200))
    status = db.Column(db.String(30), default="new")  # new|connected|engaged|dmd|replied
    niche = db.Column(db.String(200))
    note = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "role": self.role,
            "status": self.status,
            "niche": self.niche,
            "note": self.note,
            "created_at": self.created_at.isoformat(),
        }


class ContentIdea(db.Model):
    __tablename__ = "content_ideas"
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    text = db.Column(db.Text, nullable=False)
    idea_type = db.Column(db.String(50), default="Tip")  # Story|Tip|Case study|Hook|Social proof
    used = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "text": self.text,
            "idea_type": self.idea_type,
            "used": self.used,
        }
