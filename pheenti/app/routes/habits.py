from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from app import db
from app.models import HabitLog
from datetime import date

habits_bp = Blueprint("habits", __name__)

HABIT_KEYS = [
    "gym",
    "reading",
    "no_phone",
    "no_sugar",
    "no_porn",
    "linkedin_post",
    "github_commit",
    "german",
    "outreach",
]


@habits_bp.route("/", methods=["GET"])
@login_required
def get_habits():
    start_str = request.args.get("start")
    end_str   = request.args.get("end")
    query = HabitLog.query.filter_by(user_id=current_user.id)
    if start_str:
        query = query.filter(HabitLog.log_date >= date.fromisoformat(start_str))
    if end_str:
        query = query.filter(HabitLog.log_date <= date.fromisoformat(end_str))
    logs = query.all()
    return jsonify([l.to_dict() for l in logs])


@habits_bp.route("/toggle", methods=["POST"])
@login_required
def toggle_habit():
    data = request.get_json()
    habit_key = data.get("habit_key")
    log_date  = date.fromisoformat(data.get("log_date"))

    if habit_key not in HABIT_KEYS:
        return jsonify({"error": "Invalid habit key"}), 400

    log = HabitLog.query.filter_by(
        user_id=current_user.id,
        habit_key=habit_key,
        log_date=log_date,
    ).first()

    if log:
        log.done = not log.done
    else:
        log = HabitLog(
            user_id=current_user.id,
            habit_key=habit_key,
            log_date=log_date,
            done=True,
        )
        db.session.add(log)

    db.session.commit()
    return jsonify(log.to_dict())
