from flask import Blueprint, jsonify, request
from flask_login import login_required, current_user
from app import db
from app.models import Prospect

prospects_bp = Blueprint("prospects", __name__)

STATUS_FLOW = {"new": "connected", "connected": "engaged", "engaged": "dmd", "dmd": "replied", "replied": "replied"}


@prospects_bp.route("/", methods=["GET"])
@login_required
def get_prospects():
    prospects = Prospect.query.filter_by(user_id=current_user.id).order_by(Prospect.created_at.desc()).all()
    return jsonify([p.to_dict() for p in prospects])


@prospects_bp.route("/", methods=["POST"])
@login_required
def add_prospect():
    data = request.get_json()
    p = Prospect(
        user_id=current_user.id,
        name=data.get("name", "").strip(),
        role=data.get("role", "").strip(),
        status=data.get("status", "new"),
        niche=data.get("niche", "").strip(),
        note=data.get("note", "").strip(),
    )
    db.session.add(p)
    db.session.commit()
    return jsonify(p.to_dict()), 201


@prospects_bp.route("/<int:p_id>", methods=["PATCH"])
@login_required
def update_prospect(p_id):
    p = Prospect.query.filter_by(id=p_id, user_id=current_user.id).first_or_404()
    data = request.get_json()
    if "status" in data:
        p.status = data["status"]
    if "advance" in data and data["advance"]:
        p.status = STATUS_FLOW.get(p.status, p.status)
    if "note" in data:
        p.note = data["note"]
    db.session.commit()
    return jsonify(p.to_dict())


@prospects_bp.route("/<int:p_id>", methods=["DELETE"])
@login_required
def delete_prospect(p_id):
    p = Prospect.query.filter_by(id=p_id, user_id=current_user.id).first_or_404()
    db.session.delete(p)
    db.session.commit()
    return jsonify({"deleted": p_id})
