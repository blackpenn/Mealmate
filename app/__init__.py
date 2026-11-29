"""MealMate - Hall Meal Management System.

`create_app` builds the Flask app. Each module (members, meals, ...) is a
Flask Blueprint, so a new feature is added by writing a new blueprint and
registering it here - nothing else has to change.
"""
from flask import Flask, render_template

from .db import Database


def create_app(config=None):
    app = Flask(__name__)
    app.config.update(SECRET_KEY="dev-change-me", DATABASE="mealmate.db")
    if config:
        app.config.update(config)

    Database(app.config["DATABASE"])  # create the singleton + tables

    from .members.routes import bp as members_bp
    from .meals.routes import bp as meals_bp
    from .expenses.routes import bp as expenses_bp
    from .payments.routes import bp as payments_bp
    from .billing.routes import bp as billing_bp
    from .api.routes import bp as api_bp

    app.register_blueprint(members_bp)
    app.register_blueprint(meals_bp)
    app.register_blueprint(expenses_bp)
    app.register_blueprint(payments_bp)
    app.register_blueprint(billing_bp)
    app.register_blueprint(api_bp)

    @app.route("/")
    def index():
        from .billing.routes import dashboard_summary
        return render_template("index.html", summary=dashboard_summary())

    return app
