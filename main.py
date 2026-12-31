import os
import string

import psycopg

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import BaseModel, HttpUrl

DATABASE_URL = os.environ["DATABASE_URL"]
ALPHABET = string.digits + string.ascii_uppercase + string.ascii_lowercase
CODE_LENGTH = 4
MAX_ID = 62**CODE_LENGTH - 1


def encode(number):
    code = ""
    while number:
        number, remainder = divmod(number, 62)
        code = ALPHABET[remainder] + code
    return code.rjust(CODE_LENGTH, ALPHABET[0])

app = FastAPI()


def connect():
    # commits on success, rolls back on error, then closes
    return psycopg.connect(DATABASE_URL)


with connect() as db:
    db.execute(
        """CREATE TABLE IF NOT EXISTS links (
            id BIGINT PRIMARY KEY,
            code TEXT UNIQUE NOT NULL,
            long_url TEXT NOT NULL,
            created_at TIMESTAMPTZ DEFAULT now()
        )"""
    )
    db.execute("CREATE INDEX IF NOT EXISTS idx_long_url ON links (long_url)")


class Link(BaseModel):
    url: HttpUrl  # accepts only valid http/https links


@app.post("/shorten")
def shorten(link: Link, request: Request):
    url = str(link.url)
    with connect() as db:
        db.execute("SELECT pg_advisory_xact_lock(1)")  # one writer at a time
        row = db.execute("SELECT code FROM links WHERE long_url = %s", (url,)).fetchone()
        if row:  # already shortened, return the old link
            return {"short_url": f"{request.base_url}{row[0]}"}
        next_id = db.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM links").fetchone()[0]
        if next_id > MAX_ID:
            raise HTTPException(507, "All 4-character codes are used up")
        code = encode(next_id)
        db.execute(
            "INSERT INTO links (id, code, long_url) VALUES (%s, %s, %s)",
            (next_id, code, url),
        )
    return {"short_url": f"{request.base_url}{code}"}


PAGE = """<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Shorten a link</title>
<style>
  :root { color-scheme: light dark; }
  body { font-family: Verdana, sans-serif; max-width: 34rem; margin: 18vh auto; padding: 0 1rem; }
  h1 { font-size: 2.2rem; }
  form { display: flex; gap: .5rem; flex-wrap: wrap; }
  input { flex: 1 1 16rem; padding: .8rem; font: inherit; border: 2px solid #1d5c63; }
  button { padding: .8rem 1.2rem; font: inherit; background: #1d5c63; color: #fff; border: 0; cursor: pointer; }
  output { display: block; margin-top: 1.5rem; overflow-wrap: anywhere; }
</style>
<h1>Shorten a link</h1>
<form>
  <input type="url" placeholder="https://example.com/a/very/long/link" aria-label="Long link" required>
  <button>Shorten link</button>
</form>
<output></output>
<script>
  const form = document.querySelector("form"), out = document.querySelector("output");
  form.onsubmit = async (e) => {
    e.preventDefault();
    out.textContent = "Shortening...";
    try {
      const res = await fetch("/shorten", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url: form.querySelector("input").value }),
      });
      if (!res.ok) throw new Error();
      const { short_url } = await res.json();
      const a = document.createElement("a");
      a.href = a.textContent = short_url;
      const copy = document.createElement("button");
      copy.textContent = "Copy link";
      copy.onclick = async () => {
        await navigator.clipboard.writeText(short_url);
        copy.textContent = "Copied";
      };
      out.replaceChildren(a, " ", copy);
    } catch {
      out.textContent = "Couldn't shorten that. Check the link starts with http:// or https://";
    }
  };
</script>
</html>"""


@app.get("/", response_class=HTMLResponse)
def home():
    return PAGE


@app.get("/{code}")
def follow(code: str):
    with connect() as db:
        row = db.execute("SELECT long_url FROM links WHERE code = %s", (code,)).fetchone()
    if not row:
        raise HTTPException(404, "Short link not found")
    return RedirectResponse(row[0], status_code=301)
