from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from app import db
from app.models import ContentIdea

content_bp = Blueprint("content", __name__)


@content_bp.route("/", methods=["GET"])
@login_required
def get_ideas():
    ideas = ContentIdea.query.filter_by(user_id=current_user.id).order_by(ContentIdea.created_at.asc()).all()
    return jsonify([i.to_dict() for i in ideas])


@content_bp.route("/", methods=["POST"])
@login_required
def add_idea():
    data = request.get_json()
    idea = ContentIdea(
        user_id=current_user.id,
        text=data.get("text", "").strip(),
        idea_type=data.get("idea_type", "Tip"),
        used=False,
    )
    db.session.add(idea)
    db.session.commit()
    return jsonify(idea.to_dict()), 201


@content_bp.route("/<int:idea_id>", methods=["PATCH"])
@login_required
def toggle_idea(idea_id):
    idea = ContentIdea.query.filter_by(id=idea_id, user_id=current_user.id).first_or_404()
    data = request.get_json()
    idea.used = data.get("used", not idea.used)
    db.session.commit()
    return jsonify(idea.to_dict())


@content_bp.route("/<int:idea_id>", methods=["DELETE"])
@login_required
def delete_idea(idea_id):
    idea = ContentIdea.query.filter_by(id=idea_id, user_id=current_user.id).first_or_404()
    db.session.delete(idea)
    db.session.commit()
    return jsonify({"deleted": idea_id})
