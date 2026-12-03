from datetime import datetime
from functools import wraps
import os
import sqlite3

from flask import (
    Blueprint,
    abort,
    current_app,
    g,
    has_app_context,
    render_template,
    render_template_string,
)

try:
    from auth import login_required
except ImportError:
    def login_required(view_func):
        """Temporary pass-through until Anggota 1 adds login_required in auth.py."""
        @wraps(view_func)
        def wrapped_view(*args, **kwargs):
            return view_func(*args, **kwargs)
        return wrapped_view


news_bp = Blueprint(
    "news",
    __name__,
    url_prefix="/news",
)

category_meta = {
    "scam": {
        "label": "Scam Alerts",
        "badge_class": "news_badge_scam",
    },
    "judol": {
        "label": "Online Gambling",
        "badge_class": "news_badge_judol",
    },
    "keamanan": {
        "label": "Digital Safety",
        "badge_class": "news_badge_keamanan",
    },
}

# Verified starter articles from official Indonesian agencies (OJK, Komdigi, BSSN).
# Ordered oldest to newest so ORDER BY id DESC displays the latest advisory first.
sample_articles = [
    {
        "title": "Protect Your PIN, OTP Codes, and Passwords from Phishing",
        "category": "keamanan",
        "summary": (
            "BSSN reminds everyone never to share OTP codes, PINs, or passwords "
            "with anyone, even callers claiming to represent an official office."
        ),
        "content": (
            "Phishing is a common online trick where scammers pretend to be a trusted "
            "bank, government agency, or service provider to steal personal details.\n\n"
            "BSSN warns that scammers often send urgent messages claiming your account "
            "has a problem or needs verification through a link.\n\n"
            "Prevention Tips:\n"
            "- Never share your PIN, password, or One-Time Password (OTP) code with anyone.\n"
            "- Turn on Two-Factor Authentication (2FA) on your important accounts.\n"
            "- Use a strong, separate password for each app or banking service.\n"
            "- Avoid clicking unknown links or opening unexpected files from strangers.\n"
            "- Check your account login devices regularly and sign out of unknown sessions."
        ),
        "source_name": "BSSN",
        "source_url": "https://www.bssn.go.id",
        "published_at": "2024-06-29",
    },
    {
        "title": "Beware of Fake Websites Impersonating OJK Anti-Scam Services",
        "category": "scam",
        "summary": (
            "OJK warns the public about fake sites and suspicious links pretending "
            "to represent the Indonesia Anti-Scam Centre to steal personal data."
        ),
        "content": (
            "Through Satgas PASTI (Press Release SP 3/STPASTI/III/2025), OJK reminds "
            "the public to be careful of fake websites, messages, or suspicious files "
            "claiming to represent the Indonesia Anti-Scam Centre (IASC).\n\n"
            "The only official website for reporting financial scams to IASC is "
            "iasc.ojk.go.id. Scammers may copy official names to ask for personal "
            "information, banking details, or money transfers.\n\n"
            "Prevention Tips:\n"
            "- Always check the website address before typing any personal details.\n"
            "- Do not click unfamiliar links or install unknown APK files sent via chat.\n"
            "- Never send money or share banking PINs and OTP codes to verify a report.\n"
            "- Verify suspicious messages using official OJK channels: Kontak OJK 157 "
            "or official OJK WhatsApp at 081 157 157 157."
        ),
        "source_name": "OJK",
        "source_url": (
            "https://ojk.go.id/waspada-investasi/id/kanalisasi/pengumuman/Pages/"
            "Waspada-Penipuan-Website-Mengatasnamakan-Indonesia-Anti-Scam-Centre-(IASC).aspx"
        ),
        "published_at": "2025-03-28",
    },
    {
        "title": "Komdigi Acts Against 2.1 Million Online Gambling Contents",
        "category": "judol",
        "summary": (
            "Komdigi has taken down over 2.1 million online gambling items and "
            "urges families to avoid disguised gambling links and promotions."
        ),
        "content": (
            "In Press Release No. 173/HM-KKD/09/2025, the Ministry of Communication "
            "and Digital (Komdigi) reported that more than 2.1 million online gambling "
            "contents have been blocked, supported by the SAMAN content moderation system.\n\n"
            "Online gambling can quickly harm household savings and family well-being. "
            "Promoters often hide gambling links inside social media comments, short "
            "videos, or messages promising easy cash prizes.\n\n"
            "Prevention Tips:\n"
            "- Ignore messages, comments, or ads promising quick winnings or free bonuses.\n"
            "- Do not tap shortened or unfamiliar links shared in chat groups.\n"
            "- Never transfer money or register bank details on gambling websites.\n"
            "- Report suspicious gambling links through the official portal at aduankonten.id."
        ),
        "source_name": "Komdigi",
        "source_url": (
            "https://www.komdigi.go.id/berita/siaran-pers/"
            "saman-siap-operasi-penuh-oktober-21-juta-konten-judol-sudah-ditindak"
        ),
        "published_at": "2025-09-17",
    },
]

has_seeded_on_startup = False

