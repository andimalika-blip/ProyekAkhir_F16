# SAHABAT LANSIA — TECHNICAL INTEGRATION CONTRACT V1.1

## 1. PROJECT INFORMATION

- Project Name: Sahabat Lansia
- Repository: ProyekAkhir_F16
- Repository URL: https://github.com/andimalika-blip/ProyekAkhir_F16
- Platform: Responsive Web Application
- Target User: Lansia di Indonesia
- Team Size: 3 Developers
- MVP Deadline: Jumat, 4 Desember 2026
- Project Status: Feature Freeze

### Technology Stack

- Python
- Flask
- SQLite
- HTML
- CSS
- JavaScript
- Jinja2
- JSON
- Git & GitHub

Gunakan dependencies yang tercantum pada requirements.txt.

## 2. MODULE ARCHITECTURE

Project menggunakan Flask Blueprints agar setiap anggota dapat mengembangkan modul masing-masing secara independen.

| Module | File | Blueprint Name | Blueprint Variable |
|---|---|---|---|
| Authentication | auth.py | auth | auth_bp |
| Learning Center | learning.py | learning | learning_bp |
| News Center | news.py | news | news_bp |

File app.py merupakan pusat aplikasi Flask dan bertanggung jawab mendaftarkan seluruh Blueprint.

Anggota 1 bertanggung jawab atas app.py.

Ketiga anggota wajib menggunakan satu aplikasi Flask dan satu repository bersama.

Jangan membuat aplikasi Flask tambahan secara terpisah.

## 3. URL ROUTES AND ENDPOINTS

| URL | Endpoint | HTTP Method |
|---|---|---|
| / | dashboard | GET |
| /login | auth.login | GET, POST |
| /register | auth.register | GET, POST |
| /logout | auth.logout | POST |
| /learning/ | learning.index | GET |
| /learning/app/<app_id> | learning.apps | GET |
| /learning/tutorial/<tutorial_id> | learning.detail | GET |
| /news/ | news.index | GET |
| /news/<int:article_id> | news.detail | GET |
| /news/admin | news.admin | GET |
| /news/admin/add | news.add | GET, POST |
| /news/admin/edit/<int:article_id> | news.edit | GET, POST |
| /news/admin/delete/<int:article_id> | news.delete | POST |

Gunakan URL prefix:
- Authentication: Tidak menggunakan prefix.
- Learning Center: /learning
- News Center: /news

Gunakan fungsi url_for() dari Flask untuk membuat tautan antarhalaman.

Route pengelolaan admin bersifat kondisional apabila waktu pengerjaan mencukupi.

## 4. AUTHENTICATION CONTRACT

Authentication System merupakan tanggung jawab Anggota 1.

Gunakan Flask session untuk menyimpan informasi pengguna yang sudah login.

Nama variabel session yang disepakati:

- session["user_id"]
- session["username"]
- session["role"]

Role pengguna:

- user: Pengguna biasa.
- admin: Pengelola berita.

Setiap pengguna yang melakukan registrasi otomatis memperoleh role user.

Pengguna tidak boleh memilih role admin melalui halaman register.

Anggota 1 menyediakan dua decorator melalui auth.py:

- login_required
- admin_required

Contoh penggunaan oleh anggota lain:

from auth import login_required, admin_required

Seluruh halaman Dashboard, Learning Center, dan News Center memerlukan login pada versi MVP.

Halaman pengelolaan berita hanya dapat diakses oleh admin.

Hak akses harus diverifikasi melalui backend, bukan hanya menyembunyikan tombol melalui HTML atau CSS.

Password wajib disimpan dalam bentuk hash menggunakan Werkzeug.

## 5. DATABASE CONTRACT

Database menggunakan SQLite melalui modul sqlite3 bawaan Python.

Lokasi database:

instance/sahabat_lansia.db

Fungsi koneksi database bersama:

get_db()

Fungsi tersebut disediakan melalui database.py oleh Anggota 1.

