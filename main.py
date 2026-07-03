import sqlite3
from pathlib import Path

import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "bestsellers.db"
CSV_PATH = BASE_DIR / "bestsellers.csv"
WEB_DIR = BASE_DIR / "web"

app = FastAPI(title="Amazon Bestsellers Analyzer", version="1.0.0")
app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")


REQUIRED_COLUMNS = [
    "Name",
    "Author",
    "User Rating",
    "Reviews",
    "Price",
    "Year",
    "Genre",
]


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def bootstrap_database() -> None:
    if not CSV_PATH.exists():
        raise FileNotFoundError(f"CSV nao encontrado em: {CSV_PATH}")

    df = pd.read_csv(CSV_PATH)
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Colunas ausentes no CSV: {', '.join(missing)}")

    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS books (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            author TEXT NOT NULL,
            user_rating REAL NOT NULL,
            reviews INTEGER NOT NULL,
            price REAL NOT NULL,
            year INTEGER NOT NULL,
            genre TEXT NOT NULL
        )
        """
    )

    # Mantem o banco sincronizado com o CSV local a cada execucao.
    cur.execute("DELETE FROM books")

    records = [
        (
            row["Name"],
            row["Author"],
            float(row["User Rating"]),
            int(row["Reviews"]),
            float(row["Price"]),
            int(row["Year"]),
            row["Genre"],
        )
        for _, row in df.iterrows()
    ]

    cur.executemany(
        """
        INSERT INTO books (name, author, user_rating, reviews, price, year, genre)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        records,
    )

    conn.commit()
    conn.close()


@app.on_event("startup")
def on_startup() -> None:
    bootstrap_database()


@app.get("/")
def index() -> FileResponse:
    return FileResponse(WEB_DIR / "index.html")


@app.get("/api/overview")
def api_overview() -> dict:
    conn = get_connection()
    cur = conn.cursor()

    row = cur.execute(
        """
        SELECT
            COUNT(*) AS total,
            MIN(year) AS min_year,
            MAX(year) AS max_year,
            AVG(user_rating) AS avg_rating,
            AVG(price) AS avg_price,
            AVG(reviews) AS avg_reviews
        FROM books
        """
    ).fetchone()

    genres = [
        item[0]
        for item in cur.execute("SELECT DISTINCT genre FROM books ORDER BY genre").fetchall()
    ]

    conn.close()

    if row["total"] == 0:
        raise HTTPException(status_code=404, detail="Nenhum livro encontrado no banco")

    return {
        "total": row["total"],
        "periodo": f"{row['min_year']} - {row['max_year']}",
        "avaliacao_media": round(row["avg_rating"], 2),
        "preco_medio": round(row["avg_price"], 2),
        "reviews_medios": int(round(row["avg_reviews"])),
        "generos": genres,
    }


@app.get("/api/top-authors")
def api_top_authors(limit: int = 10) -> dict:
    conn = get_connection()
    cur = conn.cursor()
    rows = cur.execute(
        """
        SELECT author, COUNT(*) AS total
        FROM books
        GROUP BY author
        ORDER BY total DESC, author ASC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()
    conn.close()

    return {
        "labels": [row["author"] for row in rows],
        "values": [row["total"] for row in rows],
    }


@app.get("/api/genre-analysis")
def api_genre_analysis() -> dict:
    conn = get_connection()
    cur = conn.cursor()
    rows = cur.execute(
        """
        SELECT
            genre,
            COUNT(*) AS quantidade,
            AVG(user_rating) AS avaliacao_media,
            AVG(price) AS preco_medio,
            AVG(reviews) AS reviews_medios
        FROM books
        GROUP BY genre
        ORDER BY genre
        """
    ).fetchall()
    conn.close()

    return {
        "genres": [row["genre"] for row in rows],
        "quantidade": [row["quantidade"] for row in rows],
        "avaliacao_media": [round(row["avaliacao_media"], 2) for row in rows],
        "preco_medio": [round(row["preco_medio"], 2) for row in rows],
        "reviews_medios": [int(round(row["reviews_medios"])) for row in rows],
    }


@app.get("/api/yearly-trend")
def api_yearly_trend() -> dict:
    conn = get_connection()
    cur = conn.cursor()
    rows = cur.execute(
        """
        SELECT
            year,
            COUNT(*) AS livros,
            AVG(user_rating) AS avaliacao_media,
            AVG(reviews) AS reviews_medios
        FROM books
        GROUP BY year
        ORDER BY year
        """
    ).fetchall()
    conn.close()

    return {
        "years": [row["year"] for row in rows],
        "livros": [row["livros"] for row in rows],
        "avaliacao_media": [round(row["avaliacao_media"], 2) for row in rows],
        "reviews_medios": [int(round(row["reviews_medios"])) for row in rows],
    }
