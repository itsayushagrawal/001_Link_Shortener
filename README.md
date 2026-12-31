# URL Shortener

A lightweight URL shortener built using **Python, FastAPI and PostgreSQL**, featuring sequential short-code generation through Base62 encoding.

The application converts long URLs into compact, shareable links and redirects users to their original destinations.

**Live Demo:** [https://ayushlnk.vercel.app/](https://ayushlnk.vercel.app/)

## Features

- **Short URL Generation:** Converts long URLs into compact 4-character codes.
- **Base62 Encoding:** Uses digits, uppercase letters and lowercase letters to generate short codes.
- **Sequential ID Allocation:** Generates codes sequentially instead of randomly, avoiding random-code collisions.
- **Duplicate Detection:** Returns the existing short URL if the same URL has already been shortened.
- **URL Validation:** Accepts only valid HTTP and HTTPS URLs using Pydantic.
- **Instant Redirection:** Redirects users to their original destinations using HTTP 301.
- **Web Interface:** Simple browser-based interface to shorten and copy links.
- **Persistent Database:** Uses PostgreSQL hosted on Neon for persistent URL storage.
- **Concurrency Control:** Uses PostgreSQL advisory transaction locks to serialize short-code allocation.

## Tech Stack

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| FastAPI | Backend API framework |
| Psycopg 3 | PostgreSQL database connectivity |
| PostgreSQL | Database management |
| Neon | Managed PostgreSQL hosting |
| Pydantic | URL validation |
| HTML, CSS, JavaScript | Frontend |
| Vercel | Application deployment |

## How It Works

The application uses sequential database IDs and Base62 encoding to generate short URLs.

### 1. Base62 Encoding

The encoding alphabet consists of:

`0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz`

Each character represents one of 62 possible values.

With a fixed code length of 4 characters:

\[
62^4 = 14,776,336
\]

The application supports **14,776,335 usable short codes**, since ID generation starts at 1.

### 2. Sequential Code Generation

Instead of generating random codes, the application:

1. Checks whether the submitted URL already exists.
2. Acquires a PostgreSQL transaction-level advisory lock.
3. Retrieves the next available sequential database ID.
4. Encodes the ID into a 4-character Base62 string.
5. Stores the generated code alongside the original URL.
6. Releases the lock when the transaction completes.

Example:

| Database ID | Short Code |
|---:|---|
| 1 | 0001 |
| 2 | 0002 |
| 3 | 0003 |
| 10 | 000A |
| 61 | 000z |
| 62 | 0010 |

### 3. Duplicate URL Handling

Before generating a new code, the application checks whether the submitted URL already exists in the database.

If it does, the existing short URL is returned instead of creating another record.

### 4. URL Redirection

When someone accesses a shortened URL, the application:

1. Extracts the short code from the request.
2. Searches the PostgreSQL database for the corresponding original URL.
3. Returns an HTTP 301 redirect if the code exists.
4. Returns a 404 response if the code is not found.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Serves the web interface |
| POST | `/shorten` | Generates a shortened URL |
| GET | `/{code}` | Redirects to the original URL |

[API Documentation](https://ayushlnk.vercel.app/docs).

## Project Structure

```text
001_Link_Shortener/
│
├── main.py
├── requirements.txt
├── .gitignore
├── README.md
└── API_DOCUMENTATION.md
```


## Deployment Architecture

The application is deployed using Vercel and Neon.

| Component | Service | Responsibility |
|---|---|---|
| Source Code | GitHub | Version control and source code hosting |
| Backend | Vercel | FastAPI application hosting |
| Database | Neon | Managed PostgreSQL database |

The application connects to Neon through the `DATABASE_URL` environment variable.

## Database Schema

### Table: `links`

| Column | Type | Constraints | Description |
|---|---|---|---|
| id | BIGINT | PRIMARY KEY | Sequential numeric identifier |
| code | TEXT | UNIQUE, NOT NULL | Generated 4-character short code |
| long_url | TEXT | NOT NULL | Original URL |
| created_at | TIMESTAMPTZ | DEFAULT now() | Record creation timestamp |

An index is created on `long_url` to improve duplicate URL lookups.

## Future Improvements

- Add rate limiting to prevent API abuse.
- Introduce custom short codes.
- Add URL analytics and click tracking.
- Implement link expiration functionality.
- Add QR code generation.
- Introduce URL safety checks.

## Author

**Ayush Agrawal**