### Table: users

| Column | Data Type |
|---|---|
| id | INTEGER PRIMARY KEY |
| username | TEXT UNIQUE NOT NULL |
| password_hash | TEXT NOT NULL |
| role | TEXT NOT NULL DEFAULT 'user' |
| created_at | TEXT DEFAULT CURRENT_TIMESTAMP |

Tabel users merupakan tanggung jawab Anggota 1.

### Table: articles

| Column | Data Type |
|---|---|
| id | INTEGER PRIMARY KEY |
| title | TEXT NOT NULL |
| category | TEXT NOT NULL |
| summary | TEXT NOT NULL |
| content | TEXT NOT NULL |
| source_name | TEXT NOT NULL |
| source_url | TEXT NOT NULL |
| published_at | TEXT NOT NULL |
| created_at | TEXT DEFAULT CURRENT_TIMESTAMP |

Tabel articles merupakan tanggung jawab Anggota 3.

Anggota 3 harus berkoordinasi dengan Anggota 1 untuk proses inisialisasi tabel articles.

Kategori berita yang disepakati:

- scam
- judol
- keamanan

Gunakan parameterized SQL queries untuk operasi database.

Jangan menyimpan password dalam bentuk plaintext.

Jangan mengunggah database lokal ke GitHub.

## 6. LEARNING CENTER DATA CONTRACT

Learning Center merupakan tanggung jawab Anggota 2.

Data tutorial disimpan dalam:

data/tutorials.json

Format data yang disepakati:

```json
[
  {
    "id": "whatsapp",
    "name": "WhatsApp",
    "description": "Learn how to use WhatsApp.",
    "icon": "",
    "tutorials": [
      {
        "id": "whatsapp_send_message",
        "title": "How to Send a Message",
        "steps": [
          {
            "text": "Open WhatsApp.",
            "image": ""
          },
          {
            "text": "Select the contact you want to message.",
            "image": ""
          }
        ]
      }
    ]
  }
]
```

Ketentuan:

- Setiap aplikasi memiliki ID unik.
- Setiap tutorial memiliki ID unik.
- Setiap tutorial memiliki judul dan langkah-langkah.
- Image dan icon menggunakan path relatif terhadap folder static.
- String kosong berarti tidak menggunakan gambar.
- Gunakan reusable HTML template untuk menampilkan tutorial.
- Jangan membuat file HTML berbeda untuk setiap tutorial.

### Target Content

WhatsApp:
1. Mengirim pesan dan foto.
2. Melakukan video call.
3. Memblokir nomor mencurigakan.

YouTube:
1. Mencari video.
2. Mengatur tampilan video.
3. Subscribe channel.

Google Maps:
1. Mencari lokasi.
2. Mendapatkan petunjuk arah.
3. Membagikan lokasi.

Google Chrome:
1. Mencari informasi.
2. Membuka website.
3. Mengenali peringatan keamanan.

Total: 4 aplikasi dan 12 tutorial.

Gunakan Android sebagai perangkat referensi tutorial.

## 7. NEWS CENTER CONTENT CONTRACT

News Center merupakan tanggung jawab Anggota 3.

Target awal adalah enam artikel:

1. Penipuan undangan APK.
2. Penipuan mengatasnamakan bank.
3. Penipuan hadiah palsu.
4. Bahaya dan risiko judi online.
5. Mengenali promosi judi online.
6. Pentingnya menjaga PIN dan OTP.

Setiap artikel harus memiliki:

- Judul.
- Kategori.
- Ringkasan.
- Isi artikel.
- Nama sumber.
- URL sumber.
- Tanggal publikasi sumber.
- Rekomendasi tindakan pencegahan.

Gunakan sumber tepercaya seperti OJK, Komdigi, BSSN, dan kepolisian.

Jangan mengarang sumber, tanggal, atau informasi.

Berita dikurasi secara manual.

Tidak menggunakan API berita otomatis.

