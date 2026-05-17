import sqlite3
import secrets

from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
import uvicorn

app = FastAPI()

DB = "shotme.db"

class URLInput(BaseModel):
    long_url: str


class URLUpdate(BaseModel):
    long_url: str


def init_db():
    conn = sqlite3.connect(DB)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS urls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            long_url TEXT NOT NULL,
            code TEXT UNIQUE NOT NULL,
            click_count INTEGER DEFAULT 0
        )
    """)
    conn.commit()
    conn.close()


init_db()

@app.post("/shorturl")
def shorten_url(url: URLInput):

    code = secrets.token_urlsafe(6)

    conn = sqlite3.connect(DB)
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO urls (long_url, code) VALUES (?, ?)",
        (url.long_url, code)
    )

    conn.commit()
    conn.close()

    return {"short_url": code}


@app.get("/stats/{code}")
def get_stats(code: str):

    conn = sqlite3.connect(DB)
    cursor = conn.cursor()

    cursor.execute(
        "SELECT long_url, click_count FROM urls WHERE code = ?",
        (code,)
    )

    result = cursor.fetchone()

    conn.close()

    if result is None:
        raise HTTPException(status_code=404, detail="Code not found")

    return {
        "code": code,
        "long_url": result[0],
        "click_count": result[1]
    }

@app.get("/{code}")
def redirect_url(code: str):

    conn = sqlite3.connect(DB)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT long_url FROM urls WHERE code = ?",
        (code,)
    )
    result = cursor.fetchone()
    conn.close()
    if result is None:
        raise HTTPException(status_code=404, detail = "Url not found")
    
    return RedirectResponse(url = result[0])


@app.put("/url/{code}")
def update_url(code: str, url: URLUpdate):

    conn = sqlite3.connect(DB)
    cursor = conn.cursor()

    cursor.execute(
        "SELECT id FROM urls WHERE code = ?",
        (code,)
    )

    result = cursor.fetchone()

    if result is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Code not found")

    cursor.execute(
        "UPDATE urls SET long_url = ? WHERE code = ?",
        (url.long_url, code)
    )

    conn.commit()
    conn.close()

    return {
        "message": "url updated successfully",
        "code": code,
        "new_url": url.long_url
    }
    
@app.delete("/url/{code}")
def delete_url(code: str):

    conn = sqlite3.connect(DB)
    cursor = conn.cursor()

    cursor.execute(
        "SELECT id FROM urls WHERE code = ?",
        (code,)
    )

    result = cursor.fetchone()

    if result is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Code not found")

    cursor.execute(
        "DELETE FROM urls WHERE code = ?",
        (code,)
    )

    conn.commit()
    conn.close()

    return {
        "message": "deleted the code successfully",
        "code": code
    }
    
if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)