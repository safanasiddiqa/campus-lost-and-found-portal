# Campus Lost & Found Portal

A web-based platform that helps students report, search, and recover lost belongings within their college campus.

## Features

- Student registration and login
- Secure password hashing
- Report lost and found items
- Upload item photographs
- Search items by name
- Filter items by type and category
- Edit and delete reported items
- Mark items as resolved
- User-based access control
- Dashboard with item statistics

## Technologies Used

- Python
- Flask
- SQLite
- HTML
- CSS
- JavaScript

## Project Structure

```text
CampusLostAndFound/
│
├── app.py
├── lost_found.db
├── README.md
│
├── templates/
│   ├── index.html
│   ├── report.html
│   ├── register.html
│   ├── login.html
│   └── edit.html
│
└── static/
    ├── style.css
    ├── uploads/
    └── images/
```

## Installation and Setup

1. Clone or download this repository.
2. Open the project folder in VS Code.
3. Create and activate a virtual environment:

```bash
python -m venv venv
```

4. Install Flask:

```bash
pip install Flask
```

5. Run the application:

```bash
python app.py
```

6. Open your browser and visit:

```text
http://127.0.0.1:5000/
```

## Database

SQLite is used to store student accounts and reported item details.

## Purpose

This project aims to make it easier for students to reconnect with their lost belongings through a simple and user-friendly campus platform.
