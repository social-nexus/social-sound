"""Persistent narration queue and duration-aware text segmentation.

This module is deliberately independent from any TTS engine. It stores jobs and
review candidates so the API/worker can use one engine at a time and only publish
a regenerated part after explicit approval.
"""
from __future__ import annotations

import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any


def split_for_duration(text: str, target_seconds: int = 60,
                       chars_per_minute: int = 850) -> list[str]:
    """Split at paragraph/sentence boundaries, estimating spoken duration.

    The estimate is a planning aid, not a promise: actual speech rate varies by
    engine, voice and punctuation. Long sentences are split only at word edges.
    """
    clean = " ".join((text or "").replace("\r", "").split())
    if not clean:
        return []
    if not 15 <= target_seconds <= 300:
        raise ValueError("target_seconds must be between 15 and 300")
    if not 300 <= chars_per_minute <= 1500:
        raise ValueError("chars_per_minute must be between 300 and 1500")

    target_chars = max(1, round(chars_per_minute * target_seconds / 60))
    # Prefer full sentences; preserve punctuation and never split a word.
    sentences = []  # (frase, índice do parágrafo)
    import re
    for index, paragraph in enumerate(re.split(r"\n+", (text or "").replace("\r", "").strip())):
        paragraph = " ".join(paragraph.split())
        if not paragraph:
            continue
        found = re.findall(r".+?(?:[.!?…]+(?:[”’\"')\]]*)?(?=\s|$)|$)", paragraph)
        sentences.extend((s.strip(), index) for s in found if s.strip())
    if not sentences:
        sentences = [(clean, 0)]

    units: list[tuple[str, int]] = []
    for sentence, index in sentences:
        if len(sentence) <= target_chars:
            units.append((sentence, index))
            continue
        # A single unusually long sentence: split at word boundaries.
        words = sentence.split()
        part = ""
        for word in words:
            candidate = f"{part} {word}".strip()
            if part and len(candidate) > target_chars:
                units.append((part, index))
                part = word
            else:
                part = candidate
        if part:
            units.append((part, index))

    chunks: list[str] = []
    current, current_index = "", None
    for unit, index in units:
        joiner = " " if index == current_index else "\n"
        candidate = f"{current}{joiner}{unit}" if current else unit
        if current and len(candidate) > target_chars:
            chunks.append(current)
            current = unit
        else:
            current = candidate
        current_index = index
    if current:
        chunks.append(current)
    return chunks


