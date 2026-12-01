from flask import Flask
from routes.jira_routes import jira_bp

app = Flask(__name__)

app.register_blueprint(jira_bp)

@app.route('/')
def rootRoute():
    return "API is running"

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=True)