# Smart City Service Management & Real-Time Citizen Grievance System

A Flask + MySQL web application for reporting, routing, resolving, and tracking municipal civic grievances across four roles: **Citizen**, **Administrator**, **Department Officer**, and **Field Worker**.

## Features
- **Four Role Dashboards:** Separate portals and RBAC for Citizens, Administrators, Department Officers, and Field Workers.
- **Rule-Based Classification:** Automatically suggests complaint categories and assigns priority (`Low`, `Medium`, `High`, `Critical`).
- **End-to-End Workflow:** Submission → Admin Review & Department Assignment → Officer Priority & Worker Assignment → Field Work & Photo Evidence → Officer Verification → Citizen Notification & Feedback.
- **Analytics & Reporting:** Interactive Chart.js dashboards and CSV report export for administrators.
- **REST API:** JSON endpoints for health, authentication, rule preview, complaints, notifications, and statistics.

## Setup Instructions

1. **Create & activate virtual environment**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. **Configure environment**
   Copy `.env.example` to `.env` and update your MySQL credentials:
   ```powershell
   Copy-Item .env.example .env
   ```

3. **Initialize MySQL database & demo accounts**
   Ensure MySQL Server is running, then run:
   ```powershell
   python database\init_db.py
   ```
   This creates `smart_city_db`, all 8 relational tables, 6 departments/categories, and demo accounts (password: `SmartCity@123`):
   - Admin: `admin@smartcity.gov`
   - Officer: `officer.waste@smartcity.gov`, `officer.water@smartcity.gov`
   - Field Worker: `worker1@smartcity.gov`, `worker2@smartcity.gov`
   - Citizen: `citizen@smartcity.gov`

4. **Run the application**
   ```powershell
   python run.py
   ```
   Open `http://127.0.0.1:5000` in your browser.

5. **Run tests**
   ```powershell
   pytest -v
   ```
## Project Modules

The Smart City Management System consists of four major modules:

1. **Citizen Module** – User registration, complaint submission and complaint tracking.
2. **Administrator Module** – Complaint management, department allocation and performance monitoring.
3. **Department Officer Module** – Complaint verification, task assignment and progress monitoring.
4. **Field Worker Module** – Assigned task management, work progress updates and resolution evidence.

## Technologies Used

- Python Flask
- MySQL
- HTML, CSS and JavaScript
- REST API