Jika waktu mencukupi, implementasikan halaman admin dengan operasi Create, Read, Update, dan Delete (CRUD).

## 8. SHARED HTML TEMPLATE

Seluruh halaman menggunakan template induk:

templates/base.html

Setiap halaman harus mewarisi base.html menggunakan Jinja2:

```html
{% extends "base.html" %}

{% block title %}
Judul Halaman
{% endblock %}

{% block extra_css %}
{% endblock %}

{% block content %}
Konten halaman
{% endblock %}

{% block extra_js %}
{% endblock %}
```

Nama Jinja2 block yang disepakati:

- title
- extra_css
- content
- extra_js

Anggota 1 menyediakan base.html.

Anggota 2 dan Anggota 3 tidak boleh mengubah base.html tanpa koordinasi.

## 9. UI/UX AND CSS CONTRACT

Global stylesheet:

static/css/style.css

Learning Center stylesheet:

static/css/learning.css

News Center stylesheet:

static/css/news.css

### Design Principles

- Mobile-first responsive design.
- Simple English suitable for elderly users.
- Ukuran tulisan besar dan mudah dibaca.
- Tombol besar dan mudah ditekan.
- Kontras warna yang jelas.
- Navigasi sederhana.
- Tampilan konsisten.

### Initial Color Palette

- Primary: #205E91
- Background: #F4F7FB
- Text: #17354D
- Card Background: #FFFFFF
- Border: #DBE4ED

Font utama: Arial, sans-serif.

Ukuran teks dasar: 18px.

Global CSS merupakan tanggung jawab Anggota 1.

Anggota 2 dan Anggota 3 dapat menambahkan CSS khusus untuk modul masing-masing.

Gunakan nama class CSS yang tidak menimbulkan konflik dengan modul lain.

## 10. PROJECT FOLDER STRUCTURE

```text
ProyekAkhir_F16/
├── app.py
├── auth.py
├── database.py
├── learning.py
├── news.py
├── requirements.txt
├── README.md
├── TECHNICAL_CONTRACT.md
├── .gitignore
│
├── data/
│   └── tutorials.json
│
├── instance/
│   └── sahabat_lansia.db
│
├── templates/
│   ├── base.html
│   ├── dashboard.html
│   ├── login.html
│   ├── register.html
│   │
│   ├── learning/
│   │   ├── apps.html
│   │   ├── index.html
│   │   └── detail.html
│   │
│   └── news/
│       ├── index.html
│       ├── detail.html
│       ├── admin.html
│       └── form.html
│
├── static/
│   ├── css/
│   │   ├── style.css
│   │   ├── learning.css
│   │   └── news.css
│   │
│   └── images/
│       ├── tutorials/
│       └── news/
│
└── tests/
    ├── test_auth.py
    ├── test_learning.py
    └── test_news.py
```

Struktur tersebut merupakan target akhir project.

Tidak semua file harus tersedia pada tahap fondasi.

Folder instance dan database lokal tidak diunggah ke GitHub.

## 11. FILE OWNERSHIP

### Anggota 1 — Authentication & Core System

Tanggung jawab file:

- app.py
- auth.py
- database.py
- templates/base.html
- templates/login.html
- templates/register.html
- templates/dashboard.html
- static/css/style.css
- tests/test_auth.py
- requirements.txt
- .gitignore
- README.md
- TECHNICAL_CONTRACT.md

### Anggota 2 — Application Learning Center

Tanggung jawab file:

- learning.py
- data/tutorials.json
- templates/learning/
- static/css/learning.css
- static/images/tutorials/
- tests/test_learning.py

### Anggota 3 — Curated News & Safety Center

Tanggung jawab file:

- news.py
- templates/news/
- static/css/news.css
- static/images/news/
- tests/test_news.py

Setiap anggota harus berkoordinasi sebelum mengubah file yang menjadi tanggung jawab anggota lain.

## 12. GITHUB WORKFLOW

