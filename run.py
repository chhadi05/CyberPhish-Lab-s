"""Development/production entry point for CyberPhish Lab.

For production prefer a WSGI server, e.g.:
    gunicorn "app:create_app()" -b 127.0.0.1:5000
"""
from app import create_app

app = create_app()

if __name__ == "__main__":
    debug = app.config.get("FLASK_ENV") != "production"
    app.run(host=app.config["HOST"], port=app.config["PORT"], debug=debug)
