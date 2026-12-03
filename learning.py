"""App Tutorials pages backed by the team's Android tutorial catalog."""

import json
from pathlib import Path

from flask import Blueprint, abort, render_template

import auth


tutorials_path = Path(__file__).resolve().parent / "data" / "tutorials.json"

learning_bp = Blueprint(
    "learning",
    __name__,
    url_prefix="/learning"
)


@learning_bp.before_request
def require_learning_login():
    """Use the shared sign-in check for every page in this Blueprint."""
    login_required = getattr(auth, "login_required", None)
    if login_required is None:
        abort(503, description="App Tutorials will be available when sign-in is ready.")

    # Returning None lets Flask continue to the requested tutorial page.
    def continue_request():
        return None

    return login_required(continue_request)()


def load_tutorials():
    with tutorials_path.open(encoding="utf-8") as data_file:
        return json.load(data_file)


@learning_bp.get("/")
def index():
    return render_template("learning/index.html", apps=load_tutorials())


@learning_bp.get("/app/<app_id>")
def apps(app_id):
    for selected_app in load_tutorials():
        if selected_app["id"] == app_id:
            return render_template("learning/apps.html", selected_app=selected_app)

    abort(404, description="This app could not be found.")


@learning_bp.get("/tutorial/<tutorial_id>")
def detail(tutorial_id):
    for selected_app in load_tutorials():
        tutorials = selected_app["tutorials"]
        for position, tutorial in enumerate(tutorials):
            if tutorial["id"] == tutorial_id:
                return render_template(
                    "learning/detail.html",
                    selected_app=selected_app,
                    tutorial=tutorial,
                    previous_tutorial=tutorials[position - 1] if position > 0 else None,
                    next_tutorial=tutorials[position + 1] if position + 1 < len(tutorials) else None,
                )

    abort(404, description="This tutorial could not be found.")
