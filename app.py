import os
import re
import unicodedata
import uuid
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any
from urllib.parse import quote

from dotenv import load_dotenv
from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from passlib.hash import pbkdf2_sha256
from starlette.middleware.sessions import SessionMiddleware

from curriculum_data import (
    build_10_tests,
    build_50_exercises,
    build_reading_exercises,
    build_writing_exercises,
)
from lekce_data import LEKCE_META, LISTENING_BANK, build_lekce_sets
from writing_dictation_data import WRITING_DICTATION_ITEMS

try:
    import psycopg
    from psycopg.rows import dict_row
except ImportError:  # pragma: no cover
    psycopg = None
    dict_row = None

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me")
IS_HTTPS = os.getenv("RENDER") == "true" or os.getenv("COOKIE_HTTPS", "").lower() in (
    "1",
    "true",
    "yes",
)

app = FastAPI(title="Čeština Expres")
app.add_middleware(
    SessionMiddleware,
    secret_key=SECRET_KEY,
    same_site="lax",
    https_only=IS_HTTPS,
)

static_dir = BASE_DIR / "static"
static_dir.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

CS_ACCENT_CHARS = r"áčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ"


def get_conn():
    if not DATABASE_URL or psycopg is None:
        raise RuntimeError("DATABASE_URL is not configured or psycopg is not installed.")
    return psycopg.connect(DATABASE_URL, row_factory=dict_row)


def current_user(request: Request) -> dict[str, Any] | None:
    user_id = request.session.get("user_id")
    if not user_id:
        return None
    try:
        with get_conn() as conn:
            row = conn.execute(
                "SELECT id, username, streak_count, last_study_date FROM profiles WHERE id = %s",
                (user_id,),
            ).fetchone()
            return dict(row) if row else None
    except Exception:
        return None


def safe_next(url: str | None) -> str:
    """Only allow paths on this site."""
    if url and url.startswith("/") and not url.startswith("//") and "\\" not in url:
        return url
    return "/"


def auth_context(request: Request, user: dict[str, Any] | None) -> dict[str, Any]:
    return {
        "request": request,
        "user": user,
        "active_nav": "",
        "err": request.query_params.get("err"),
        "open_auth": request.query_params.get("auth") == "1",
        "next_url": safe_next(request.query_params.get("next")),
    }


def login_redirect(path: str) -> RedirectResponse:
    return RedirectResponse(
        f"/?auth=1&err=need_login&next={quote(path, safe='')}", status_code=303
    )


def request_path_with_query(request: Request) -> str:
    full_path = request.url.path
    if request.url.query:
        full_path = f"{full_path}?{request.url.query}"
    return full_path


def touch_streak(conn, user_id: Any) -> None:
    conn.execute(
        """
        UPDATE profiles
        SET
            streak_count = CASE
                WHEN last_study_date = CURRENT_DATE THEN streak_count
                WHEN last_study_date = CURRENT_DATE - INTERVAL '1 day' THEN COALESCE(streak_count, 0) + 1
                ELSE 1
            END,
            last_study_date = CURRENT_DATE
        WHERE id = %s
        """,
        (user_id,),
    )


def load_words_from_db() -> list[dict[str, Any]]:
    if not DATABASE_URL or psycopg is None:
        return []
    try:
        with get_conn() as conn:
            rows = conn.execute(
                """
                SELECT
                    id, lekce, level, COALESCE(topic, 'General') AS topic,
                    word_cs, word_norm, part_of_speech, gender, meaning_en,
                    example_cs, example_en, audio_url
                FROM global_words
                ORDER BY lekce NULLS LAST, word_cs
                """
            ).fetchall()
            return [dict(r) for r in rows]
    except Exception as exc:
        print(f"[db] load words failed: {exc}")
        return []


def load_highlighted_ids(user: dict[str, Any] | None) -> set:
    if not user:
        return set()
    try:
        with get_conn() as conn:
            rows = conn.execute(
                "SELECT word_id FROM user_words WHERE user_id = %s AND is_highlighted",
                (user["id"],),
            ).fetchall()
            return {r["word_id"] for r in rows}
    except Exception as exc:
        print(f"[db] load highlights failed: {exc}")
        return set()