detail_placeholder_template = """
{% extends "base.html" %}

{% block title %}
{{ article.title }} - Sahabat Lansia
{% endblock %}

{% block extra_css %}
<link rel="stylesheet" href="{{ url_for('static', filename='css/news.css') }}">
{% endblock %}

{% block content %}
<div class="news_page">
    <div class="news_nav_row">
        <a class="news_btn_back" href="{{ url_for('news.index') }}">
            &larr; Back to News &amp; Safety
        </a>
    </div>

    <article class="news_card">
        <div class="news_badge_row">
            <span class="news_badge {{ article.category_badge_class }}">
                {{ article.category_label }}
            </span>
        </div>

        <h1 class="news_title">{{ article.title }}</h1>

        <p class="news_card_meta">
            Source: {{ article.source_name }} &bull; {{ article.formatted_date }}
        </p>

        <p class="news_placeholder_note">
            The full article page is coming soon. Please return to the News &amp; Safety list to browse other safety updates.
        </p>

        <a class="news_btn_primary" href="{{ url_for('news.index') }}">
            &larr; Back to News &amp; Safety
        </a>
    </article>
</div>
{% endblock %}
"""


def get_fallback_db_path():
    """Resolve instance/sahabat_lansia.db when database.py is not yet present."""
    if has_app_context():
        instance_dir = current_app.instance_path
    else:
        base_dir = os.path.dirname(os.path.abspath(__file__))
        instance_dir = os.path.join(base_dir, "instance")

    os.makedirs(instance_dir, exist_ok=True)
    return os.path.join(instance_dir, "sahabat_lansia.db")


def get_db_connection():
    """Use Anggota 1's database.get_db() when available, otherwise connect safely."""
    try:
        from database import get_db

        conn = get_db()
        if conn.row_factory is None:
            conn.row_factory = sqlite3.Row

        managed_by_g = has_app_context() and any(
            value is conn for value in g.__dict__.values()
        )
        return conn, not managed_by_g
    except ImportError:
        conn = sqlite3.connect(get_fallback_db_path())
        conn.row_factory = sqlite3.Row
        return conn, True


def init_articles_table():
    """Create the articles table aligned with TECHNICAL_CONTRACT.md Section 5."""
    conn, should_close = get_db_connection()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS articles (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                summary TEXT NOT NULL,
                content TEXT NOT NULL,
                source_name TEXT NOT NULL,
                source_url TEXT NOT NULL,
                published_at TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()
    finally:
        if should_close:
            conn.close()


def seed_sample_articles():
    """Insert 3 verified starter articles only when the articles table is empty."""
    conn, should_close = get_db_connection()
    try:
        row = conn.execute("SELECT COUNT(*) AS article_count FROM articles").fetchone()
        article_count = row["article_count"] if row else 0

        if article_count == 0:
            for article in sample_articles:
                conn.execute(
                    """
                    INSERT INTO articles (
                        title,
                        category,
                        summary,
                        content,
                        source_name,
                        source_url,
                        published_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        article["title"],
                        article["category"],
                        article["summary"],
                        article["content"],
                        article["source_name"],
                        article["source_url"],
                        article["published_at"],
                    ),
                )
            conn.commit()
    finally:
        if should_close:
            conn.close()


def format_published_date(date_text):
    """Format YYYY-MM-DD into a clear, readable English date for elderly users."""
    try:
        parsed_date = datetime.strptime(date_text, "%Y-%m-%d")
        return f"{parsed_date.strftime('%B')} {parsed_date.day}, {parsed_date.year}"
    except (TypeError, ValueError):
        return date_text or ""


def build_article_view(row):
    """Map a SQLite article row to template-friendly dictionary fields."""
    category_key = row["category"]
    meta = category_meta.get(category_key, category_meta["keamanan"])
    return {
        "id": row["id"],
        "title": row["title"],
        "category": category_key,
        "category_label": meta["label"],
        "category_badge_class": meta["badge_class"],
        "summary": row["summary"],
        "source_name": row["source_name"],
        "published_at": row["published_at"],
        "formatted_date": format_published_date(row["published_at"]),
    }


@news_bp.before_request
def prepare_articles_storage():
    """Ensure the articles table exists and seed starter rows once if empty."""
    global has_seeded_on_startup
    init_articles_table()
    if not has_seeded_on_startup:
        seed_sample_articles()
        has_seeded_on_startup = True


@news_bp.route("/")
@login_required
def index():
    """Display the curated News & Safety article list ordered newest first."""
    conn, should_close = get_db_connection()
    try:
        rows = conn.execute(
            """
            SELECT
                id,
                title,
                category,
                summary,
                source_name,
                published_at
            FROM articles
            ORDER BY id DESC
            """
        ).fetchall()
    finally:
        if should_close:
            conn.close()

    news_list = [build_article_view(row) for row in rows]
    return render_template("news/index.html", news_list=news_list)


@news_bp.route("/<int:article_id>")
@login_required
def detail(article_id):
    """Safe Commit 1 placeholder for individual article detail links."""
    conn, should_close = get_db_connection()
    try:
        row = conn.execute(
            """
            SELECT
                id,
                title,
                category,
                summary,
                source_name,
                published_at
            FROM articles
            WHERE id = ?
            """,
            (article_id,),
        ).fetchone()
    finally:
        if should_close:
            conn.close()

    if row is None:
        abort(404)

    article = build_article_view(row)
    return render_template_string(detail_placeholder_template, article=article)
