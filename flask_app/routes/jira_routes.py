from flask import Blueprint, jsonify
from services.jira_service import create_jira

jira_bp = Blueprint("jira", __name__)

@jira_bp.route("/create-jira", methods=["POST"])
def create_jira_route():

    response = create_jira()

    return jsonify(response), response["status"]