def load_familiar_ids(user: dict[str, Any] | None) -> set:
    """Words the user has highlighted or already seen in user_words."""
    if not user:
        return set()
    try:
        with get_conn() as conn:
            rows = conn.execute(
                """
                SELECT word_id
                FROM user_words
                WHERE user_id = %s
                  AND (COALESCE(is_highlighted, false) OR COALESCE(seen_count, 0) > 0)
                """,
                (user["id"],),
            ).fetchall()
            return {r["word_id"] for r in rows}
    except Exception as exc:
        print(f"[db] load familiar words failed: {exc}")
        return load_highlighted_ids(user)


def load_progress(user: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not user:
        return []
    try:
        with get_conn() as conn:
            return conn.execute(
                """
                SELECT lekce, drill_type, total_questions, best_score, is_completed
                FROM user_drill_progress WHERE user_id = %s
                """,
                (user["id"],),
            ).fetchall()
    except Exception as exc:
        print(f"[db] load progress failed: {exc}")
        return []


def normalize_writing_cs(text: str, strip_accents: bool = False) -> str:
    s = (text or "").strip().lower()
    s = re.sub(rf"[^\w\s{CS_ACCENT_CHARS}]", " ", s, flags=re.UNICODE)
    s = re.sub(r"\s+", " ", s).strip()
    if strip_accents:
        s = "".join(
            ch
            for ch in unicodedata.normalize("NFD", s)
            if unicodedata.category(ch) != "Mn"
        )
    return s


def diff_writing_words(expected: str, typed: str) -> list[dict[str, str]]:
    exp_words = normalize_writing_cs(expected).split()
    typ_words = normalize_writing_cs(typed).split()
    exp_plain = normalize_writing_cs(expected, strip_accents=True).split()
    typ_plain = normalize_writing_cs(typed, strip_accents=True).split()

    out: list[dict[str, str]] = []
    for i, exp_w in enumerate(exp_words):
        got_w = typ_words[i] if i < len(typ_words) else ""
        got_plain = typ_plain[i] if i < len(typ_plain) else ""
        exp_p = exp_plain[i] if i < len(exp_plain) else ""
        if got_w == exp_w:
            status = "exact"
        elif got_plain == exp_p and got_w:
            status = "accent_only"
        else:
            status = "wrong"
        out.append({"expected": exp_w, "typed": got_w or "—", "status": status})
    return out


def ensure_writing_table(conn) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS user_writing_dictation_attempts (
            id bigserial PRIMARY KEY,
            user_id uuid NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
            item_id text NOT NULL,
            cefr text NOT NULL,
            typed_text text NOT NULL,
            score_percent int4 NOT NULL,
            accent_score_percent int4 NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now()
        )
        """
    )


def ensure_practice_table(conn) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS user_practice_attempts (
            id bigserial PRIMARY KEY,
            user_id uuid NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
            area text NOT NULL,
            title text NOT NULL,
            correct int4 NOT NULL,
            total int4 NOT NULL,
            created_at timestamptz NOT NULL DEFAULT now()
        )
        """
    )


