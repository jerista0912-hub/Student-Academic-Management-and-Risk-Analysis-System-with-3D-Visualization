# College ERP Deployment Checklist

## Environment

Set the variables in `.env.example` through the hosting platform or process manager. Do not commit real secrets. Use `DJANGO_DEBUG=False` in production and provide a long random `DJANGO_SECRET_KEY`.

For local PowerShell development, set the database password in the current shell before starting Django:

powershell
$env:DB_PASSWORD = "your-local-mysql-password"
python manage.py runserver


The variable applies only to the current terminal session. If it is missing, MySQL receives an empty password and Django reports error 1045.

## Database and static files

Run the migrations and collect static assets before starting the application:

text
python manage.py migrate
python manage.py collectstatic --noinput
python manage.py check --deploy


Create a dedicated database user with only the permissions required by this application. Schedule encrypted backups and test restoring them.

## Web server

Serve the application behind HTTPS and a production WSGI server. Configure the reverse proxy to forward the original HTTPS scheme, serve `/static/` from `STATIC_ROOT`, and serve uploaded media from `MEDIA_ROOT` with appropriate access controls.

## Operations

Send application errors and login failures to centralized logs. Monitor database capacity, failed requests, backup completion, and certificate expiry. Rotate the Django secret and database credentials according to the institution's security policy.