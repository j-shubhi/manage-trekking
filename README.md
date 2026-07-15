# TrekSync - Trekking Management Application

TrekSync is a Flask-based trekking management system that helps adventure clubs, guide coordinators, and participant trekkers schedule, book, and monitor expeditions.

## Features Implemented
* **Multi-Role Dashboards**: Role-specific portals for Admin, Trek Staff, and Trekkers (Users).
* **Self-Registration & Approval**: Guides can register but require Admin approval before accessing their dashboard.
* **Trek Booking & Concurrency**: Trekkers can filter, search, and book treks. The system prevents double-booking and checks slot availability to avoid overbooking.
* **Trek Progress Tracker**: Staff can update slots, toggle status (Open/Closed), and mark treks as started or Completed.
* **Security & Session Revocation**: Custom middleware automatically signs out blacklisted users or guide staff immediately.
* **System Metrics Dashboard**: Visually displays key system statistics (Trek Routes, Bookings, Users, Guides) using a dynamic Chart.js bar chart.
* **REST APIs**: Full CRUD JSON API endpoints for treks, users, and bookings.

---

## Getting Started

### 1. Prerequisites
Ensure Python 3.12+ is installed. Clone the repository and install dependencies:
```bash
pip install Flask Flask-SQLAlchemy Flask-Login Werkzeug PyPDF2
```

### 2. Database Initialization & Seeding
TrekSync programmatically builds the SQLite database. To create the tables and seed the system with the administrator, sample guides, trekkers, treks, and booking records, run:
```bash
python init_db.py
```
This creates `instance/trekking.db` and logs:
```text
Creating tables...
Seeding admin user...
Seeding staff users...
Seeding trekkers...
Seeding treks...
Seeding bookings...
Database successfully seeded!
```

### 3. Running the Server
Start the development server:
```bash
python app.py
```
The server runs on **`http://127.0.0.1:5000`**.

---

## Seeding & Test Credentials

### 1. Admin (System Administrator)
* **Username**: `admin`
* **Password**: `admin123`
* *Can approve guides, blacklist/whitelist accounts, assign guides to treks, manage routes, and view system bookings ledger.*

### 2. Trek Staff (Guides)
* **Username**: `amit_guide` | **Password**: `staff123` (Approved)
* **Username**: `priya_guide` | **Password**: `staff123` (Approved)
* **Username**: `rajesh_guide` | **Password**: `staff123` (Pending Admin Approval)

### 3. Trekkers (Participants)
* **Username**: `arjun_trek` | **Password**: `trek123` (Active)
* **Username**: `divya_trek` | **Password**: `trek123` (Active)
* **Username**: `rohit_blocked` | **Password**: `trek123` (Blacklisted/Suspended)

---

## Folder Structure
```text
trekking-management/
├── instance/
│   └── trekking.db           # SQLite database file
├── static/
│   └── css/
│       └── style.css         # Custom adventure theme stylesheet
├── templates/
│   ├── base.html             # Base shell, navbar, and footer
│   ├── home.html             # Trek browsing page with filters
│   ├── login.html            # Authentication form
│   ├── register.html         # Register page with validation checks
│   ├── admin_dashboard.html  # Stats panel, approvals list, management tables
│   ├── staff_dashboard.html  # Slot updates, trek completions control
│   ├── user_dashboard.html   # Trekker bookings tracker, cancel forms
│   ├── trek_form.html        # Create/Edit trek routes form
│   ├── profile.html          # Profile settings and password changer
│   ├── participants.html     # Assigned trek attendee list
│   └── pending_approval.html # Guide approval notice screen
├── app.py                    # Main controller and APIs
├── models.py                 # SQLAlchemy DB schema models
├── init_db.py                # Database creator and seeder script
└── README.md                 # System setup documentation
```
