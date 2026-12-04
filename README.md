# Smart Road Damage and Infrastructure Complaint Portal

A beginner-friendly Django + MongoDB project for reporting road and public infrastructure problems.

## Features
- Citizen registration, login and logout
- Submit, view, edit and delete road complaints
- Search by title, location and description
- Filter by status and category
- Dashboard with totals and category summary
- Officer status updates and progress history
- MongoDB stores complaints and repair history
- Django's built-in SQLite database stores login accounts and sessions

## Setup (Windows PowerShell)

1. Open this folder in VS Code.
2. Create and activate a virtual environment:

   ```powershell
   py -m venv venv
   .\venv\Scripts\Activate.ps1
   ```

3. Install packages:

   ```powershell
   pip install -r requirements.txt
   ```

4. Copy `.env.example` to a new file named `.env`.
5. Add your MongoDB Atlas connection string in `.env`.
6. Run migrations:

   ```powershell
   python manage.py migrate
   ```

7. Create an officer/admin account:

   ```powershell
   python manage.py createsuperuser
   ```

8. Start the application:

   ```powershell
   python manage.py runserver
   ```

9. Open http://127.0.0.1:8000/

## MongoDB Atlas setup
- Create a free MongoDB Atlas cluster.
- Create a database user and password.
- In Network Access, allow your current IP address.
- Choose Connect > Drivers > Python and copy the connection string.
- Replace the username and password placeholders.
- Paste the URI into `.env` as `MONGODB_URI`.
- Keep `.env` private. Do not upload it to GitHub.

## Make a normal user an officer
Log in to `/admin/` using the superuser account, open Users, select the user's account and enable **Staff status**. A staff user can see all complaints and update their status.

## Main URLs
- `/` Home
- `/register/` Citizen registration
- `/login/` Login
- `/dashboard/` Dashboard
- `/complaints/` Complaint list
- `/complaints/new/` New complaint
- `/admin/` Django administration

## Note
This is an educational prototype. It does not connect to municipal systems or provide emergency services. Do not enter sensitive personal information.

## Deploy on Render without PostgreSQL (persistent SQLite)

This project can use SQLite for Django accounts/sessions and MongoDB Atlas for complaints. To preserve SQLite data on Render, attach a paid Render persistent disk. Render Free web services do not support persistent disks.

1. Push the project to a GitHub repository. Do not upload `.env`, `db.sqlite3`, or your virtual environment.
2. In Render, create a **Web Service** connected to the repository.
3. Set **Language** to Python 3, **Build Command** to `bash build.sh`, and **Start Command** to `python manage.py migrate && gunicorn roadportal.wsgi:application`.
4. Select a paid web-service instance that supports persistent disks.
5. Add a persistent disk to the web service with mount path `/var/data` (choose a suitable size, such as 1 GB if offered).
6. Add these Render environment variables:
   - `RENDER` = `true`
   - `DJANGO_SECRET_KEY` = a newly generated long random secret
   - `DEBUG` = `False`
   - `ALLOWED_HOSTS` = your Render hostname, without `https://`
   - `CSRF_TRUSTED_ORIGINS` = your full Render URL, including `https://`
   - `MONGODB_URI` = your MongoDB Atlas connection string
   - `MONGODB_DATABASE` = `road_damage_portal` (or your actual database name)
7. Deploy. The start command applies migrations to `/var/data/db.sqlite3` before starting Gunicorn.
8. After deployment, open the Render service Shell and run `python manage.py createsuperuser`.
9. Test citizen registration/login and complaint submission. Confirm complaints in MongoDB Atlas and Django accounts survive a service restart/redeploy.

**Important:** A Render persistent disk is not available on Free web services. Without it, SQLite data can disappear after a restart or deploy. The disk is available only at runtime, so migrations are deliberately in the start command rather than `build.sh`. A service with a disk is limited to one instance and deploys may have brief downtime.
