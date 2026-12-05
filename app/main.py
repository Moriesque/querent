import time
from decimal import Decimal

import psycopg
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from . import answer, config, llm, ratelimit, sql_guard

app = FastAPI(title="Querent", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_methods=["GET", "POST"],
    allow_headers=["content-type"],
    expose_headers=["Retry-After", "X-RateLimit-Limit-Hour", "X-RateLimit-Remaining-Hour", "X-RateLimit-Remaining-Day"],
)


class Ask(BaseModel):
    question: str = Field(min_length=3, max_length=config.MAX_QUESTION_CHARS)


def client_ip(request: Request) -> str:
    # Behind Render/Fly the real client is the first X-Forwarded-For entry.
    fwd = request.headers.get("x-forwarded-for")
    return fwd.split(",")[0].strip() if fwd else (request.client.host if request.client else "unknown")


def jsonable(v):
    if isinstance(v, Decimal):
        return float(v)
    if hasattr(v, "isoformat"):
        return v.isoformat()
    return v


@app.get("/health")
def health():
    return {"ok": True}


@app.get("/limits")
def limits():
    return {
        "per_hour": config.LIMIT_PER_HOUR,
        "per_day": config.LIMIT_PER_DAY,
        "global_per_day": config.GLOBAL_LIMIT_PER_DAY,
        "max_question_chars": config.MAX_QUESTION_CHARS,
        "max_rows": config.MAX_ROWS,
        "mode": llm.mode(),
    }


@app.post("/ask")
def ask(body: Ask, request: Request):
    key = ratelimit.client_key(client_ip(request))
    started = time.monotonic()
    with config.connect(config.DATABASE_URL, autocommit=True) as conn:
        verdict = ratelimit.check(conn, key)
        headers = {
            "X-RateLimit-Limit-Hour": str(config.LIMIT_PER_HOUR),
            "X-RateLimit-Remaining-Hour": str(max(0, verdict.hour_left - 1) if verdict.allowed else 0),
            "X-RateLimit-Remaining-Day": str(max(0, verdict.day_left - 1) if verdict.allowed else verdict.day_left),
        }
        if not verdict.allowed:
            headers["Retry-After"] = str(verdict.retry_after_s)
            return JSONResponse(status_code=429, headers=headers,
                                content={"error": verdict.reason, "retry_after_s": verdict.retry_after_s})

        sql = note = error = None
        layout, phrases = "table", []
        plan = None
        rows, columns = [], []
        try:
            plan = llm.get_writer().write(body.question)
            sql, note, layout, phrases = plan.sql, plan.note, plan.layout, plan.phrases
            if sql:
                safe = sql_guard.check(sql, config.MAX_ROWS)
                with config.connect(config.READER_DATABASE_URL) as ro:
                    cur = ro.execute(safe)
                    columns = [d.name for d in cur.description]
                    rows = [[jsonable(v) for v in r] for r in cur.fetchall()]
        except sql_guard.UnsafeSQL as e:
            error = str(e)
        except (llm.Refused, llm.ProviderUnavailable) as e:
            error = str(e)
        except psycopg.errors.QueryCanceled:
            error = "Query terlalu lama (lebih dari 3 detik)"
        except psycopg.Error as e:
            error = f"Query gagal: {e.diag.message_primary if e.diag else e}"

        latency = int((time.monotonic() - started) * 1000)
        conn.execute(
            """INSERT INTO app.request_log (client_key, question, sql_text, ok, error, latency_ms, input_tokens, output_tokens)
               VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
            (key, body.question, sql, error is None, error, latency,
             plan.input_tokens if plan else None, plan.output_tokens if plan else None),
        )

    return JSONResponse(headers=headers, status_code=200 if error is None else 422, content={
        "question": body.question, "sql": sql, "note": note, "phrases": phrases,
        **answer.shape(layout, columns, rows),
        "columns": columns, "rows": rows, "error": error, "latency_ms": latency,
    })
