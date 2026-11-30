# Evently — Python Full-Stack Event Manager

A Flask + SQLAlchemy starter application for three account types: Audience, Artist and Service Provider.

## Features included
- Registration/login with password hashing and role-based route protection.
- Audience: event discovery/filtering, ticket and merchandise cart, demo checkout, order history and purchase-gated reviews.
- Artist: create events and initial ticket inventory, add more ticket types, add merchandise, post jobs and accept/reject applications.
- Service provider: professional profile, skills/location, service listings, incoming offers, provider directory and collaboration requests.
- MySQL database (configure MySQL Server before starting the application).

## Run locally
Python 3.10+ recommended.

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Optional: copy .env.example to .env and set a strong SECRET_KEY
# 

# 4. Start the website
python app.py
```

Open http://127.0.0.1:5000

## Project structure
```text
event_manager/
├── app.py
├── auth.py
├── config.py
├── extensions.py
├── models.py
├── requirements.txt
├── .env.example
├── README.md
├── instance/
│   └── event_manager.db       # created automatically by Flask-SQLAlchemy
├── static/
│   ├── css/
│   │   └── style.css
│   ├── js/
│   │   └── main.js
│   └── uploads/               # reserved for uploaded media
└── templates/
    ├── base.html
    ├── index.html
    ├── events.html
    ├── event_detail.html
    ├── register.html
    ├── login.html
    ├── dashboard_audience.html
    ├── dashboard_artist.html
    ├── dashboard_provider.html
    ├── event_form.html
    ├── job_form.html
    ├── jobs.html
    ├── service_form.html
    ├── services.html
    ├── providers.html
    ├── profile.html
    ├── cart.html
    └── error.html
```

## Database tables
`user`, `event`, `ticket_type`, `merchandise`, `cart_item`, `order`, `order_item`, `review`, `job`, `application`, `service`, `offer`, `collaboration`.

## Important implementation notes
- Checkout is deliberately a **demo checkout**. It creates an order and adjusts inventory, but it does not charge a card. Integrate Stripe Checkout or Payment Intents, verify webhook signatures server-side, and only mark orders paid after verified payment confirmation before accepting real payments.
- This is a starter MVP, not production-hardened. Before launch add CSRF protection to every state-changing form, email verification, password reset, rate limiting, audit logs, stronger input validation, transactional stock reservation/locking, privacy/terms pages, backups, monitoring and secure production configuration.
- Role switching is not implemented as a self-service role-label toggle. Users register separate accounts for separate roles; this prevents privilege escalation. A future linked-account switcher should authenticate ownership of each account and re-check permissions on every request.
- Event image field accepts an image URL for the MVP. The `static/uploads` directory is reserved for a future validated upload workflow.
- Currency is displayed as EUR in the starter UI. Configure currency and tax rules for the launch country/business model.
