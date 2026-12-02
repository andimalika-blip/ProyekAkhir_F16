
from flask import Flask, render_template

from auth import auth_bp
from learning import learning_bp
from news import news_bp

app = Flask(__name__)

app.register_blueprint(auth_bp)
app.register_blueprint(learning_bp)
app.register_blueprint(news_bp)


@app.route("/")
def dashboard():
    return render_template("dashboard.html")


if __name__ == "__main__":
    app.run(debug=True)
