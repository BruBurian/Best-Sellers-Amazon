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


@app.get("/api/filters")
def api_filters() -> dict:
    conn = get_connection()
    cur = conn.cursor()

    years = [row[0] for row in cur.execute("SELECT DISTINCT year FROM books ORDER BY year DESC").fetchall()]
    genres = [row[0] for row in cur.execute("SELECT DISTINCT genre FROM books ORDER BY genre").fetchall()]
    authors = [row[0] for row in cur.execute("SELECT DISTINCT author FROM books ORDER BY author").fetchall()]

    conn.close()
    return {"years": years, "genres": genres, "authors": authors}


@app.get("/api/books")
def api_books(
    year: int = None,
    genre: str = None,
    author: str = None,
    search: str = None,
    sort: str = "name",
    page: int = 1,
    limit: int = 10,
) -> dict:
    conn = get_connection()
    cur = conn.cursor()

    query = "SELECT * FROM books WHERE 1=1"
    params = []

    if year:
        query += " AND year = ?"
        params.append(year)
    if genre:
        query += " AND genre = ?"
        params.append(genre)
    if author:
        query += " AND author = ?"
        params.append(author)
    if search:
        query += " AND (name LIKE ? OR author LIKE ?)"
        search_term = f"%{search}%"
        params.extend([search_term, search_term])

    # Contar total
    count_query = f"SELECT COUNT(*) AS total FROM ({query}) AS t"
    total = cur.execute(count_query, params).fetchone()["total"]

    # Ordenação
    sort_map = {"name": "name", "rating": "user_rating DESC", "reviews": "reviews DESC", "price": "price"}
    sort_col = sort_map.get(sort, "name")
    query += f" ORDER BY {sort_col}"

    # Paginação
    offset = (page - 1) * limit
    query += " LIMIT ? OFFSET ?"
    params.extend([limit, offset])

    rows = cur.execute(query, params).fetchall()
    conn.close()

    books = [
        {
            "name": row["name"],
            "author": row["author"],
            "rating": row["user_rating"],
            "reviews": row["reviews"],
            "price": row["price"],
            "year": row["year"],
            "genre": row["genre"],
        }
        for row in rows
    ]

    return {
        "books": books,
        "total": total,
        "page": page,
        "limit": limit,
        "pages": (total + limit - 1) // limit,
    }


@app.get("/api/kpis-smart")
def api_kpis_smart(year: int = None, genre: str = None, author: str = None) -> dict:
    conn = get_connection()
    cur = conn.cursor()

    # Filtro base
    query_where = "1=1"
    params = []

    if year:
        query_where += " AND year = ?"
        params.append(year)
    if genre:
        query_where += " AND genre = ?"
        params.append(genre)
    if author:
        query_where += " AND author = ?"
        params.append(author)

    # KPIs do período filtrado
    row = cur.execute(
        f"SELECT COUNT(*) AS total, AVG(user_rating) AS avg_rating, AVG(price) AS avg_price FROM books WHERE {query_where}",
        params,
    ).fetchone()

    # Comparação com ano anterior (se houver filtro de ano)
    delta_rating = None
    delta_price = None
    if year:
        prev_row = cur.execute(
            "SELECT AVG(user_rating) AS avg_rating, AVG(price) AS avg_price FROM books WHERE year = ?",
            [year - 1],
        ).fetchone()
        if prev_row and prev_row["avg_rating"]:
            delta_rating = round(
                ((row["avg_rating"] - prev_row["avg_rating"]) / prev_row["avg_rating"]) * 100, 2
            )
            delta_price = round(((row["avg_price"] - prev_row["avg_price"]) / prev_row["avg_price"]) * 100, 2)

    # Top autor do período
    top_author_row = cur.execute(
        f"SELECT author, COUNT(*) AS total FROM books WHERE {query_where} GROUP BY author ORDER BY total DESC LIMIT 1",
        params,
    ).fetchone()
    top_author = top_author_row["author"] if top_author_row else None
    top_author_count = top_author_row["total"] if top_author_row else 0

    # Faixa de preço mais comum
    price_range_row = cur.execute(
        f"SELECT ROUND(price / 5) * 5 AS price_range, COUNT(*) AS count FROM books WHERE {query_where} GROUP BY ROUND(price / 5) ORDER BY count DESC LIMIT 1",
        params,
    ).fetchone()
    price_range = (
        f"${int(price_range_row['price_range'])} - ${int(price_range_row['price_range']) + 5}"
        if price_range_row
        else "N/A"
    )
    price_range_count = price_range_row["count"] if price_range_row else 0

    conn.close()

    return {
        "total": row["total"],
        "avg_rating": round(row["avg_rating"], 2) if row["avg_rating"] else 0,
        "avg_price": round(row["avg_price"], 2) if row["avg_price"] else 0,
        "delta_rating_pct": delta_rating,
        "delta_price_pct": delta_price,
        "top_author": top_author,
        "top_author_count": top_author_count,
        "price_range": price_range,
        "price_range_count": price_range_count,
    }
