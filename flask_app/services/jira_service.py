import requests
from requests.auth import HTTPBasicAuth
import json
import os
from dotenv import load_dotenv
load_dotenv()
def create_jira():
    # Your Jira creation logic goes here
    # Load variables from .env
    jira_url = f"{os.getenv("JIRA_URL")}"

    jira_api_token = os.getenv("API_TOKEN")
    jira_api_usrmail = os.getenv("USER_EMAIL")
    auth = HTTPBasicAuth(jira_api_usrmail, jira_api_token)

    headers = {
    "Accept": "application/json",
    "Content-Type": "application/json"
    }

    payload = {
    "fields": {
        "description": {
        "content": [
            {
            "content": [
                {
                "text": "My first jira ticket",
                "type": "text"
                }
            ],
            "type": "paragraph"
            }
        ],
        "type": "doc",
        "version": 1
        },
        "project": {
        "key": "MPDT"
        },
        "issuetype": {
        "name": 'Task'
        },
        "summary": "First JIRA Ticket",
    },
    "update": {}
    } 
    response = requests.post(
        f"{jira_url}/rest/api/3/issue",
        json=payload,
        headers=headers,
        auth=auth
    )

    print("Status:", response.status_code)

    if response.text:
        print(json.dumps(response.json(), indent=4))
    else:
        print("Issue created, but Jira returned an empty response.")

    data = response.json() if response.text else {}
    return data, response.status_code