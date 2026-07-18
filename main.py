import sqlite3
import urllib.request
import json
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

app = FastAPI(title="Quote Generator with History")
templates = Jinja2Templates(directory="templates")

DB_FILE = "quotes.db"

def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS quote_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            quote TEXT NOT NULL,
            author TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

init_db()

@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    return templates.TemplateResponse(request=request, name="index.html")

@app.post("/api/quote/generate")
async def generate_quote():
    try:
        url = "https://dummyjson.com/quotes/random"
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        
        with urllib.request.urlopen(req) as response:
            data = json.loads(response.read().decode())
            
        quote_text = data.get("quote")
        author_text = data.get("author")
        
        if not quote_text or not author_text:
            raise HTTPException(status_code=502, detail="Invalid data structure from external API")
            
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO quote_history (quote, author) VALUES (?, ?)", 
            (quote_text, author_text)
        )
        conn.commit()
        
        cursor.execute("SELECT * FROM quote_history WHERE id = ?", (cursor.lastrowid,))
        saved_quote = dict(cursor.fetchone())
        conn.close()
        
        return saved_quote
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/quote/history")
async def get_history():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM quote_history ORDER BY timestamp DESC")
    history = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return history