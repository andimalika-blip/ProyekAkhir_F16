from datetime import datetime
import os
import re
import sqlite3

from flask import (
    Blueprint,
    current_app,
    flash,
    g,
    has_app_context,
    redirect,
    render_template,
    request,
    url_for,
)

from auth import admin_required, login_required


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

filter_categories = [
    {"value": "all", "label": "All"},
    {"value": "scam", "label": "Scam Alerts"},
    {"value": "judol", "label": "Online Gambling"},
    {"value": "keamanan", "label": "Digital Safety"},
]

allowed_category_values = {item["value"] for item in filter_categories}

# Categories an admin can assign to an article (everything except "all").
article_category_choices = [
    item for item in filter_categories if item["value"] != "all"
]

# Admin form fields: label, required flag, and maximum length.
article_form_fields = {
    "title": {"label": "Title", "required": True, "max_length": 200},
    "category": {"label": "Category", "required": True, "max_length": 20},
    "summary": {"label": "Summary", "required": True, "max_length": 300},
    "content": {"label": "Article content", "required": True, "max_length": 20000},
    "prevention_tips": {
        "label": "How to Stay Safe tips",
        "required": False,
        "max_length": 5000,
    },
    "source_name": {"label": "Source name", "required": True, "max_length": 100},
    "source_url": {"label": "Source link", "required": True, "max_length": 500},
    "published_at": {"label": "Publication date", "required": True, "max_length": 10},
}

prevention_marker_pattern = re.compile(r"(?im)^prevention tips:\s*$")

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


def split_article_content(content_text):
    """Separate main body paragraphs from the embedded Prevention Tips section."""
    if not content_text:
        return [], []

    marker_match = re.search(
        r"(?im)^prevention tips:\s*$",
        content_text,
    )
    if marker_match:
        body_raw = content_text[:marker_match.start()].strip()
        tips_raw = content_text[marker_match.end():].strip()
    else:
        body_raw = content_text.strip()
        tips_raw = ""

    body_paragraphs = [
        line.strip()
        for line in body_raw.splitlines()
        if line.strip()
    ]

    prevention_tips = []
    for line in tips_raw.splitlines():
        cleaned = line.strip()
        if not cleaned:
            continue
        cleaned = re.sub(r"^[-*\u2022]\s*", "", cleaned)
        if cleaned:
            prevention_tips.append(cleaned)

    return body_paragraphs, prevention_tips


def get_safe_source_url(url_text):
    """Allow only http(s) URLs for clickable external source links."""
    cleaned = (url_text or "").strip()
    if cleaned.startswith("https://") or cleaned.startswith("http://"):
        return cleaned
    return ""


def build_article_view(row):
    """Map a SQLite article row to template-friendly dictionary fields."""
    category_key = row["category"]
    meta = category_meta.get(category_key, category_meta["keamanan"])
    row_keys = row.keys()
    content_text = row["content"] if "content" in row_keys else ""
    source_url = row["source_url"] if "source_url" in row_keys else ""
    body_paragraphs, prevention_tips = split_article_content(content_text)

    return {
        "id": row["id"],
        "title": row["title"],
        "category": category_key,
        "category_label": meta["label"],
        "category_badge_class": meta["badge_class"],
        "summary": row["summary"],
        "content": content_text,
        "body_paragraphs": body_paragraphs,
        "prevention_tips": prevention_tips,
        "source_name": row["source_name"],
        "source_url": get_safe_source_url(source_url),
        "published_at": row["published_at"],
        "formatted_date": format_published_date(row["published_at"]),
    }


