import hmac
import os
from functools import wraps

from flask import jsonify, request


def require_api_key(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        expected_key = os.getenv("APP_API_KEY")
        if not expected_key:
            return jsonify({"error": "API key auth is not configured on the server"}), 500

        provided_key = request.headers.get("X-API-Key", "")
        if not hmac.compare_digest(provided_key, expected_key):
            return jsonify({"error": "Invalid or missing API key"}), 401

        return view(*args, **kwargs)
    return wrapper
