# 🎬 MovieVerse - Your Ultimate Movie Review Destination

A professional, full-stack movie review web application built with **Python Flask**, **SQLite**, **Jinja2**, and **Vanilla JavaScript** with **Chart.js** analytics.

> **CSE Project - Semester Final** | Built with ❤️ by our team

---

## ✨ Features

### 🎥 Movie Management
- Browse, search, and filter movies by genre, language, year, rating
- Detailed movie pages with cast, trailer, description, platform info
- Netflix-style horizontal scrolling rows on homepage
- Movie comparison (up to 4 movies with radar charts)
- Similar movie recommendations

### 📝 Review System
- 5-category star ratings: Story, Acting, Direction, Music, Overall
- AI-powered sentiment analysis (Positive / Neutral / Negative)
- Like / Dislike reviews with real-time counts
- Favorite character selection per movie
- Character popularity voting with live bar charts
- Review sorting: Recent, Highest, Lowest, Most Liked

### 🏅 Badge & Leaderboard System
- **Weekly leaderboard** — top reviewers earn badges every Sunday
- 🥇 **Golden Badge** — #1 reviewer (glowing golden username)
- 🥈 **Silver Badge** — #2 reviewer (silver shimmer effect)
- 🥉 **Bronze Badge** — #3 reviewer (bronze styled username)
- Live countdown timer to next badge calculation
- Badge history tracking

### 👤 User System
- Registration with: username, email, phone, password, gender, age
- Login via username, email, or phone number
- Password strength meter with real-time validation
- Forgot password with token-based reset
- Profile pages with activity charts, genre preferences
- Avatar upload (JPG only)
- Watchlist & Favorites
- 4-step onboarding wizard for new users

### 🔐 Admin Panel
- Accessed by searching "admin" in the search bar
- Password-protected admin dashboard
- Full movie CRUD (Add, Edit, Delete with poster upload)
- Review moderation (Approve, Reject with reason, Delete)
- User management (search, view reviews, ban)
- Report management (view proof, take actions)
- Analytics dashboard with Chart.js visualizations
- Export reviews to Excel
- Badge recalculation trigger

### 📊 Analytics & Charts
- Monthly review trends (bar chart)
- Genre popularity (doughnut chart)
- Website growth (line chart)
- Rating distribution per movie (horizontal bar)
- Sentiment pie chart per movie
- User activity charts (weekly/monthly)
- Movie comparison radar chart

### 🌙 UI/UX Features
- Dark mode (default) with light mode toggle
- Responsive design (mobile, tablet, desktop)
- Login popup every 60 seconds for guests (with blur background)
- Animated star ratings, shimmer effects, particle backgrounds
- Scroll reveal animations, stagger animations
- Netflix-style movie card hover effects
- Real-time search autocomplete
- Multilingual support (English, Bengali, Hindi)

---

## 🛠️ Tech Stack

| Category | Technology |
|----------|-----------|
| Backend | Python 3, Flask |
| Database | SQLite3 |
| Frontend | HTML5, CSS3, Vanilla JavaScript |
| Templates | Jinja2 |
| Charts | Chart.js 4 |
| Data | Pandas, NumPy |
| Auth | SHA-256 Hashing, Sessions |

---

## 📁 Project Structure

```
MovieVerse/
├── app.py                    # Main entry point
├── config.py                 # Configuration
├── database.py               # Database setup & connection
├── data/
│   ├── translations.json     # Multilingual strings
│   └── sample_movies.py      # Sample data seeder
├── models/                   # Database models (7 files)
├── utils/                    # Helpers & utilities (6 files)
├── routes/                   # Route blueprints (10 files)
├── templates/
│   ├── base.html             # Master template
│   ├── index.html            # Homepage
│   ├── components/           # Reusable components (9 files)
│   ├── auth/                 # Login, Signup, Reset (4 files)
│   ├── movies/               # Movie pages (4 files)
│   ├── user/                 # User pages (6 files)
│   ├── admin/                # Admin panel (10 files)
│   ├── onboarding/           # Setup wizard (1 file)
│   └── pages/                # Leaderboard (1 file)
├── static/
│   ├── css/                  # Stylesheets (11 files)
│   ├── js/                   # JavaScript (15 files)
│   └── uploads/              # User uploads
│       ├── avatars/
│       ├── posters/
│       └── reports/
├── README.md
├── run.bat                   # Windows start script
└── run.sh                    # Linux/Mac start script
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- pip

### Installation

```bash
# 1. Clone or extract the project
cd MovieVerse

# 2. Install dependencies
pip install flask pandas numpy openpyxl

# 3. Initialize database and seed sample movies
flask init-db
flask seed

# 4. Set admin password
flask create-admin

# 5. Run the application
python app.py
```

### Access
- **Website:** http://127.0.0.1:5000
- **Admin Panel:** Search "admin" in navbar → click "Enter Admin Panel"

---

## 📝 Default Credentials

| Role | Access |
|------|--------|
| Admin | Search "admin" → Enter password set via `flask create-admin` |
| User | Register a new account |

---

## 🎯 Key Pages

| Page | URL |
|------|-----|
| Homepage | `/` |
| Movies | `/movies` |
| Movie Detail | `/movie/<id>` |
| Compare | `/compare` |
| Search | `/search?q=...` |
| Leaderboard | `/leaderboard` |
| Profile | `/profile/<username>` |
| Admin | `/admin` |

---

## 📊 Badge Calculation Logic

Badges are calculated every **Sunday at midnight**:
1. Count each user's reviews from the past 7 days
2. Rank users by review count
3. Top 3 receive: 🥇 Golden, 🥈 Silver, 🥉 Bronze
4. Their usernames get special visual effects site-wide
5. Badges reset weekly (history preserved)

---

## 👥 Team Members

| Name | Role |
|------|------|
| Member 1 | Lead Developer |
| Member 2 | Backend Developer |
| Member 3 | Frontend Developer |
| Member 4 | UI/UX Designer |
| Member 5 | Data & Testing |

---

## 📄 License

This project is created for educational purposes (CSE Semester Project).

© 2025 MovieVerse Team. All rights reserved.