Repository utama:

https://github.com/andimalika-blip/ProyekAkhir_F16

Main branch:

main

Initial setup branch:

setup/project-foundation

Feature branches:

- Anggota 1: feature/authentication
- Anggota 2: feature/learning-center
- Anggota 3: feature/news-center

Aturan:

1. Gunakan akun GitHub masing-masing.
2. Jangan mengembangkan fitur langsung di main.
3. Ambil perubahan terbaru sebelum membuat branch.
4. Commit setiap perubahan yang bermakna.
5. Push ke branch masing-masing.
6. Buat Pull Request.
7. Lakukan peer review.
8. Lakukan testing sebelum merge.
9. Buat branch baru dari main terbaru untuk pekerjaan berikutnya setelah merge.
10. Jangan menggunakan force push tanpa koordinasi.

### Commit Message Convention

Contoh:

- feat: add login page
- feat: implement tutorial navigation
- feat: add news category filter
- fix: resolve login validation error
- docs: update project README
- style: improve mobile layout
- test: add authentication tests
- chore: configure project dependencies

### Peer Review

- Anggota 1 mereview Anggota 2.
- Anggota 2 mereview Anggota 3.
- Anggota 3 mereview Anggota 1.

Kontribusi harus berasal dari pekerjaan nyata setiap anggota.

Jangan membuat commit kosong hanya untuk mengejar jumlah kontribusi.

## 13. SECURITY REQUIREMENTS

- Password hashing menggunakan Werkzeug.
- Gunakan parameterized SQL queries.
- Gunakan environment variable SECRET_KEY.
- Jangan menyimpan secret key di repository.
- Gunakan POST untuk logout dan perubahan data.
- Lindungi form POST dengan CSRF token.
- Gunakan autentikasi dan otorisasi untuk halaman admin.
- Jangan memberikan role admin kepada pengguna biasa.
- Jangan menampilkan informasi sensitif dalam error.
- Jangan menjalankan Flask debug mode pada server publik.

File dan folder yang harus diabaikan Git:

- .venv/
- venv/
- __pycache__/
- *.pyc
- instance/
- *.db
- *.sqlite
- *.sqlite3
- .env
- .pytest_cache/

## 14. DEVELOPMENT TIMELINE

### Rabu, 2 Desember 2026

- Project setup.
- Repository setup.
- Technical Integration Contract.
- Flask foundation.
- Shared HTML template.
- Handover kepada semua anggota.

### Kamis, 3 Desember 2026

- Authentication development.
- Learning Center development.
- News Center development.
- Commit dan push.
- Pull Request.
- Peer review.
- Integrasi awal.

### Jumat, 4 Desember 2026

- Integrasi final.
- Testing.
- Bug fixing.
- Finalisasi README.
- Pemeriksaan kontribusi GitHub.
- MVP release v1.0.0.

### Sabtu, 5 Desember 2026

Waktu cadangan atau optional enhancement apabila MVP sudah stabil.

Tidak boleh menambahkan fitur tambahan apabila MVP masih memiliki masalah.

## 15. FEATURE FREEZE

Tiga fitur utama:

1. Authentication System.
2. Application Learning Center.
3. Curated News & Safety Center.

Fitur yang ditunda:

- Learning progress.
- Bookmark.
- Pemeriksa link.
- Screen time reminder.
- Text-to-speech.
- Mobile JKN.
- AI chatbot.
- Pemblokiran aplikasi.
- Monitoring smartphone.
- Login Google.
- Berita otomatis.

Jangan menambahkan fitur di luar scope sebelum MVP selesai dan mendapat persetujuan Project Leader.

## 16. IMPLEMENTATION NOTES

Dokumen ini merupakan kontrak teknis, bukan bukti bahwa seluruh fungsi sudah diimplementasikan.

Pada tahap awal, beberapa route dan Blueprint masih berupa placeholder.

Authentication, database, session, login_required, admin_required, dan CSRF akan diimplementasikan pada tahap pengembangan berikutnya.

