from flask import Blueprint, jsonify
from services.jira_service import create_jira
from auth import require_api_key

jira_bp = Blueprint("jira", __name__)

@jira_bp.route("/create-jira", methods=["POST"])
@require_api_key
def create_jira_route():

    data, status = create_jira()

    return jsonify(data), status