def save_practice(user_id, area: str, title: str, correct: int, total: int) -> None:
    try:
        with get_conn() as conn:
            ensure_practice_table(conn)
            touch_streak(conn, user_id)
            conn.execute(
                """
                INSERT INTO user_practice_attempts (user_id, area, title, correct, total)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (user_id, area, title[:120], correct, total),
            )
    except Exception as exc:
        print(f"[db] save practice failed: {exc}")


# ---------- Home & account ----------

@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    user = current_user(request)
    words = load_words_from_db()
    tests = build_10_tests(words)
    progress = load_progress(user)
    done = [p for p in progress if p["is_completed"]]

    ctx = auth_context(request, user)
    ctx.update({
        "active_nav": "home",
        "word_count": len(words),
        "highlighted_count": len(load_highlighted_ids(user)),
        "exercise_count": 50,
        "completed_exercises": sum(p["drill_type"] != "mock_test" for p in done),
        "test_count": len(tests),
        "completed_tests": sum(p["drill_type"] == "mock_test" for p in done),
    })
    return templates.TemplateResponse(request, "home.html", ctx)


@app.post("/auth")
def auth(
    request: Request,
    mode: str = Form(...),
    username: str = Form(...),
    password: str = Form(...),
    next_url: str = Form("/"),
):
    username = username.strip()
    target = safe_next(next_url)
    next_q = quote(target, safe="")

    with get_conn() as conn:
        row = conn.execute(
            "SELECT id, password_hash FROM profiles WHERE lower(username) = lower(%s)",
            (username,),
        ).fetchone()

        if mode == "register":
            if row:
                return RedirectResponse(f"/?auth=1&err=exists&next={next_q}", status_code=303)
            if not username or len(password) < 6:
                return RedirectResponse(f"/?auth=1&err=short&next={next_q}", status_code=303)
            user_id = str(uuid.uuid4())
            conn.execute(
                """
                INSERT INTO profiles (id, username, password_hash, streak_count)
                VALUES (%s, %s, %s, 0)
                """,
                (user_id, username, pbkdf2_sha256.hash(password)),
            )
        else:
            try:
                ok = bool(row) and pbkdf2_sha256.verify(password, row["password_hash"])
            except (ValueError, TypeError):
                ok = False
            if not ok:
                return RedirectResponse(f"/?auth=1&err=login&next={next_q}", status_code=303)
            user_id = str(row["id"])

    request.session.clear()
    request.session["user_id"] = user_id
    return RedirectResponse(target, status_code=303)


@app.post("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/", status_code=303)


# ---------- Vocabulary ----------

@app.get("/vocabulary", response_class=HTMLResponse)
def vocabulary(request: Request, topic: str = "all"):
    user = current_user(request)
    all_words = load_words_from_db()
    topics = sorted({w["topic"] for w in all_words})
    selected = topic if topic in topics else "all"
    words = [w for w in all_words if selected == "all" or w["topic"] == selected]

    ctx = auth_context(request, user)
    ctx.update({
        "active_nav": "vocabulary",
        "words": words,
        "total_words": len(all_words),
        "topics": topics,
        "selected_topic": selected,
        "highlighted_ids": load_highlighted_ids(user),
    })
    return templates.TemplateResponse(request, "vocabulary.html", ctx)


@app.post("/highlight/{word_id}")
def highlight(request: Request, word_id: uuid.UUID, next_url: str = Form("/vocabulary")):
    user = current_user(request)
    if not user:
        return login_redirect("/vocabulary")

    with get_conn() as conn:
        updated = conn.execute(
            """
            UPDATE user_words SET is_highlighted = NOT COALESCE(is_highlighted, false)
            WHERE user_id = %s AND word_id = %s
            """,
            (user["id"], word_id),
        ).rowcount
        if not updated:
            conn.execute(
                """
                INSERT INTO user_words (user_id, word_id, is_highlighted, seen_count, added_at)
                VALUES (%s, %s, true, 0, now())
                """,
                (user["id"], word_id),
            )
    return RedirectResponse(safe_next(next_url), status_code=303)


# ---------- Exercise & tests ----------

@app.get("/exercise", response_class=HTMLResponse)
def exercise(
    request: Request,
    track: str = "mixed",
    set_id: str = "1",
    level: str = "all",
):
    user = current_user(request)
    if not user:
        return login_redirect(request_path_with_query(request))

    track_key = track if track in ("mixed", "writing", "reading") else "mixed"
    lvl = level if level in ("easy", "medium", "advanced") else "all"

    words = load_words_from_db()
    familiar_ids = load_familiar_ids(user)

    exercises: list[dict[str, Any]] = []
    writing_items: list[dict[str, Any]] = []
    reading_items: list[dict[str, Any]] = []
    current_set: dict[str, Any] | None = None

    if track_key == "mixed":
        all_ex = build_50_exercises(words, familiar_ids=familiar_ids)
        exercises = all_ex if lvl == "all" else [e for e in all_ex if e["level"] == lvl]
        try:
            want_id = int(set_id)
        except ValueError:
            want_id = exercises[0]["id"] if exercises else 1
        current_set = next((e for e in exercises if e["id"] == want_id), None) or (
            exercises[0] if exercises else all_ex[0]
        )
    elif track_key == "writing":
        writing_items = build_writing_exercises(words, WRITING_DICTATION_ITEMS, level=lvl)
        current_set = next((w for w in writing_items if w["id"] == set_id), None) or (
            writing_items[0] if writing_items else None
        )
    else:
        reading_items = build_reading_exercises(level=lvl)
        current_set = next((r for r in reading_items if r["id"] == set_id), None) or (
            reading_items[0] if reading_items else None
        )

    ctx = auth_context(request, user)
    ctx.update({
        "active_nav": "exercise",
        "track": track_key,
        "level": lvl,
        "exercises": exercises,
        "writing_items": writing_items,
        "reading_items": reading_items,
        "current_set": current_set,
    })
    return templates.TemplateResponse(request, "exercise.html", ctx)


@app.get("/tests", response_class=HTMLResponse)
def tests_list(request: Request, cefr: str = "all"):
    user = current_user(request)
    if not user:
        return login_redirect(request_path_with_query(request))

    words = load_words_from_db()
    tests = build_10_tests(words)
    cefr_key = cefr if cefr in ("A1", "A2") else "all"
    filtered = tests if cefr_key == "all" else [t for t in tests if t["cefr"] == cefr_key]

    progress_map = {
        f"test_{p['lekce']}": {
            **p,
            "best_score": round(p["best_score"] * p["total_questions"] / 100),
        }
        for p in load_progress(user)
        if p["drill_type"] == "mock_test"
    }

    ctx = auth_context(request, user)
    ctx.update({
        "active_nav": "tests",
        "cefr": cefr_key,
        "tests": filtered,
        "progress_map": progress_map,
    })
    return templates.TemplateResponse(request, "tests.html", ctx)


@app.get("/tests/{test_id}", response_class=HTMLResponse)
def test_detail(request: Request, test_id: int):
    user = current_user(request)
    if not user:
        return login_redirect(request_path_with_query(request))

    words = load_words_from_db()
    tests = build_10_tests(words)
    test_obj = next((t for t in tests if t["id"] == test_id), None)
    if not test_obj:
        return RedirectResponse("/tests", status_code=303)

    ctx = auth_context(request, user)
    ctx.update({"active_nav": "tests", "test": test_obj})
    return templates.TemplateResponse(request, "test_detail.html", ctx)


@app.post("/exam/submit", response_class=HTMLResponse)
async def exam_submit(request: Request):
    user = current_user(request)
    if not user:
        return login_redirect("/tests")

    form = await request.form()
    test_id = int(form.get("test_id") or 6)

    words = load_words_from_db()
    tests = build_10_tests(words)
    test_obj = next((t for t in tests if t["id"] == test_id), tests[0])

    questions = test_obj.get("questions") or []
    total = len(questions)
    correct = 0
    details: list[dict[str, Any]] = []

    for q in questions:
        qid = q["qid"]
        expected = str(q["answer"]).strip()
        chosen = str(form.get(f"q_{qid}") or "").strip()
        is_ok = chosen.lower() == expected.lower()
        if is_ok:
            correct += 1
        details.append({
            "qid": qid,
            "section": q.get("section", ""),
            "task": q.get("task", ""),
            "prompt": q["prompt"],
            "chosen": chosen or "—",
            "expected": expected,
            "is_ok": is_ok,
            "explanation": q.get("explanation", ""),
        })

    score_percent = round((correct / total) * 100) if total else 0
    passed = score_percent >= int(test_obj.get("pass_percent", 60))

    try:
        with get_conn() as conn:
            touch_streak(conn, user["id"])
            conn.execute(
                """
                INSERT INTO user_drill_progress
                    (user_id, lekce, drill_type, total_questions, answered_count, best_score, is_completed, updated_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, now())
                ON CONFLICT (user_id, lekce, drill_type)
                DO UPDATE SET
                    total_questions = EXCLUDED.total_questions,
                    answered_count = EXCLUDED.answered_count,
                    best_score = GREATEST(user_drill_progress.best_score, EXCLUDED.best_score),
                    is_completed = user_drill_progress.is_completed OR EXCLUDED.is_completed,
                    updated_at = now()
                """,
                (user["id"], test_obj["id"], "mock_test", total, total, score_percent, passed),
            )
    except Exception as exc:
        print(f"[db] save test failed: {exc}")

    save_practice(user["id"], "Tests", test_obj["title"], correct, total)

    ctx = auth_context(request, user)
    ctx.update({
        "active_nav": "tests",
        "test": test_obj,
        "correct": correct,
        "total": total,
        "score_percent": score_percent,
        "passed": passed,
        "details": details,
    })
    return templates.TemplateResponse(request, "result.html", ctx)


@app.get("/lekce", response_class=HTMLResponse)
def lekce_page(request: Request, l: int = 1, s: int = 1, p: int = 1):
    user = current_user(request)
    if not user:
        return login_redirect(request_path_with_query(request))

    lekce_id = l if 1 <= l <= len(LEKCE_META) else 1
    current_lekce = next((x for x in LEKCE_META if x["id"] == lekce_id), LEKCE_META[0])
    sets = build_lekce_sets(lekce_id)

    listening_list = LISTENING_BANK.get(lekce_id, LISTENING_BANK[1])
    passage_id = p if 1 <= p <= len(listening_list) else 1
    current_listening = next((x for x in listening_list if x["id"] == passage_id), listening_list[0])

    if s == 9:
        current_set = {
            "id": 9,
            "kind": "convo",
            "title": f"09 · Listening {passage_id}/{len(listening_list)}",
            "desc": "Full passage listening with speed control; toggle Czech script + English.",
            "questions": current_listening["questions"],
        }
    else:
        current_set = next((x for x in sets if x["id"] == s), sets[0])

    ctx = auth_context(request, user)
    ctx.update({
        "active_nav": "lekce",
        "lekce_list": LEKCE_META,
        "current_lekce": current_lekce,
        "sets": sets,
        "current_set": current_set,
        "listening_list": listening_list,
        "current_listening": current_listening if s == 9 else None,
    })
    return templates.TemplateResponse(request, "lekce.html", ctx)


# ---------- Writing ----------

@app.get("/writing", response_class=HTMLResponse)
def writing_page(request: Request, item_id: str | None = None, cefr: str = "all"):
    user = current_user(request)
    if not user:
        return login_redirect(request_path_with_query(request))

    cefr_key = cefr if cefr in ("A1", "A2") else "all"
    items = (
        WRITING_DICTATION_ITEMS
        if cefr_key == "all"
        else [x for x in WRITING_DICTATION_ITEMS if x["cefr"] == cefr_key]
    )
    current_item = (
        next((x for x in WRITING_DICTATION_ITEMS if x["id"] == item_id), None)
        or (items[0] if items else WRITING_DICTATION_ITEMS[0])
    )

    history: list[dict[str, Any]] = []
    try:
        with get_conn() as conn:
            ensure_writing_table(conn)
            rows = conn.execute(
                """
                SELECT item_id, typed_text, score_percent, accent_score_percent, created_at
                FROM user_writing_dictation_attempts
                WHERE user_id = %s AND item_id = %s
                ORDER BY created_at DESC
                LIMIT 5
                """,
                (user["id"], current_item["id"]),
            ).fetchall()
            history = [dict(r) for r in rows]
    except Exception:
        history = []

    ctx = auth_context(request, user)
    ctx.update({
        "active_nav": "writing",
        "cefr": cefr_key,
        "items": items,
        "item": current_item,
        "history": history,
        "result": None,
    })
    return templates.TemplateResponse(request, "writing.html", ctx)


@app.post("/writing", response_class=HTMLResponse)
def writing_submit(
    request: Request,
    item_id: str = Form(...),
    typed_text: str = Form(...),
):
    user = current_user(request)
    if not user:
        return login_redirect("/writing")

    current_item = next(
        (x for x in WRITING_DICTATION_ITEMS if x["id"] == item_id),
        WRITING_DICTATION_ITEMS[0],
    )
    target = current_item["transcript"]
    cleaned_typed = typed_text.strip()

    accent_score = round(
        SequenceMatcher(
            None,
            normalize_writing_cs(target),
            normalize_writing_cs(cleaned_typed),
        ).ratio()
        * 100
    )
    plain_score = round(
        SequenceMatcher(
            None,
            normalize_writing_cs(target, strip_accents=True),
            normalize_writing_cs(cleaned_typed, strip_accents=True),
        ).ratio()
        * 100
    )
    word_diffs = diff_writing_words(target, cleaned_typed)

    history: list[dict[str, Any]] = []
    try:
        with get_conn() as conn:
            ensure_writing_table(conn)
            touch_streak(conn, user["id"])
            conn.execute(
                """
                INSERT INTO user_writing_dictation_attempts
                    (user_id, item_id, cefr, typed_text, score_percent, accent_score_percent)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    user["id"],
                    current_item["id"],
                    current_item["cefr"],
                    cleaned_typed,
                    accent_score,
                    plain_score,
                ),
            )
            conn.commit()
            rows = conn.execute(
                """
                SELECT item_id, typed_text, score_percent, accent_score_percent, created_at
                FROM user_writing_dictation_attempts
                WHERE user_id = %s AND item_id = %s
                ORDER BY created_at DESC
                LIMIT 5
                """,
                (user["id"], current_item["id"]),
            ).fetchall()
            history = [dict(r) for r in rows]
    except Exception:
        history = []

    ctx = auth_context(request, user)
    ctx.update({
        "active_nav": "writing",
        "cefr": "all",
        "items": WRITING_DICTATION_ITEMS,
        "item": current_item,
        "history": history,
        "result": {
            "typed_text": cleaned_typed,
            "transcript": target,
            "accent_score": accent_score,
            "plain_score": plain_score,
            "word_diffs": word_diffs,
        },
    })
    return templates.TemplateResponse(request, "writing.html", ctx)


