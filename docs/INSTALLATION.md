# Installation Guide

## Prerequisites
- Python 3.11+
- PostgreSQL 14+
- pip / virtualenv

## Steps

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd hrms_backend
   ```

2. **Create and activate a virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate   # Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Create the PostgreSQL database**
   ```sql
   CREATE DATABASE hrms_db;
   CREATE USER hrms_user WITH PASSWORD 'hrms_password';
   GRANT ALL PRIVILEGES ON DATABASE hrms_db TO hrms_user;
   ```

5. **Configure environment variables**
   ```bash
   cp .env.example .env
   # edit .env with your DB credentials and a real SECRET_KEY
   ```

6. **Run migrations**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

7. **Create a superuser**
   ```bash
   python manage.py createsuperuser
   ```

8. **Run the development server**
   ```bash
   python manage.py runserver
   ```

9. **Explore the API**
   - Swagger UI: `http://localhost:8000/swagger/`
   - ReDoc: `http://localhost:8000/redoc/`
   - Django Admin: `http://localhost:8000/admin/`

## Running Tests & Coverage

```bash
pytest --cov=apps --cov-report=term-missing --cov-report=html
open htmlcov/index.html
```

## Loading the SQL Dump

```bash
psql -U hrms_user -d hrms_db -f docs/DATABASE_SCHEMA.sql
```