def collect_notice_messages():
    """Return the fallback notice used only when no SECRET_KEY is configured.

    Regular flash messages are already rendered by base.html, so they are not
    collected here (that would display them twice).
    """
    if request.args.get("notice") == "not_found":
        return [("error", "Article not found.")]
    return []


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
    """Display the curated News & Safety list with optional category filtering."""
    raw_category = request.args.get("category", "all").strip().lower()
    selected_category = (
        raw_category if raw_category in allowed_category_values else "all"
    )

    conn, should_close = get_db_connection()
    try:
        if selected_category == "all":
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
        else:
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
                WHERE category = ?
                ORDER BY id DESC
                """,
                (selected_category,),
            ).fetchall()
    finally:
        if should_close:
            conn.close()

    news_list = [build_article_view(row) for row in rows]
    flash_messages = collect_notice_messages()

    return render_template(
        "news/index.html",
        news_list=news_list,
        selected_category=selected_category,
        categories=filter_categories,
        flash_messages=flash_messages,
    )


@news_bp.route("/<int:article_id>")
@login_required
def detail(article_id):
    """Display the full curated article detail page or redirect cleanly if missing."""
    conn, should_close = get_db_connection()
    try:
        row = conn.execute(
            """
            SELECT
                id,
                title,
                category,
                summary,
                content,
                source_name,
                source_url,
                published_at,
                created_at
            FROM articles
            WHERE id = ?
            """,
            (article_id,),
        ).fetchone()
    finally:
        if should_close:
            conn.close()

    if row is None:
        if has_app_context() and current_app.secret_key:
            flash("Article not found.", "error")
            return redirect(url_for("news.index"))
        return redirect(url_for("news.index", notice="not_found"))

    article = build_article_view(row)
    return render_template("news/detail.html", article=article)


# ---------------------------------------------------------------------------
# Admin: manage articles (A3-05 access restriction, A3-06 add / edit / delete)
# Every admin route uses admin_required from auth.py: guests are sent to the
# login page and logged-in non-admin users receive 403 Access Denied.
# ---------------------------------------------------------------------------


def empty_article_form():
    """Return blank values for every admin form field."""
    return {field_name: "" for field_name in article_form_fields}


def article_row_to_form(row):
    """Convert a stored article into editable form values."""
    body_paragraphs, prevention_tips = split_article_content(row["content"])
    return {
        "title": row["title"],
        "category": row["category"],
        "summary": row["summary"],
        "content": "\n\n".join(body_paragraphs),
        "prevention_tips": "\n".join(prevention_tips),
        "source_name": row["source_name"],
        "source_url": row["source_url"],
        "published_at": row["published_at"],
    }


def read_article_form():
    """Read and trim submitted admin form values."""
    return {
        field_name: request.form.get(field_name, "").replace("\r\n", "\n").strip()
        for field_name in article_form_fields
    }


def validate_article_form(form):
    """Return a dictionary of field errors; an empty dictionary means valid."""
    errors = {}

    for field_name, rules in article_form_fields.items():
        value = form[field_name]
        if rules["required"] and not value:
            errors[field_name] = f"{rules['label']} is required."
        elif len(value) > rules["max_length"]:
            errors[field_name] = (
                f"{rules['label']} must not exceed {rules['max_length']} characters."
            )

    if "category" not in errors and form["category"] not in category_meta:
        errors["category"] = "Please choose a valid category."

    if "source_url" not in errors and not get_safe_source_url(form["source_url"]):
        errors["source_url"] = "Source link must start with https:// or http://."

    if "published_at" not in errors:
        try:
            parsed_date = datetime.strptime(form["published_at"], "%Y-%m-%d")
            form["published_at"] = parsed_date.strftime("%Y-%m-%d")
        except ValueError:
            errors["published_at"] = "Please enter a valid date."

    return errors


def build_stored_content(form):
    """Combine article content and prevention tips into the single content column."""
    body_paragraphs, embedded_tips = split_article_content(form["content"])
    body_text = "\n\n".join(body_paragraphs)

    tips = list(embedded_tips)
    for line in form["prevention_tips"].splitlines():
        cleaned = re.sub(r"^[-*]\s*", "", line.strip())
        if cleaned and cleaned not in tips:
            tips.append(cleaned)

    if tips:
        return body_text + "\n\nPrevention Tips:\n" + "\n".join(
            f"- {tip}" for tip in tips
        )
    return body_text


def fetch_article_row(article_id):
    """Return one full article row by id, or None."""
    conn, should_close = get_db_connection()
    try:
        return conn.execute(
            """
            SELECT
                id,
                title,
                category,
                summary,
                content,
                source_name,
                source_url,
                published_at
            FROM articles
            WHERE id = ?
            """,
            (article_id,),
        ).fetchone()
    finally:
        if should_close:
            conn.close()


def save_article(form, article_id=None):
    """Insert a new article or update an existing one. Returns True on success."""
    values = (
        form["title"],
        form["category"],
        form["summary"],
        build_stored_content(form),
        form["source_name"],
        form["source_url"],
        form["published_at"],
    )

    conn, should_close = get_db_connection()
    try:
        if article_id is None:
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
                values,
            )
        else:
            conn.execute(
                """
                UPDATE articles
                SET
                    title = ?,
                    category = ?,
                    summary = ?,
                    content = ?,
                    source_name = ?,
                    source_url = ?,
                    published_at = ?
                WHERE id = ?
                """,
                values + (article_id,),
            )
        conn.commit()
        return True
    except sqlite3.Error:
        conn.rollback()
        return False
    finally:
        if should_close:
            conn.close()


def render_article_form(form, errors, mode, form_action):
    """Render the shared add / edit form (status 400 when validation fails)."""
    status_code = 400 if errors else 200
    return render_template(
        "news/form.html",
        form=form,
        errors=errors,
        mode=mode,
        form_action=form_action,
        categories=article_category_choices,
    ), status_code


@news_bp.route("/admin")
@admin_required
def admin():
    """Admin list of all articles, newest first."""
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

    articles = [build_article_view(row) for row in rows]
    return render_template("news/admin.html", articles=articles)


# Both the contract routes (/admin/add, /admin/edit/<id>, /admin/delete/<id>)
# and the requested aliases (/admin/create, /admin/<id>/edit, /admin/<id>/delete)
# are registered on each view function so both URL conventions work seamlessly.
@news_bp.route("/admin/create", methods=["GET", "POST"])
@news_bp.route("/admin/add", methods=["GET", "POST"])
@admin_required
def add():
    """Show the empty article form and create a new article."""
    form_action = url_for("news.add")

    if request.method == "GET":
        return render_article_form(empty_article_form(), {}, "add", form_action)

    form = read_article_form()
    errors = validate_article_form(form)

    if not errors:
        if save_article(form):
            flash("Article added successfully.", "success")
            return redirect(url_for("news.admin"))
        errors["form"] = "The article could not be saved. Please try again."

    return render_article_form(form, errors, "add", form_action)


@news_bp.route("/admin/<int:article_id>/edit", methods=["GET", "POST"])
@news_bp.route("/admin/edit/<int:article_id>", methods=["GET", "POST"])
@admin_required
def edit(article_id):
    """Show the filled-in article form and update the article."""
    row = fetch_article_row(article_id)
    if row is None:
        flash("Article not found.", "error")
        return redirect(url_for("news.admin"))

    form_action = url_for("news.edit", article_id=article_id)

    if request.method == "GET":
        return render_article_form(article_row_to_form(row), {}, "edit", form_action)

    form = read_article_form()
    errors = validate_article_form(form)

    if not errors:
        if save_article(form, article_id):
            flash("Article updated successfully.", "success")
            return redirect(url_for("news.admin"))
        errors["form"] = "The article could not be saved. Please try again."

    return render_article_form(form, errors, "edit", form_action)


@news_bp.route("/admin/<int:article_id>/delete", methods=["POST"])
@news_bp.route("/admin/delete/<int:article_id>", methods=["POST"])
@admin_required
def delete(article_id):
    """Delete one article (POST only, protected by CSRF)."""
    conn, should_close = get_db_connection()
    try:
        cursor = conn.execute(
            "DELETE FROM articles WHERE id = ?",
            (article_id,),
        )
        conn.commit()
        deleted_count = cursor.rowcount
    finally:
        if should_close:
            conn.close()

    if deleted_count:
        flash("Article deleted successfully.", "success")
    else:
        flash("Article not found.", "error")
    return redirect(url_for("news.admin"))
