from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from app import db
from app.models import Task
from datetime import date, timedelta

tasks_bp = Blueprint("tasks", __name__)


def get_monday(d):
    return d - timedelta(days=d.weekday())


@tasks_bp.route("/", methods=["GET"])
@login_required
def get_tasks():
    week_str = request.args.get("week")
    if week_str:
        try:
            week_start = date.fromisoformat(week_str)
        except ValueError:
            return jsonify({"error": "Invalid date"}), 400
    else:
        week_start = get_monday(date.today())

    tasks = Task.query.filter_by(user_id=current_user.id, week_start=week_start).all()
    by_day = {i: [] for i in range(7)}
    for t in tasks:
        by_day[t.day_index].append(t.to_dict())
    return jsonify({"week_start": week_start.isoformat(), "tasks": by_day})


@tasks_bp.route("/", methods=["POST"])
@login_required
def add_task():
    data = request.get_json()
    week_start = get_monday(date.today())
    task = Task(
        user_id=current_user.id,
        week_start=week_start,
        day_index=int(data["day_index"]),
        label=data["label"].strip(),
        task_type=data.get("task_type", "habit"),
        done=False,
    )
    db.session.add(task)
    db.session.commit()
    return jsonify(task.to_dict()), 201


@tasks_bp.route("/<int:task_id>", methods=["PATCH"])
@login_required
def toggle_task(task_id):
    task = Task.query.filter_by(id=task_id, user_id=current_user.id).first_or_404()
    data = request.get_json()
    task.done = data.get("done", not task.done)
    db.session.commit()
    return jsonify(task.to_dict())


@tasks_bp.route("/<int:task_id>", methods=["DELETE"])
@login_required
def delete_task(task_id):
    task = Task.query.filter_by(id=task_id, user_id=current_user.id).first_or_404()
    db.session.delete(task)
    db.session.commit()
    return jsonify({"deleted": task_id})
