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

category_order = ("scam", "judol", "keamanan")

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
        "label": "How to Protect Yourself tips",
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
        "title": "Beware of Fake Invitations and Malicious APK Files",
        "category": "scam",
        "summary": (
            "Fake wedding invitations and delivery messages "
            "may contain dangerous Android application files."
        ),
        "content": (
            "Bank Indonesia warns that scammers may send "
            "dangerous APK files disguised as wedding invitations "
            "or package delivery notifications.\n\n"
            "An APK is a file used to install an Android application. "
            "Installing an unknown APK may put your personal "
            "information and financial accounts at risk.\n\n"
            "Prevention Tips:\n"
            "- Do not install APK files received through messages.\n"
            "- Download applications from the official Google Play Store.\n"
            "- Confirm unexpected invitations with the sender directly.\n"
            "- Contact your bank if you suspect your account is at risk.\n"
            "- Ask a trusted family member if you are unsure."
        ),
        "source_name": "Bank Indonesia",
        "source_url": (
            "https://www.bi.go.id/id/publikasi/ruang-media/"
            "cerita-bi/pages/modus-penipuan-online-apk.aspx"
        ),
        "published_at": "2023-02-01",
    },
    {
        "title": "Do Not Fall for Fake Prize Scams",
        "category": "scam",
        "summary": (
            "Be careful when someone promises a prize "
            "but asks you to pay money first."
        ),
        "content": (
            "OJK warns the public about scammers who pretend "
            "to offer prizes on behalf of the financial authority.\n\n"
            "OJK does not ask people to send money to receive "
            "a giveaway prize. An unexpected prize message "
            "asking for payment should be treated with caution.\n\n"
            "Prevention Tips:\n"
            "- Do not transfer money to claim an unexpected prize.\n"
            "- Do not share your banking information.\n"
            "- Check the announcement through official channels.\n"
            "- Ignore messages that pressure you to act quickly.\n"
            "- Ask someone you trust before making a payment."
        ),
        "source_name": "OJK",
        "source_url": (
            "https://ojk.go.id/id/berita-dan-kegiatan/info-terkini/Pages/"
            "Wajib-Tahu-OJK-Tidak-Pernah-Meminta-Dana-untuk-Pencairan-Hadiah.aspx"
        ),
        "published_at": "2024-03-26",
    },
    {
        "title": "The Risks of Online Gambling for Your Family",
        "category": "judol",
        "summary": (
            "Online gambling can cause financial losses, "
            "debt, and serious family problems."
        ),
        "content": (
            "Indonesia's Ministry of Communication and Informatics "
            "warns that online gambling is not a reliable way "
            "to earn money.\n\n"
            "People who gamble may lose their savings, develop "
            "debt, and experience difficulties in their family life. "
            "Trying to recover lost money by gambling again "
            "can make the situation worse.\n\n"
            "Prevention Tips:\n"
            "- Do not use household savings for gambling.\n"
            "- Avoid websites and groups that encourage gambling.\n"
            "- Spend your time on healthy and productive activities.\n"
            "- Talk to a trusted family member if you need support.\n"
            "- Seek professional help if you find it difficult to stop."
        ),
        "source_name": "Kominfo",
        "source_url": (
            "https://www.komdigi.go.id/berita/pengumuman/detail/"
            "hindari-jerat-judi-online-menteri-budi-arie-sarankan-empat-langkah"
        ),
        "published_at": "2024-10-04",
    },
    {
        "title": "Beware of Fake Bank Messages",
        "category": "scam",
        "summary": (
            "Scammers may pretend to be your bank "
            "and send messages containing dangerous links."
        ),
        "content": (
            "OJK warns that fake SMS messages may appear "
            "to come from a legitimate bank.\n\n"
            "These messages may mention suspicious transactions, "
            "special offers, or prize announcements. They may "
            "include links designed to steal personal information "
            "or gain access to your money.\n\n"
            "Prevention Tips:\n"
            "- Do not open suspicious links in text messages.\n"
            "- Open your official banking application directly.\n"
            "- Never share your banking PIN or OTP code.\n"
            "- Contact your bank using its official phone number.\n"
            "- Report unexpected transactions to your bank immediately."
        ),
        "source_name": "OJK",
        "source_url": (
            "https://ojk.go.id/id/berita-dan-kegiatan/info-terkini/Pages/"
            "Waspada-Penipuan-Mengatasnamakan-Bank-melalui-SMS.aspx"
        ),
        "published_at": "2025-03-05",
    },
    {
        "title": "Recognize and Avoid Online Gambling Promotions",
        "category": "judol",
        "summary": (
            "Online gambling promotions can appear "
            "in social media comments and suspicious links."
        ),
        "content": (
            "Komdigi has reported organized attempts to spread "
            "online gambling advertisements through social "
            "media comment sections.\n\n"
            "Some promotional messages are posted automatically "
            "by computer programs. Seeing the same advertisement "
            "many times does not mean that it is safe or trustworthy.\n\n"
            "Prevention Tips:\n"
            "- Ignore comments promoting gambling websites.\n"
            "- Do not open links promising quick winnings.\n"
            "- Do not share gambling advertisements with friends.\n"
            "- Block accounts that repeatedly send gambling promotions.\n"
            "- Use the platform's reporting feature for suspicious content."
        ),
        "source_name": "Komdigi",
        "source_url": (
            "https://portal.komdigi.go.id/kanal-publik/"
            "berita-kini/10352"
        ),
        "published_at": "2026-06-29",
    },
    {
        "title": "Protect Your PIN, OTP Codes, and Passwords from Phishing",
        "category": "keamanan",
        "summary": (
            "Keep your PIN, passwords, and verification "
            "codes private to protect your financial accounts."
        ),
        "content": (
            "OJK and Satgas PASTI remind the public to protect "
            "personal information and financial account details.\n\n"
            "Scammers may contact you unexpectedly and ask "
            "for sensitive information or access to your device. "
            "An OTP is a temporary verification code that "
            "helps protect your account.\n\n"
            "Prevention Tips:\n"
            "- Never tell another person your PIN or OTP code.\n"
            "- Keep your passwords private.\n"
            "- Do not give strangers remote access to your phone.\n"
            "- Verify requests through official service channels.\n"
            "- Contact your bank if you suspect your account is compromised."
        ),
        "source_name": "OJK",
        "source_url": (
            "https://ojk.go.id/id/berita-dan-kegiatan/info-terkini/Pages/"
            "Satgas-PASTI-Terima-25-Ribu-Pengaduan-Aktivitas-Keuangan-Ilegal-"
            "dan-IASC-Berhasil-Blokir-Dana-Terkait-Scam-Rp-724-Miliar.aspx"
        ),
        "published_at": "2026-09-01",
    },
]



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
    """Synchronize curated articles without deleting user data."""

    conn, should_close = get_db_connection()

    legacy_titles = {
        "Beware of Fake Websites Impersonating OJK Anti-Scam Services":
            "The Risks of Online Gambling for Your Family",

        "Komdigi Acts Against 2.1 Million Online Gambling Contents":
            "Recognize and Avoid Online Gambling Promotions",
    }

    try:
        conn.execute("BEGIN IMMEDIATE")

        # Migrate the two revised starter articles.
        for old_title, new_title in legacy_titles.items():
            conn.execute(
                """
                UPDATE articles
                SET title = ?
                WHERE title = ?
                AND NOT EXISTS (
                    SELECT 1
                    FROM articles
                    WHERE title = ?
                )
                """,
                (new_title, old_title, new_title),
            )

        # Update existing articles or insert missing articles.
        for article in sample_articles:

            existing_article = conn.execute(
                """
                SELECT id
                FROM articles
                WHERE title = ?
                """,
                (article["title"],),
            ).fetchone()

            article_values = (
                article["category"],
                article["summary"],
                article["content"],
                article["source_name"],
                article["source_url"],
                article["published_at"],
            )

            if existing_article is None:
                conn.execute(
                    """
                    INSERT INTO articles (
                        category,
                        summary,
                        content,
                        source_name,
                        source_url,
                        published_at,
                        title
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    article_values + (article["title"],),
                )

            else:
                conn.execute(
                    """
                    UPDATE articles
                    SET category = ?,
                        summary = ?,
                        content = ?,
                        source_name = ?,
                        source_url = ?,
                        published_at = ?
                    WHERE id = ?
                    """,
                    article_values + (existing_article["id"],),
                )

        conn.commit()

    except Exception:
        conn.rollback()
        raise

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


def group_articles_by_category(articles, selected_category="all"):
    """Group article view dictionaries in canonical Scam / Gambling / Safety order."""
    keys = (
        category_order
        if selected_category == "all"
        else (selected_category,)
    )
    sections_by_key = {}
    ordered_sections = []

    for key in keys:
        if key not in category_meta:
            continue
        items = [item for item in articles if item["category"] == key]
        section = {
            "key": key,
            "label": category_meta[key]["label"],
            "articles": items,
        }
        sections_by_key[key] = section
        if items:
            ordered_sections.append(section)

    return ordered_sections, sections_by_key


def collect_notice_messages():
    """Return the fallback notice used only when no SECRET_KEY is configured.

    Regular flash messages are already rendered by base.html, so they are not
    collected here (that would display them twice).
    """
    if request.args.get("notice") == "not_found":
        return [("error", "Article not found.")]
    return []



seeded_databases = set()


def get_active_db_identity():
    """Return (resolved_path, inode) for the active SQLite database file."""
    if has_app_context() and current_app.config.get("DATABASE"):
        db_path = os.path.abspath(current_app.config["DATABASE"])
    else:
        db_path = os.path.abspath(get_fallback_db_path())

    try:
        inode = os.stat(db_path).st_ino
    except OSError:
        inode = None
    return (db_path, inode)


@news_bp.before_request
def prepare_articles_storage():
    """Initialize article storage and synchronize starter articles once per DB."""
    init_articles_table()
    db_identity = get_active_db_identity()
    if db_identity not in seeded_databases:
        seed_sample_articles()
        seeded_databases.add(db_identity)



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
    news_sections, sections_by_key = group_articles_by_category(
        news_list,
        selected_category,
    )
    flash_messages = collect_notice_messages()

    return render_template(
        "news/index.html",
        news_list=news_list,
        news_sections=news_sections,
        sections_by_key=sections_by_key,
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
    article_sections, _ = group_articles_by_category(articles, "all")
    return render_template(
        "news/admin.html",
        articles=articles,
        article_sections=article_sections,
    )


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
