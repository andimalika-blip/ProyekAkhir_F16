
import os

from flask import Flask, render_template
from flask_wtf.csrf import CSRFProtect

from auth import auth_bp
from learning import learning_bp
from news import news_bp
from database import init_app

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ["SECRET_KEY"]
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

csrf = CSRFProtect(app)

init_app(app)

app.register_blueprint(auth_bp)
app.register_blueprint(learning_bp)
app.register_blueprint(news_bp)


@app.route("/")
def dashboard():
    return render_template("dashboard.html")


if __name__ == "__main__":
    app.run(debug=True)
