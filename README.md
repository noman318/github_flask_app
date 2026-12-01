# GitHub → Jira Flask App

A small Flask service that receives GitHub webhooks and creates a Jira issue when someone comments **`/jira`** on a GitHub issue. The GitHub issue's title is used as the Jira issue's description.

---

## Table of contents

- [How it works](#how-it-works)
- [Project structure](#project-structure)
- [Requirements](#requirements)
- [Configuration (.env)](#configuration-env)
- [Run locally](#run-locally)
- [Run on AWS EC2](#run-on-aws-ec2)
- [Set up the GitHub webhook](#set-up-the-github-webhook)
- [API reference](#api-reference)
- [Testing with curl](#testing-with-curl)
- [Troubleshooting](#troubleshooting)
- [Security notes](#security-notes)

---

## How it works

1. A user comments `/jira` on a GitHub issue.
2. GitHub sends an `issue_comment` webhook to `POST /create-jira`.
3. The app checks that:
   - the `X-GitHub-Event` header is `issue_comment`
   - `action` is `created` (edits and deletions are ignored)
   - the comment body is exactly `/jira` (surrounding whitespace is ignored)
4. If all checks pass, it calls the Jira REST API (`/rest/api/3/issue`) and creates a **Task** in project **MPDT**.
5. Jira's response and status code are returned to the caller. Requests that don't match are answered with `200` and ignored.

---

## Project structure

```
github_flask_app/
├── requirements.txt
├── README.md
└── flask_app/
    ├── app.py                  # Flask app entry point (app:app)
    ├── auth.py                 # Optional X-API-Key decorator (currently not applied)
    ├── .env                    # Your secrets — NOT committed
    ├── routes/
    │   ├── __init__.py
    │   └── jira_routes.py      # POST /create-jira (webhook filter)
    └── services/
        ├── __init__.py
        └── jira_service.py     # Calls the Jira API
```

> The app uses top-level imports (`from routes...`, `from services...`), so it must always be started **from inside the `flask_app/` directory**.

---

## Requirements

- **Python 3.10 or newer** (3.12 recommended). `python-dotenv==1.2.4` does not install on Python 3.9.
- Git
- A Jira Cloud account with an [API token](https://id.atlassian.com/manage-profile/security/api-tokens)
- A Jira project with key `MPDT` (change it in `services/jira_service.py` if yours differs)

Python packages (`requirements.txt`):

```
Flask==3.1.3
python-dotenv==1.2.4
requests==2.34.2
```

`gunicorn` is also needed for running on a server (Linux only).

---

## Configuration (.env)

Create `flask_app/.env` (it is git-ignored and is **never** pulled from GitHub, so it must be created on every machine):

```env
JIRA_URL=https://your-domain.atlassian.net
USER_EMAIL=you@example.com
API_TOKEN=your-jira-api-token

# Only needed if you re-enable API key auth (see Security notes)
# APP_API_KEY=some-long-random-string
```

| Variable      | Description                                         |
|---------------|-----------------------------------------------------|
| `JIRA_URL`    | Base URL of your Jira site, no trailing slash       |
| `USER_EMAIL`  | Email of the Jira account that owns the API token   |
| `API_TOKEN`   | Jira API token                                      |
| `APP_API_KEY` | Optional; used by `auth.py` when auth is turned on  |

---

## Run locally

### 1. Clone

```bash
git clone https://github.com/noman318/github_flask_app.git
cd github_flask_app
git checkout develop
```

### 2. Create a virtual environment

**Windows (PowerShell):**

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv venv
source venv/bin/activate
```

Check the version — it must be 3.10+:

```bash
python --version
```

### 3. Install dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Create `flask_app/.env`

See [Configuration](#configuration-env).

### 5. Start the app

```bash
cd flask_app
python app.py
```

The dev server runs on `http://localhost:8000` with debug mode on. Open it in a browser — you should see `API is running`.

> `python app.py` uses Flask's development server with `debug=True`. Use it **only locally** — never on a public server.

---

## Run on AWS EC2

These steps assume **Amazon Linux 2023** (default user `ec2-user`, package manager `dnf`). On Ubuntu, use `ubuntu` as the user and `apt` instead of `dnf`.

### 1. Open the port in the security group

In the EC2 console → your instance → **Security** → security group → **Edit inbound rules**, add:

| Type       | Port | Source                                   |
|------------|------|------------------------------------------|
| Custom TCP | 8000 | Your IP (and GitHub's webhook IP ranges) |

GitHub's webhook IP ranges are listed under `hooks` at <https://api.github.com/meta>.

### 2. Connect

```bash
ssh -i your-key.pem ec2-user@<EC2_PUBLIC_IP>
```

### 3. Install Python 3.12 and Git

Amazon Linux 2023 ships Python 3.9, which is too old. Install 3.12 alongside it:

```bash
sudo dnf install -y git python3.12 python3.12-pip
python3.12 --version
```

### 4. Clone the repo

```bash
cd ~
git clone https://github.com/noman318/github_flask_app.git
cd github_flask_app
git checkout develop
```

### 5. Create the virtual environment with Python 3.12

```bash
python3.12 -m venv venv
venv/bin/python --version            # must print 3.12.x
venv/bin/pip install --upgrade pip
venv/bin/pip install -r requirements.txt gunicorn
```

> Always use `venv/bin/python`, `venv/bin/pip`, `venv/bin/gunicorn` (or `source venv/bin/activate` first). Plain `python` / `pip` on Amazon Linux is the system Python 3.9.

### 6. Create `.env`

```bash
nano ~/github_flask_app/flask_app/.env
```

Paste your values (see [Configuration](#configuration-env)), then save (`Ctrl+O`, `Enter`, `Ctrl+X`).

### 7. Run the app

Choose one of the three options below.

#### Option A — Foreground (quick test)

```bash
cd ~/github_flask_app/flask_app
../venv/bin/gunicorn -w 2 -b 0.0.0.0:8000 app:app
```

Stops when you press `Ctrl+C` or close the SSH session.

#### Option B — Background with `nohup`

```bash
cd ~/github_flask_app/flask_app
nohup ../venv/bin/gunicorn -w 2 -b 0.0.0.0:8000 app:app > app.log 2>&1 &
```

```bash
tail -f app.log        # view logs
pkill -f gunicorn      # stop
```

Keeps running after you log out, but does **not** restart after a reboot or crash.

#### Option C — systemd service (recommended)

Create the service file:

```bash
sudo nano /etc/systemd/system/flaskapp.service
```

```ini
[Unit]
Description=GitHub to Jira Flask app
After=network.target

[Service]
User=ec2-user
WorkingDirectory=/home/ec2-user/github_flask_app/flask_app
ExecStart=/home/ec2-user/github_flask_app/venv/bin/gunicorn -w 2 -b 0.0.0.0:8000 app:app
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable and start it:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now flaskapp
sudo systemctl status flaskapp
```

Useful commands:

```bash
sudo journalctl -u flaskapp -f         # live logs
sudo systemctl restart flaskapp        # after code or .env changes
sudo systemctl stop flaskapp
```

### 8. Verify

```bash
curl http://<EC2_PUBLIC_IP>:8000/
# API is running
```

### Deploying updates

```bash
cd ~/github_flask_app
git pull
venv/bin/pip install -r requirements.txt
sudo systemctl restart flaskapp        # or stop and re-run gunicorn for options A/B
```

---

## Set up the GitHub webhook

In your GitHub repo → **Settings** → **Webhooks** → **Add webhook**:

| Field          | Value                                             |
|----------------|---------------------------------------------------|
| Payload URL    | `http://<EC2_PUBLIC_IP>:8000/create-jira`         |
| Content type   | **`application/json`** (required)                 |
| Secret         | (optional, not verified by the app yet)           |
| Events         | **Let me select individual events** → **Issue comments** only |
| Active         | ✅                                                 |

GitHub sends a `ping` event when the webhook is created — the app answers it with `200` and ignores it.

Then open any issue in the repo and comment:

```
/jira
```

A Jira Task is created in project `MPDT`, with the GitHub issue title as its description. You can see the request and response under **Settings → Webhooks → (your webhook) → Recent Deliveries**.

> If the content type is left as `application/x-www-form-urlencoded`, the app cannot read the payload and ignores every request.

---

## API reference

### `GET /`

Health check.

```
200 OK
API is running
```

### `POST /create-jira`

Receives GitHub `issue_comment` webhooks.

| Condition                                                        | Response                                        |
|------------------------------------------------------------------|-------------------------------------------------|
| `X-GitHub-Event: issue_comment`, `action: created`, body `/jira` | Jira's response and status (e.g. `201` + `{"id": ..., "key": "MPDT-12", ...}`) |
| Other event or action                                            | `200 {"message": "Ignored: not a new issue comment"}` |
| Comment body is not `/jira`                                      | `200 {"message": "Ignored: comment is not /jira"}`    |

Fields used from the payload: `action`, `comment.body`, `issue.title`.

---

## Testing with curl

Simulate a GitHub `/jira` comment (replace the host as needed):

```bash
curl -X POST http://localhost:8000/create-jira \
  -H "Content-Type: application/json" \
  -H "X-GitHub-Event: issue_comment" \
  -d '{
        "action": "created",
        "issue":   { "title": "authentication is missing" },
        "comment": { "body": "/jira" }
      }'
```

A comment that should be ignored:

```bash
curl -X POST http://localhost:8000/create-jira \
  -H "Content-Type: application/json" \
  -H "X-GitHub-Event: issue_comment" \
  -d '{"action": "created", "comment": {"body": "looks good"}}'
```

**Windows PowerShell:**

```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:8000/create-jira `
  -Headers @{ "X-GitHub-Event" = "issue_comment" } `
  -ContentType "application/json" `
  -Body '{"action":"created","issue":{"title":"authentication is missing"},"comment":{"body":"/jira"}}'
```

---

## Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| `Could not find a version that satisfies the requirement python-dotenv==1.2.4` | pip belongs to Python 3.9 | Recreate the venv with `python3.12 -m venv venv` and use `venv/bin/pip` |
| `SyntaxError: f-string: unmatched '('` | Old code run with Python 3.9 | `git pull` and run with the venv's Python/gunicorn |
| `ModuleNotFoundError: No module named 'routes'` | Started from the wrong directory | `cd flask_app` before starting the app |
| `ModuleNotFoundError: No module named 'flask'` | Using system Python instead of the venv | Use `venv/bin/...` or activate the venv |
| `Address already in use` / `Connection in use: ('0.0.0.0', 8000)` | App already running (e.g. systemd) | `sudo systemctl stop flaskapp` or `pkill -f gunicorn` |
| Browser / GitHub can't reach the server | Port 8000 not open | Add an inbound rule for TCP 8000 in the security group |
| Every webhook returns "Ignored" | Wrong webhook content type or events | Set content type to `application/json` and select **Issue comments** |
| Jira returns `401` | Wrong `USER_EMAIL` / `API_TOKEN`, or `.env` missing | Check `flask_app/.env` on the server, then restart |
| Jira returns `400` | Project key or issue type not valid in your Jira | Update `MPDT` / `Task` in `services/jira_service.py` |
| `.env` changes don't apply | Process loaded the old values | Restart the app |
| Browser shows a Werkzeug debugger page | App started with `python app.py` (debug mode) | Use gunicorn on servers |

---

## Security notes

- **Never commit `.env`.** It is in `.gitignore`; keep it that way.
- **Don't run `python app.py` on a public server.** Debug mode exposes tracebacks and source code. Use gunicorn.
- **The endpoint is currently unauthenticated** (testing only). Anyone who can reach port 8000 can create Jira issues. Until auth is added:
  - restrict the security group to your IP and GitHub's webhook IP ranges.
- To re-enable API key auth, set `APP_API_KEY` in `.env` and add the decorator back in `routes/jira_routes.py`:

  ```python
  from auth import require_api_key

  @jira_bp.route("/create-jira", methods=["POST"])
  @require_api_key
  def create_jira_route():
      ...
  ```

  Note that GitHub webhooks cannot send custom headers like `X-API-Key`. For GitHub, the proper approach is to set a webhook **Secret** and verify the `X-Hub-Signature-256` header in the app.
- For production, put the app behind HTTPS (e.g. Nginx + Let's Encrypt, or an AWS load balancer) instead of exposing port 8000 directly.
