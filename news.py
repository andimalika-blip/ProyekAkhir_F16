from datetime import datetime
import os
import re
import sqlite3

from flask import (
    Blueprint,
    current_app,
    flash,
    g,
    get_flashed_messages,
    has_app_context,
    redirect,
    render_template,
    request,
    url_for,
)

from auth import login_required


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


def collect_notice_messages():
    """Read Flask flash messages safely without failing before SECRET_KEY is set."""
    messages = []
    if has_app_context() and current_app.secret_key:
        messages.extend(get_flashed_messages(with_categories=True))

    if not messages and request.args.get("notice") == "not_found":
        messages.append(("warning", "Article not found."))

    return messages



@news_bp.before_request
def prepare_articles_storage():
    """Initialize article storage and insert missing articles."""
    init_articles_table()
    seed_sample_articles()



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
            flash("Article not found.", "warning")
            return redirect(url_for("news.index"))
        return redirect(url_for("news.index", notice="not_found"))

    article = build_article_view(row)
    return render_template("news/detail.html", article=article)
