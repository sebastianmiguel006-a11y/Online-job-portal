from flask import Flask, request, jsonify, send_file
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from google.auth.transport.requests import Request
import io
import os
import json

app = Flask(__name__)

# Google API Scopes
SCOPES = [
    'https://www.googleapis.com/auth/drive',
    'https://www.googleapis.com/auth/documents'
]

# Load credentials from environment or file
def get_credentials():
    # In production, use service account or OAuth flow
    # For simplicity, assume credentials are set via environment
    creds = None
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            # OAuth flow here - for production, implement proper OAuth
            raise Exception("Credentials not available")
    return creds


def format_multiline(items):
    if items is None:
        return ''
    if isinstance(items, str):
        return items.strip()
    return '\n'.join([str(item).strip() for item in items if str(item).strip()])


@app.route('/generate_resume', methods=['POST'])
def generate_resume():
    data = request.json or {}
    # Sample data structure based on the provided master template screenshot
    user_data = {
        'FULL_NAME': data.get('full_name', 'Your Name'),
        'TITLE': data.get('title', 'Product Manager • Resume Builder Expert'),
        'EMAIL': data.get('email', 'you@example.com'),
        'PHONE': data.get('phone', '(555) 123-4567'),
        'LOCATION': data.get('location', 'City, State'),
        'LINKEDIN': data.get('linkedin', 'linkedin.com/in/yourname'),
        'SUMMARY': data.get('summary', 'High-performing resume creator with experience building modern candidate experiences and ATS-friendly designs.'),
        'EXPERIENCE': format_multiline(data.get('experience', [
            'Senior Product Manager, Acme Corp (2023 - Present) – Led the design and launch of a new resume builder used by thousands of job seekers.',
            'Product Analyst, BrightWorks (2020 - 2023) – Improved candidate conversion by 41% through data-driven resume templates.'
        ])),
        'EDUCATION': format_multiline(data.get('education', [
            'B.A. in Communications, University of Somewhere (2015 - 2019)'
        ])),
        'SKILLS': ', '.join(data.get('skills', ['Resume design', 'ATS optimization', 'Template systems', 'Copywriting', 'User experience'])),
        'PROJECTS': format_multiline(data.get('projects', [
            'Resume Template Builder',
            'ATS-ready Resume Exporter'
        ])),
        'CERTIFICATIONS': format_multiline(data.get('certifications', [
            'Certified Professional Resume Writer'
        ]))
    }

    creds = get_credentials()
    drive_service = build('drive', 'v3', credentials=creds)
    docs_service = build('docs', 'v1', credentials=creds)

    # Step 1: Copy the master template
    master_template_id = 'YOUR_MASTER_TEMPLATE_DOC_ID'  # Replace with actual ID
    copy_request = drive_service.files().copy(
        fileId=master_template_id,
        body={'name': f'Resume_{user_data["FULL_NAME"]}'}
    ).execute()
    new_doc_id = copy_request['id']

    # Step 2: Replace placeholders using batchUpdate
    requests = []
    for placeholder, value in user_data.items():
        requests.append({
            'replaceAllText': {
                'containsText': {
                    'text': f'{{{{{placeholder}}}}}',
                    'matchCase': True
                },
                'replaceText': value
            }
        })

    docs_service.documents().batchUpdate(
        documentId=new_doc_id,
        body={'requests': requests}
    ).execute()

    # Step 3: Export as PDF
    export_request = drive_service.files().export_media(
        fileId=new_doc_id,
        mimeType='application/pdf'
    )
    fh = io.BytesIO()
    downloader = MediaIoBaseDownload(fh, export_request)
    done = False
    while done is False:
        status, done = downloader.next_chunk()

    fh.seek(0)
    return send_file(fh, as_attachment=True, download_name=f'Resume_{user_data["FULL_NAME"]}.pdf')

if __name__ == '__main__':
    app.run(debug=True)