Anggota 2 dan Anggota 3 dapat mengembangkan template, konten, dan route secara paralel selama mengikuti kontrak ini.

Jangan mengasumsikan fungsi sudah tersedia sebelum memeriksa repository.

Jangan membuat sistem autentikasi terpisah.

Jika terdapat ketidaksesuaian kode dengan kontrak, komunikasikan kepada koordinator sebelum melakukan perubahan.

Setiap perubahan kontrak harus disepakati bersama dan dicatat di repository.

## 17. DEFINITION OF DONE

MVP dianggap selesai apabila:

- Register berfungsi.
- Login dan logout berfungsi.
- Password disimpan secara aman.
- Dashboard berfungsi.
- Proteksi halaman berfungsi.
- Empat aplikasi tutorial tersedia.
- Dua belas tutorial dapat diakses.
- Enam artikel terkurasi tersedia.
- Navigasi antarmodul berfungsi.
- Halaman admin terlindungi apabila diimplementasikan.
- Website responsif pada laptop dan smartphone.
- Tidak ada bug yang menghambat demonstrasi.
- README menjelaskan cara menjalankan project.
- Semua anggota memiliki kontribusi GitHub yang nyata.
- Semua anggota memahami modul masing-masing.

## 18. NAMING CONVENTION AND LANGUAGE STANDARD — V1.1

This section supersedes any conflicting naming and language requirements in previous sections and the Master Project Prompt.

### 18.1 Naming Convention

All custom identifiers created by team members must follow the snake_case naming convention.

This applies to:

- Python variables.
- Python functions.
- Python parameters.
- JavaScript variables and functions.
- Database table and column names.
- JSON keys.
- Custom file names.
- HTML IDs.
- CSS class names.

Correct examples:

- user_id
- user_name
- password_hash
- article_id
- tutorial_id
- is_logged_in
- get_user_data()
- create_article()
- login_required()
- admin_required()
- login_form
- feature_card
- news_container

Incorrect examples:

- userId
- userName
- passwordHash
- articleID
- getUserData()
- login-form
- feature-card

Framework-defined identifiers, built-in functions, standard configuration keys, and established external identifiers must retain their required naming conventions.

Examples of exceptions:

- Flask
- Blueprint
- SECRET_KEY
- document.getElementById()

Git branch names and URL paths retain the previously agreed conventions.

### 18.2 UI/UX Language

The entire user-facing interface must use English.

This includes:

- Page titles.
- Navigation menus.
- Buttons.
- Form labels.
- Input placeholders.
- Validation messages.
- Error messages.
- Success messages.
- Dashboard content.
- Tutorial titles and instructions.
- News titles and article content.
- Category labels.
- Admin interface.
- Confirmation messages.
- Footer text.

The HTML document language must be set to English using lang="en".

Use simple English, short sentences, clear instructions, and familiar terminology suitable for elderly users.

The product name remains Sahabat Lansia.

Original source names, official application names, and proper nouns must retain their original names.

### 18.3 Standard Interface Terminology

Use consistent terminology throughout the application:

- Home
- Log In
- Sign Up
- Log Out
- Username
- Password
- Confirm Password
- App Tutorials
- News & Safety
- Start Learning
- Read Articles
- Search Apps
- Previous
- Next
- Back
- Scam Alerts
- Online Gambling
- Digital Safety
- Admin Dashboard
- Add Article
- Edit Article
- Delete Article
- Save Changes
- Cancel

### 18.4 Scope and Compatibility

This revision does not change the frozen MVP scope, module responsibilities, architecture, database schema, or development deadline.

All team members must follow this revised standard.

All AI assistants must generate custom identifiers in snake_case and user-facing interface text in English.

Technical explanations provided to team members may remain in Indonesian.

Any conflicting instructions from previous documents are superseded by this revision.

END OF TECHNICAL INTEGRATION CONTRACT V1.1