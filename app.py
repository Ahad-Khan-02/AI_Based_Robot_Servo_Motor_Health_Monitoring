"""
==========================================================
Flask Dashboard Wrapper
AI-Based Robot Servo Motor Health Monitoring
==========================================================

Keeps the historical app.py entrypoint while delegating the
actual web app to flask_dashboard.py.
"""

from flask_dashboard import app


if __name__ == "__main__":
    import os

    host = os.environ.get("FLASK_HOST", "0.0.0.0")
    port = int(os.environ.get("FLASK_PORT", "5000"))

    app.run(host=host, port=port, debug=False, use_reloader=False)