# ---------- Practice scores & dashboard ----------

@app.post("/progress")
async def progress_save(request: Request):
    user = current_user(request)
    if not user:
        return Response(status_code=401)
    try:
        data = await request.json()
        area, title = str(data["area"]), str(data["title"])
        correct, total = int(data["correct"]), int(data["total"])
    except (ValueError, KeyError, TypeError):
        return Response(status_code=400)
    if area not in ("Lekce", "Review") or not 0 <= correct <= total <= 100 or total == 0:
        return Response(status_code=400)
    save_practice(user["id"], area, title, correct, total)
    return Response(status_code=204)


@app.get("/report", response_class=HTMLResponse)
def report_page(request: Request):
    user = current_user(request)
    if not user:
        return login_redirect(request_path_with_query(request))

    rows: list[dict[str, Any]] = []
    try:
        with get_conn() as conn:
            ensure_practice_table(conn)
            ensure_writing_table(conn)
            rows = [
                dict(r)
                for r in conn.execute(
                    """
                    SELECT area, title, correct, total,
                           ROUND(correct * 100.0 / total)::int AS percent, created_at
                    FROM user_practice_attempts WHERE user_id = %s
                    UNION ALL
                    SELECT 'Dictation', item_id, NULL, NULL, score_percent, created_at
                    FROM user_writing_dictation_attempts WHERE user_id = %s
                    ORDER BY created_at DESC
                    """,
                    (user["id"], user["id"]),
                ).fetchall()
            ]
    except Exception as exc:
        print(f"[db] load dashboard failed: {exc}")

    def summary(items):
        return {
            "attempts": len(items),
            "exercises": len({(r["area"], r["title"]) for r in items}),
            "points": sum(r["correct"] or 0 for r in items),
            "questions": sum(r["total"] or 0 for r in items),
            "average": round(sum(r["percent"] for r in items) / len(items)) if items else 0,
        }

    ctx = auth_context(request, user)
    ctx.update({
        "active_nav": "report",
        "overall": summary(rows),
        "areas": [
            (name, summary([r for r in rows if r["area"] == name]))
            for name in ("Lekce", "Review", "Tests", "Dictation")
        ],
        "recent": rows[:10],
    })
    return templates.TemplateResponse(request, "report.html", ctx)