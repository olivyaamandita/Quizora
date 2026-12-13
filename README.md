# Quizora – Online Quiz Application

Quizora is a web-based quiz application developed using Python and Flask. This application allows users to register, log in, take quizzes, and review their quiz results.

## Features

- User registration and login.
- User dashboard.
- Multiple quiz categories.
- Three difficulty levels: Easy, Medium, and Hard.
- Randomized quiz questions.
- Quiz timer.
- Automatic score calculation.
- Quiz result and answer review.
- Recent quiz activity.

## Technologies Used

- **Python** – Main programming language.
- **Flask** – Web application framework.
- **PostgreSQL** – Database management system.
- **Neon** – Cloud PostgreSQL database provider.
- **HTML, CSS, JavaScript** – Frontend development.
- **Bootstrap** – User interface framework.

## Project Structure

```text
Quizora/
├── app.py
├── database.py
├── question.py
├── requirements.txt
├── templates/
├── static/
│   ├── css/
│   └── js/
└── README.md
```

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/olivyaamandita/Quizora.git
cd Quizora
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate the virtual environment on Windows:

```bash
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project directory:

```env
SECRET_KEY=your-secret-key
DATABASE_URL=your-postgresql-database-url
```

Replace the example values with your own configuration. Do not upload the `.env` file or share its contents publicly.

### 5. Run the Application

```bash
python app.py
```

Open the application in your browser:

```text
http://127.0.0.1:5000
```

## Database

Quizora uses PostgreSQL for storing user accounts, quiz sessions, and quiz attempt records.

The database connection is configured through the `DATABASE_URL` environment variable.

## Developer

**Developed by:** Olivya Amandita Putri

**Project:** Quizora – Online Quiz Application
