import os
import base64
from email.mime.text import MIMEText
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

SCOPES = ['https://www.googleapis.com/auth/gmail.modify']
_here = os.path.dirname(__file__)


def _service():
    creds = None
    token_path = os.path.join(_here, "token.json")
    cred_path = os.path.join(_here, "credentials.json")
    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not os.path.exists(cred_path):
                return None, "Gmail not set up. Place credentials.json in the project folder."
            flow = InstalledAppFlow.from_client_secrets_file(cred_path, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(token_path, "w") as f:
            f.write(creds.to_json())
    return build('gmail', 'v1', credentials=creds), None


def read_recent_emails(n=5):
    service, err = _service()
    if err:
        return err
    try:
        results = service.users().messages().list(userId='me', maxResults=n).execute()
        msgs = results.get('messages', [])
        if not msgs:
            return "No emails found."
        out = []
        for m in msgs:
            meta = service.users().messages().get(userId='me', id=m['id'], format='metadata').execute()
            headers = meta['payload']['headers']
            subject = next((h['value'] for h in headers if h['name'] == 'Subject'), '(No subject)')
            sender = next((h['value'] for h in headers if h['name'] == 'From'), '(unknown)')
            out.append(f"From {sender}: {subject}")
        return "Recent emails:\n" + "\n".join(out)
    except HttpError as e:
        return f"Gmail error: {e}"


def send_email(to, subject, body):
    service, err = _service()
    if err:
        return err
    try:
        message = MIMEText(body)
        message['to'] = to
        message['subject'] = subject
        raw = base64.urlsafe_b64encode(message.as_bytes()).decode()
        service.users().messages().send(userId='me', body={'raw': raw}).execute()
        return f"Email sent to {to}."
    except HttpError as e:
        return f"Failed to send: {e}"