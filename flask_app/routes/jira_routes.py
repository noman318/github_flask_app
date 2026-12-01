from flask import Blueprint, jsonify, request
from services.jira_service import create_jira

jira_bp = Blueprint("jira", __name__)

@jira_bp.route("/create-jira", methods=["POST"])
def create_jira_route():

    payload = request.get_json(silent=True) or {}

    # Only act on new GitHub issue comments whose body is exactly "/jira"
    if request.headers.get("X-GitHub-Event") != "issue_comment" or payload.get("action") != "created":
        return jsonify({"message": "Ignored: not a new issue comment"}), 200

    comment_body = (payload.get("comment") or {}).get("body", "")
    if comment_body.strip() != "/jira":
        return jsonify({"message": "Ignored: comment is not /jira"}), 200

    issue_title = (payload.get("issue") or {}).get("title") or "Untitled GitHub issue"

    data, status = create_jira(issue_title)

    return jsonify(data), status