class NarrationQueue:
    """SQLite-backed sequential queue with explicit regeneration approval."""

    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self):
        conn = sqlite3.connect(self.db_path, timeout=30)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def _init_db(self):
        with self._connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS narration_jobs (
                    id TEXT PRIMARY KEY,
                    text TEXT NOT NULL,
                    voice TEXT NOT NULL,
                    engine TEXT NOT NULL,
                    settings_json TEXT NOT NULL,
                    parts_json TEXT NOT NULL,
                    status TEXT NOT NULL,
                    queue_order INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    error TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_narration_jobs_queue
                    ON narration_jobs(status, created_at);
                CREATE TABLE IF NOT EXISTS narration_candidates (
                    id TEXT PRIMARY KEY,
                    job_id TEXT NOT NULL REFERENCES narration_jobs(id) ON DELETE CASCADE,
                    part_index INTEGER NOT NULL,
                    audio_path TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'awaiting_approval',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
            """)
            columns = {row["name"] for row in db.execute("PRAGMA table_info(narration_jobs)")}
            if "text" not in {row["name"] for row in db.execute("PRAGMA table_info(narration_candidates)")}:
                # Texto editado de uma nova versão (vazio = mesmo texto da parte).
                db.execute("ALTER TABLE narration_candidates ADD COLUMN text TEXT")
            if "started_at" not in columns:
                db.execute("ALTER TABLE narration_jobs ADD COLUMN started_at TEXT")
            if "completed_at" not in columns:
                db.execute("ALTER TABLE narration_jobs ADD COLUMN completed_at TEXT")
            if "queue_order" not in columns:
                db.execute("ALTER TABLE narration_jobs ADD COLUMN queue_order INTEGER NOT NULL DEFAULT 0")
                rows = db.execute("SELECT id FROM narration_jobs ORDER BY created_at, rowid").fetchall()
                for position, row in enumerate(rows):
                    db.execute("UPDATE narration_jobs SET queue_order=? WHERE id=?", (position, row["id"]))
            db.execute("CREATE INDEX IF NOT EXISTS idx_narration_jobs_order ON narration_jobs(status, queue_order)")
            db.execute("""
                CREATE TABLE IF NOT EXISTS narration_queue_control (
                    id INTEGER PRIMARY KEY CHECK(id=1),
                    paused INTEGER NOT NULL DEFAULT 0
                )
            """)
            db.execute("INSERT OR IGNORE INTO narration_queue_control(id, paused) VALUES(1, 0)")
            if "clean_memory" not in {row["name"] for row in db.execute("PRAGMA table_info(narration_queue_control)")}:
                db.execute("ALTER TABLE narration_queue_control ADD COLUMN clean_memory INTEGER NOT NULL DEFAULT 1")

    def enqueue(self, text: str, voice: str, engine: str,
                parts: list[str], settings: dict[str, Any] | None = None) -> dict:
        if not text.strip() or not parts:
            raise ValueError("A non-empty narration and at least one part are required")
        job_id = str(uuid.uuid4())
        with self._connect() as db:
            # Serialize order allocation with concurrent submissions/requeues.
            db.execute("BEGIN IMMEDIATE")
            next_order = db.execute(
                "SELECT COALESCE(MAX(queue_order), -1) + 1 FROM narration_jobs"
            ).fetchone()[0]
            db.execute(
                """INSERT INTO narration_jobs
                   (id,text,voice,engine,settings_json,parts_json,status,queue_order)
                   VALUES(?,?,?,?,?,?, 'queued', ?)""",
                (job_id, text, voice, engine,
                 json.dumps(settings or {}, ensure_ascii=False),
                 json.dumps([{"text": p, "status": "pending", "audio_path": None}
                             for p in parts], ensure_ascii=False), next_order)
            )
            db.commit()
        return self.get(job_id)

    def get(self, job_id: str) -> dict | None:
        with self._connect() as db:
            row = db.execute("SELECT * FROM narration_jobs WHERE id=?", (job_id,)).fetchone()
        return self._row_dict(row) if row else None

    def list_jobs(self) -> list[dict]:
        with self._connect() as db:
            rows = db.execute(
                # Na fila/em andamento primeiro, na ordem da fila; depois o histórico, da mais nova para a mais antiga.
                "SELECT * FROM narration_jobs ORDER BY CASE WHEN status IN ('queued','processing') THEN 0 ELSE 1 END, "
                "CASE WHEN status IN ('queued','processing') THEN queue_order END, created_at DESC, rowid DESC"
            ).fetchall()
        return [self._row_dict(row) for row in rows]

    @staticmethod
    def _row_dict(row):
        item = dict(row)
        item["settings"] = json.loads(item.pop("settings_json"))
        item["parts"] = json.loads(item.pop("parts_json"))
        return item

    def claim_next(self) -> dict | None:
        """Atomically claim one queued job; only one worker should call this."""
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            paused = db.execute(
                "SELECT paused FROM narration_queue_control WHERE id=1"
            ).fetchone()
            if paused and paused["paused"]:
                db.commit()
                return None
            active = db.execute(
                "SELECT 1 FROM narration_jobs WHERE status='processing' LIMIT 1"
            ).fetchone()
            if active is not None:
                db.commit()
                return None
            row = db.execute(
                "SELECT * FROM narration_jobs WHERE status='queued' "
                "ORDER BY queue_order, created_at, rowid LIMIT 1"
            ).fetchone()
            if row is None:
                db.commit()
                return None
            changed = db.execute(
                "UPDATE narration_jobs SET status='processing', started_at=COALESCE(started_at,CURRENT_TIMESTAMP), completed_at=NULL, updated_at=CURRENT_TIMESTAMP "
                "WHERE id=? AND status='queued'", (row["id"],)
            ).rowcount
            db.commit()
            return self.get(row["id"]) if changed else None

    def update_part(self, job_id: str, part_index: int, **changes) -> dict:
        allowed = {"status", "audio_path"}
        if set(changes) - allowed:
            raise ValueError("Unsupported part fields")
        with self._connect() as db:
            row = db.execute("SELECT parts_json FROM narration_jobs WHERE id=?", (job_id,)).fetchone()
            if row is None:
                raise KeyError(job_id)
            parts = json.loads(row["parts_json"])
            if not 0 <= part_index < len(parts):
                raise IndexError(part_index)
            parts[part_index].update(changes)
            db.execute(
                "UPDATE narration_jobs SET parts_json=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                (json.dumps(parts, ensure_ascii=False), job_id)
            )
        return self.get(job_id)

    def finish(self, job_id: str, error: str | None = None) -> dict:
        with self._connect() as db:
            db.execute(
                "UPDATE narration_jobs SET status=?, error=?, completed_at=CURRENT_TIMESTAMP, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                ("failed" if error else "completed", error, job_id)
            )
        return self.get(job_id)

    def recover_interrupted(self) -> int:
        """Mark jobs left running at shutdown; queued jobs remain queued."""
        with self._connect() as db:
            cur = db.execute(
                "UPDATE narration_jobs SET status='interrupted', completed_at=CURRENT_TIMESTAMP, "
                "updated_at=CURRENT_TIMESTAMP WHERE status='processing'"
            )
            return cur.rowcount

    def requeue(self, job_id: str) -> dict:
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            next_order = db.execute(
                "SELECT COALESCE(MAX(queue_order), -1) + 1 FROM narration_jobs"
            ).fetchone()[0]
            cur = db.execute(
                "UPDATE narration_jobs SET status='queued', error=NULL, started_at=NULL, completed_at=NULL, queue_order=?, "
                "updated_at=CURRENT_TIMESTAMP WHERE id=? AND status IN ('interrupted','failed')",
                (next_order, job_id)
            )
            if not cur.rowcount:
                db.rollback()
                raise ValueError("Only interrupted or failed jobs can be requeued")
            db.commit()
        return self.get(job_id)

    def remove_queued(self, job_id: str) -> bool:
        with self._connect() as db:
            cur = db.execute(
                "DELETE FROM narration_jobs WHERE id=? AND status='queued'", (job_id,)
            )
            return bool(cur.rowcount)

    def move(self, job_id: str, direction: str) -> dict:
        if direction not in {"up", "down"}:
            raise ValueError("direction must be 'up' or 'down'")
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            rows = db.execute(
                "SELECT id, queue_order FROM narration_jobs WHERE status='queued' "
                "ORDER BY queue_order, created_at, rowid"
            ).fetchall()
            ids = [row["id"] for row in rows]
            if job_id not in ids:
                db.rollback()
                raise ValueError("Only queued jobs can be reordered")
            index = ids.index(job_id)
            other_index = index - 1 if direction == "up" else index + 1
            if not 0 <= other_index < len(rows):
                db.commit()
                return self.get(job_id)
            current, other = rows[index], rows[other_index]
            temp_order = -1
            db.execute("UPDATE narration_jobs SET queue_order=? WHERE id=?", (temp_order, current["id"]))
            db.execute("UPDATE narration_jobs SET queue_order=? WHERE id=?", (current["queue_order"], other["id"]))
            db.execute("UPDATE narration_jobs SET queue_order=? WHERE id=?", (other["queue_order"], current["id"]))
            db.commit()
        return self.get(job_id)

    def set_paused(self, paused: bool) -> None:
        with self._connect() as db:
            db.execute(
                "UPDATE narration_queue_control SET paused=? WHERE id=1",
                (1 if paused else 0,)
            )

    def set_clean_memory(self, enabled: bool) -> None:
        with self._connect() as db:
            db.execute("UPDATE narration_queue_control SET clean_memory=? WHERE id=1", (1 if enabled else 0,))

    def cleans_memory(self) -> bool:
        """Descarregar o motor da placa de vídeo depois de cada narração (ligado por padrão)."""
        with self._connect() as db:
            row = db.execute("SELECT clean_memory FROM narration_queue_control WHERE id=1").fetchone()
        return bool(row["clean_memory"]) if row else True

    def is_paused(self) -> bool:
        with self._connect() as db:
            row = db.execute(
                "SELECT paused FROM narration_queue_control WHERE id=1"
            ).fetchone()
        return bool(row["paused"]) if row else False

    def stage_candidate(self, job_id: str, part_index: int, audio_path: str, text: str | None = None) -> str:
        job = self.get(job_id)
        if job is None:
            raise KeyError(job_id)
        if not 0 <= part_index < len(job["parts"]):
            raise IndexError(part_index)
        candidate_id = str(uuid.uuid4())
        with self._connect() as db:
            db.execute(
                "INSERT INTO narration_candidates(id,job_id,part_index,audio_path,text) VALUES(?,?,?,?,?)",
                (candidate_id, job_id, part_index, audio_path, text)
            )
        return candidate_id

    def candidate(self, candidate_id: str) -> dict | None:
        with self._connect() as db:
            row = db.execute("SELECT * FROM narration_candidates WHERE id=?", (candidate_id,)).fetchone()
        return dict(row) if row else None

    def list_candidates(self, job_id: str, status: str = "awaiting_approval") -> list[dict]:
        with self._connect() as db:
            rows = db.execute(
                "SELECT * FROM narration_candidates WHERE job_id=? AND status=? ORDER BY created_at, rowid",
                (job_id, status)
            ).fetchall()
        return [dict(row) for row in rows]

    def approve_candidate(self, candidate_id: str) -> dict:
        """Publish candidate path in job metadata only after explicit approval."""
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT * FROM narration_candidates WHERE id=? AND status='awaiting_approval'",
                (candidate_id,)
            ).fetchone()
            if row is None:
                raise KeyError(candidate_id)
            job_row = db.execute(
                "SELECT parts_json FROM narration_jobs WHERE id=?", (row["job_id"],)
            ).fetchone()
            parts = json.loads(job_row["parts_json"])
            parts[row["part_index"]]["audio_path"] = row["audio_path"]
            parts[row["part_index"]]["status"] = "approved"
            if row["text"]:
                parts[row["part_index"]]["text"] = row["text"]
            db.execute(
                "UPDATE narration_jobs SET parts_json=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                (json.dumps(parts, ensure_ascii=False), row["job_id"])
            )
            db.execute(
                "UPDATE narration_candidates SET status='approved' WHERE id=?", (candidate_id,)
            )
            # A part can have only one current approved regeneration. Prevent a
            # previously generated sibling candidate from being approved later
            # and silently replacing this newer user-approved audio.
            db.execute(
                "UPDATE narration_candidates SET status='discarded' "
                "WHERE job_id=? AND part_index=? AND status='awaiting_approval'",
                (row["job_id"], row["part_index"])
            )
            db.commit()
        return self.get(row["job_id"])

    def discard_candidate(self, candidate_id: str) -> None:
        with self._connect() as db:
            cur = db.execute(
                "UPDATE narration_candidates SET status='discarded' "
                "WHERE id=? AND status='awaiting_approval'", (candidate_id,)
            )
            if not cur.rowcount:
                raise KeyError(candidate_id)

    def relocate_folders(self, moves: dict[str, str]) -> int:
        """Atualiza os caminhos gravados depois que pastas de narração foram movidas.

        `moves` mapeia a pasta antiga para a nova (texto). Usado quando as narrações vão para a
        biblioteca (SHARED). Devolve quantos registros foram atualizados.
        """
        if not moves:
            return 0

        # Também pelo nome da pasta (o id da narração): o caminho gravado pode ter outro prefixo,
        # por exemplo se a pasta de dados já tinha mudado de lugar antes.
        by_name = {Path(old).name: Path(new) for old, new in moves.items()}

        def novo(path):
            if not path:
                return path
            for old, new in moves.items():
                old_norm = old.rstrip("\\/")
                if path == old_norm or path.startswith(old_norm + "\\") or path.startswith(old_norm + "/"):
                    return new.rstrip("\\/") + path[len(old_norm):]
            stored = Path(path.replace("\\", "/"))
            folder = by_name.get(stored.parent.name)
            if folder is not None and not Path(path).exists() and (folder / stored.name).exists():
                return str(folder / stored.name)
            return path

        changed = 0
        with self._connect() as db:
            for row in db.execute("SELECT id, parts_json FROM narration_jobs").fetchall():
                parts = json.loads(row["parts_json"])
                updated = [dict(part, audio_path=novo(part.get("audio_path"))) for part in parts]
                if updated != parts:
                    db.execute("UPDATE narration_jobs SET parts_json=? WHERE id=?",
                               (json.dumps(updated, ensure_ascii=False), row["id"]))
                    changed += 1
            for row in db.execute("SELECT id, audio_path FROM narration_candidates").fetchall():
                path = novo(row["audio_path"])
                if path != row["audio_path"]:
                    db.execute("UPDATE narration_candidates SET audio_path=? WHERE id=?", (path, row["id"]))
                    changed += 1
            db.commit()
        return changed
