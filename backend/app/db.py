from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.config import settings
from app.models import CampaignDetail, CampaignSummary, CycleEvent, LeadRecord, UserPublic


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Database:
    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = db_path or settings.resolved_db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id TEXT PRIMARY KEY,
                    email TEXT NOT NULL UNIQUE,
                    name TEXT NOT NULL,
                    company TEXT NOT NULL DEFAULT '',
                    password_hash TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS campaigns (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL DEFAULT '',
                    name TEXT NOT NULL,
                    provider TEXT NOT NULL,
                    status TEXT NOT NULL,
                    keywords_json TEXT NOT NULL,
                    locations_json TEXT NOT NULL,
                    modifiers_json TEXT NOT NULL,
                    max_leads INTEGER NOT NULL,
                    total_queries INTEGER NOT NULL DEFAULT 0,
                    total_leads INTEGER NOT NULL DEFAULT 0,
                    emails_found INTEGER NOT NULL DEFAULT 0,
                    mx_verified INTEGER NOT NULL DEFAULT 0,
                    error_message TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS leads (
                    id TEXT PRIMARY KEY,
                    campaign_id TEXT NOT NULL,
                    business_name TEXT NOT NULL,
                    category TEXT NOT NULL DEFAULT '',
                    website TEXT NOT NULL DEFAULT '',
                    domain TEXT NOT NULL DEFAULT '',
                    emails_json TEXT NOT NULL DEFAULT '[]',
                    primary_email TEXT NOT NULL DEFAULT '',
                    email_status TEXT NOT NULL DEFAULT 'none',
                    phones_json TEXT NOT NULL DEFAULT '[]',
                    primary_phone TEXT NOT NULL DEFAULT '',
                    address TEXT NOT NULL DEFAULT '',
                    location_query TEXT NOT NULL DEFAULT '',
                    source_query TEXT NOT NULL DEFAULT '',
                    provider TEXT NOT NULL DEFAULT '',
                    rating REAL,
                    review_count INTEGER,
                    social_links_json TEXT NOT NULL DEFAULT '{}',
                    summary TEXT NOT NULL DEFAULT '',
                    trade_hub TEXT NOT NULL DEFAULT '',
                    matched_brands_json TEXT NOT NULL DEFAULT '[]',
                    matched_verticals_json TEXT NOT NULL DEFAULT '[]',
                    scale_signal TEXT NOT NULL DEFAULT '',
                    score INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (campaign_id) REFERENCES campaigns(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS cycle_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    campaign_id TEXT NOT NULL,
                    cycle INTEGER NOT NULL,
                    stage TEXT NOT NULL,
                    status TEXT NOT NULL,
                    message TEXT NOT NULL,
                    progress INTEGER NOT NULL,
                    stats_json TEXT NOT NULL DEFAULT '{}',
                    timestamp TEXT NOT NULL,
                    FOREIGN KEY (campaign_id) REFERENCES campaigns(id) ON DELETE CASCADE
                );
                """
            )
            campaign_cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(campaigns)").fetchall()
            }
            if "user_id" not in campaign_cols:
                conn.execute("ALTER TABLE campaigns ADD COLUMN user_id TEXT NOT NULL DEFAULT ''")

            existing_cols = {
                row["name"]
                for row in conn.execute("PRAGMA table_info(leads)").fetchall()
            }
            migrations = {
                "trade_hub": "TEXT NOT NULL DEFAULT ''",
                "matched_brands_json": "TEXT NOT NULL DEFAULT '[]'",
                "matched_verticals_json": "TEXT NOT NULL DEFAULT '[]'",
                "scale_signal": "TEXT NOT NULL DEFAULT ''",
            }
            for col_name, col_def in migrations.items():
                if col_name not in existing_cols:
                    conn.execute(f"ALTER TABLE leads ADD COLUMN {col_name} {col_def}")

    def create_user(
        self,
        user_id: str,
        email: str,
        name: str,
        company: str,
        password_hash: str,
    ) -> UserPublic:
        now = _utc_now()
        clean_email = email.strip().lower()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO users (id, email, name, company, password_hash, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (user_id, clean_email, name.strip(), company.strip(), password_hash, now),
            )
        return UserPublic(
            id=user_id,
            email=clean_email,
            name=name.strip(),
            company=company.strip(),
            created_at=now,
        )

    def get_user_by_email(self, email: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE email = ?", (email.strip().lower(),)
            ).fetchone()
        return dict(row) if row else None

    def get_user_by_id(self, user_id: str) -> UserPublic | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id, email, name, company, created_at FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
        if not row:
            return None
        return UserPublic(**dict(row))

    def create_campaign(
        self,
        campaign_id: str,
        user_id: str,
        name: str,
        provider: str,
        keywords: list[str],
        locations: list[str],
        modifiers: list[str],
        max_leads: int,
    ) -> CampaignSummary:
        now = _utc_now()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO campaigns (
                    id, user_id, name, provider, status, keywords_json, locations_json,
                    modifiers_json, max_leads, created_at, updated_at
                ) VALUES (?, ?, ?, ?, 'queued', ?, ?, ?, ?, ?, ?)
                """,
                (
                    campaign_id,
                    user_id,
                    name,
                    provider,
                    json.dumps(keywords),
                    json.dumps(locations),
                    json.dumps(modifiers),
                    max_leads,
                    now,
                    now,
                ),
            )
        return self.get_campaign_summary(campaign_id, user_id=user_id)  # type: ignore[return-value]

    def update_campaign(self, campaign_id: str, **fields: Any) -> None:
        if not fields:
            return
        fields["updated_at"] = _utc_now()
        assignments = ", ".join(f"{key} = ?" for key in fields)
        values = list(fields.values()) + [campaign_id]
        with self._connect() as conn:
            conn.execute(f"UPDATE campaigns SET {assignments} WHERE id = ?", values)

    def add_event(self, event: CycleEvent) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO cycle_events (
                    campaign_id, cycle, stage, status, message, progress, stats_json, timestamp
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event.campaign_id,
                    event.cycle,
                    event.stage,
                    event.status,
                    event.message,
                    event.progress,
                    json.dumps(event.stats),
                    event.timestamp,
                ),
            )

    def save_leads(self, leads: list[LeadRecord]) -> None:
        if not leads:
            return
        with self._connect() as conn:
            conn.executemany(
                """
                INSERT OR REPLACE INTO leads (
                    id, campaign_id, business_name, category, website, domain,
                    emails_json, primary_email, email_status, phones_json,
                    primary_phone, address, location_query, source_query,
                    provider, rating, review_count, social_links_json,
                    summary, trade_hub, matched_brands_json, matched_verticals_json,
                    scale_signal, score, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        lead.id,
                        lead.campaign_id,
                        lead.business_name,
                        lead.category,
                        lead.website,
                        lead.domain,
                        json.dumps(lead.emails),
                        lead.primary_email,
                        lead.email_status,
                        json.dumps(lead.phones),
                        lead.primary_phone,
                        lead.address,
                        lead.location_query,
                        lead.source_query,
                        lead.provider,
                        lead.rating,
                        lead.review_count,
                        json.dumps(lead.social_links),
                        lead.summary,
                        lead.trade_hub,
                        json.dumps(lead.matched_brands),
                        json.dumps(lead.matched_verticals),
                        lead.scale_signal,
                        lead.score,
                        lead.created_at,
                    )
                    for lead in leads
                ],
            )

    def list_campaigns(self, user_id: str | None = None) -> list[CampaignSummary]:
        with self._connect() as conn:
            if user_id is not None:
                rows = conn.execute(
                    "SELECT * FROM campaigns WHERE user_id = ? ORDER BY created_at DESC LIMIT 50",
                    (user_id,),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM campaigns ORDER BY created_at DESC LIMIT 50"
                ).fetchall()
        return [self._row_to_summary(row) for row in rows]

    def get_campaign_summary(
        self, campaign_id: str, user_id: str | None = None
    ) -> CampaignSummary | None:
        with self._connect() as conn:
            if user_id is not None:
                row = conn.execute(
                    "SELECT * FROM campaigns WHERE id = ? AND user_id = ?",
                    (campaign_id, user_id),
                ).fetchone()
            else:
                row = conn.execute(
                    "SELECT * FROM campaigns WHERE id = ?", (campaign_id,)
                ).fetchone()
        return self._row_to_summary(row) if row else None

    def get_campaign_detail(
        self, campaign_id: str, user_id: str | None = None
    ) -> CampaignDetail | None:
        summary = self.get_campaign_summary(campaign_id, user_id=user_id)
        if not summary:
            return None
        with self._connect() as conn:
            lead_rows = conn.execute(
                "SELECT * FROM leads WHERE campaign_id = ? ORDER BY score DESC, business_name ASC",
                (campaign_id,),
            ).fetchall()
            event_rows = conn.execute(
                "SELECT * FROM cycle_events WHERE campaign_id = ? ORDER BY id ASC",
                (campaign_id,),
            ).fetchall()
        return CampaignDetail(
            **summary.model_dump(),
            leads=[self._row_to_lead(r) for r in lead_rows],
            events=[self._row_to_event(r) for r in event_rows],
        )

    def delete_campaign(self, campaign_id: str, user_id: str | None = None) -> bool:
        with self._connect() as conn:
            if user_id is not None:
                cur = conn.execute(
                    "DELETE FROM campaigns WHERE id = ? AND user_id = ?",
                    (campaign_id, user_id),
                )
            else:
                cur = conn.execute("DELETE FROM campaigns WHERE id = ?", (campaign_id,))
            return cur.rowcount > 0

    @staticmethod
    def _row_to_summary(row: sqlite3.Row) -> CampaignSummary:
        return CampaignSummary(
            id=row["id"],
            user_id=row["user_id"],
            name=row["name"],
            provider=row["provider"],
            status=row["status"],
            keywords=json.loads(row["keywords_json"]),
            locations=json.loads(row["locations_json"]),
            modifiers=json.loads(row["modifiers_json"]),
            max_leads=row["max_leads"],
            total_queries=row["total_queries"],
            total_leads=row["total_leads"],
            emails_found=row["emails_found"],
            mx_verified=row["mx_verified"],
            error_message=row["error_message"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    @staticmethod
    def _row_to_lead(row: sqlite3.Row) -> LeadRecord:
        return LeadRecord(
            id=row["id"],
            campaign_id=row["campaign_id"],
            business_name=row["business_name"],
            category=row["category"],
            website=row["website"],
            domain=row["domain"],
            emails=json.loads(row["emails_json"]),
            primary_email=row["primary_email"],
            email_status=row["email_status"],
            phones=json.loads(row["phones_json"]),
            primary_phone=row["primary_phone"],
            address=row["address"],
            location_query=row["location_query"],
            source_query=row["source_query"],
            provider=row["provider"],
            rating=row["rating"],
            review_count=row["review_count"],
            social_links=json.loads(row["social_links_json"]),
            summary=row["summary"],
            trade_hub=row["trade_hub"],
            matched_brands=json.loads(row["matched_brands_json"]),
            matched_verticals=json.loads(row["matched_verticals_json"]),
            scale_signal=row["scale_signal"],
            score=row["score"],
            created_at=row["created_at"],
        )

    @staticmethod
    def _row_to_event(row: sqlite3.Row) -> CycleEvent:
        return CycleEvent(
            campaign_id=row["campaign_id"],
            cycle=row["cycle"],
            stage=row["stage"],
            status=row["status"],
            message=row["message"],
            progress=row["progress"],
            stats=json.loads(row["stats_json"]),
            timestamp=row["timestamp"],
        )


db = Database()
