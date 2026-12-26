# 🚆 Pune Metro System

A **Metro Ticketing System** built using **Flask (Python) and MySQL**.  
Users can issue metro cards, book metro tickets, and track ride history with **discounts for students**.

## 📜 Features
✅ **User Management**: Admin & Normal Users  
✅ **Metro Card System**: Regular (10% discount) & Student (25% discount)  
✅ **Ticket Booking**: Select stations & calculate fare dynamically  
✅ **Transaction Logging**: Tracks payments & fare deductions  
✅ **Ride History**: View past metro rides  

## 🏷️ Fare Calculation
₹10 for the next station  
₹15 for traveling 2 stations ahead  
₹20 for traveling 3 stations ahead  
₹25 for traveling 4 stations ahead  
₹30 for more than 5 stations  

Discounts:  
MITWPU Students: 25% discount  
Regular Card Holders: 10% discount  
Non-Card Holders: No discount  

---

## 📂 Tech Stack
- **Backend:** Flask (Python) 🐍  
- **Frontend:** HTML, CSS, JavaScript 🎨  
- **Database:** MySQL 🗄  

---

## 🔧 Installation & Setup

You need [Python](https://www.python.org/downloads/) 3.10 or newer.

### 1️⃣ Clone the Repository

```
git clone https://github.com/mjdotbot/MetroGo.git
cd MetroGo
```

### 2️⃣ Install Dependencies

**Windows**

```
python -m venv .venv
.venv\Scripts\python -m pip install -r backend/requirements.txt
```

**Mac or Linux**

```
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt
```

### 3️⃣ Set Up the Database

There's nothing to set up. MetroGo creates its own SQLite database the first time it starts.

To use MySQL instead, create an empty database, copy `backend/.env.example` to `backend/.env`, and set `DATABASE_URL` in it. The tables are created for you.

## 🚀 Running the Application

### 1. Start the Flask App

**Windows**

```
.venv\Scripts\python backend/app.py
```

**Mac or Linux**

```
.venv/bin/python backend/app.py
```

The first run prints the admin email and password in the terminal. Save them, because they're shown only once.

### 2. Open in Browser

http://127.0.0.1:5000

## 🖥 Pages in the App

| Page | URL | Description |
|---|---|---|
| Book a Ticket | `/` | Choose stations on the live metro map, see the route and fare, and book |
| Sign Up | `/signup.html` | Create a General or Student account |
| Log In | `/login.html` | Log in as a user or the admin |
| My Card | `/card.html` | Get a metro card, check the balance and top it up |
| My Rides | `/history.html` | See your past rides as tickets |
| Admin | `/admin.html` | See users, cards, tickets and total fares, and delete users (admin only) |

To try the 25% student discount, sign up as a Student with `student1@example.edu`.
