# EventHub

**Create, publish and manage free events — all in one place.**

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white) ![Flask](https://img.shields.io/badge/Flask-Backend-000000?logo=flask) ![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?logo=sqlite) ![JavaScript](https://img.shields.io/badge/JavaScript-Vanilla-F7DF1E?logo=javascript&logoColor=black)

EventHub is a full-stack event management and registration platform built for the Addon Shareware hiring assignment. Organizations can create events, customize public landing pages, collect registrations and manage participants without a payment gateway.

## Features

| Module | Functionality |
| --- | --- |
| Authentication | Organization signup, login, logout and hashed passwords |
| Dashboard | Organization-specific events and registration statistics |
| Event management | Create, edit, publish, unpublish, close and delete events |
| Landing page builder | Editable sections, ordering, theme customization and preview |
| Form builder | Custom fields, required fields and configurable options |
| Tickets | Free ticket categories, capacity limits and registration windows |
| Public registration | Shareable event URLs, registration IDs and confirmation pages |
| Email | SMTP confirmation emails when configured |
| Participants | Search, filter, view details and export CSV |

## Technology stack

| Technology | Purpose and rationale |
| --- | --- |
| Python / Flask | Lightweight backend, routing and request handling |
| HTML, CSS, JavaScript | Responsive UI without a frontend build pipeline |
| Jinja2 | Server-rendered inline HTML templates |
| SQLite | Simple relational storage and transactional capacity checks |
| Werkzeug | Password hashing |
| SMTP | Registration confirmation emails |

## Getting started

**Prerequisites:** Python 3.10 or newer and pip.

### 1. Create a virtual environment

```bash
python -m venv .venv
```

Windows:

```powershell
.venv\Scripts\activate
```

macOS / Linux:

```bash
source .venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Copy `.env.example` to `.env`. Generate a random session secret:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Set `SECRET_KEY` to the generated value in `.env`.

| Variable | Purpose |
| --- | --- |
| `SECRET_KEY` | Flask session signing secret |
| `SMTP_HOST` | Email server hostname |
| `SMTP_PORT` | Email server port (default 587) |
| `SMTP_USER` | SMTP username |
| `SMTP_PASSWORD` | SMTP password |
| `SMTP_FROM` | Sender email address |

SMTP settings are required for actual email delivery. Never commit `.env` or local database files.

### 4. Start the application

```bash
python -m flask --app app run
```

Visit **http://127.0.0.1:5000** and create an organization account.

## Optional demo account

For local testing only, run:

```bash
python seed.py
```

| Credential | Value |
| --- | --- |
| Email | `demo@example.com` |
| Password | `DemoPass123` |

Do not seed this account in a public deployment. Existing databases retain previously created accounts.

## Project structure

```text
EventHub/
├── app.py             # Routes, database logic and inline templates
├── static/            # Frontend assets
├── seed.py            # Optional demo account
├── requirements.txt   # Python dependencies
├── .env.example       # Environment configuration template
├── .gitignore
└── README.md
```

## Database design

```mermaid
erDiagram
    ORG ||--o{ EVENT : owns
    EVENT ||--o{ REGISTRATION : receives
    ORG {
        int id PK
        string name
        string email UK
        string phone
        string password
        string logo
        string description
    }
    EVENT {
        int id PK
        int org_id FK
        string slug UK
        string name
        text details
        text config
        int published
        int closed
    }
    REGISTRATION {
        string id PK
        int event_id FK
        string ticket
        text answers
        string created
    }
```

Event details, sections, form fields and ticket configurations are stored as JSON text. Registrations retain answer snapshots and ticket names. This keeps configurable forms simple; normalized field and ticket tables would be preferable at larger scale.

## Security and data handling

- Passwords are hashed rather than stored as plaintext.
- Organizer routes enforce event ownership on the server.
- SQLite `BEGIN IMMEDIATE` serializes registration capacity checks.
- Environment variables hold secrets and SMTP credentials.

## Demo walkthrough (3–5 minutes)

1. Sign up and open the organization dashboard.
2. Create an event and customize its landing page.
3. Add registration fields and ticket categories.
4. Save, preview and publish the event.
5. Open the public link in a private browser window and register.
6. Return to the dashboard, inspect participants and export CSV.

## Assumptions and limitations

- All tickets are free; payments are outside the project scope.
- Preview reflects saved configuration; submission is disabled in preview.
- Ticket categories are identified by name. Avoid renaming or removing categories after registrations.
- Images use local storage and are limited to banner/logo uploads.
- Event windows use local time. Cancellation is represented by closing or unpublishing an event.
- Confirmation email requires SMTP credentials and a participant email field.
- Optional admin panel, QR tickets, charts, drag-and-drop, extra templates and file-upload fields are not implemented.
- Automated browser tests have not been performed; full end-to-end verification remains necessary.

## Deployment status

The current version uses SQLite and local image storage. Cloud deployment is pending. PostgreSQL and persistent image storage integration are planned for Vercel hosting. The Flask development server is for local use only; production requires HTTPS, appropriate hosting configuration and stronger upload inspection.

---

Built as a fresher full-stack hiring assignment, with a focus on configurable event pages, registration workflows and organization-level access control.
