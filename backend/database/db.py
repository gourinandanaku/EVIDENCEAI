"""Database manager supporting MongoDB Atlas with seamless SQLite fallback.

Provides consistent CRUD interfaces for analyses, claims, evidence, and search caching.
"""

import json
import logging
import os
import secrets
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger("evidence_ai.db")

try:
    from bson import ObjectId
    from pymongo import ASCENDING, DESCENDING, MongoClient
    from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
    PYMONGO_AVAILABLE = True
except ImportError:
    PYMONGO_AVAILABLE = False


def generate_id() -> str:
    """Generate a standard 24-character hexadecimal ID compatible with MongoDB ObjectId."""
    return secrets.token_hex(12)


class DatabaseManager:
    """Unified storage layer with automatic SQLite fallback if MongoDB is unreachable."""

    def __init__(self, uri: str = "", db_name: str = "evidence_ai"):
        self.uri = uri
        self.db_name = db_name
        self.mongo_client: Optional[Any] = None
        self.mongo_db: Optional[Any] = None
        self.use_sqlite = True
        self.sqlite_path = Path(__file__).resolve().parent / "evidence_ai.db"

        self._init_connection()

    def _init_connection(self):
        """Attempt to connect to MongoDB, otherwise fall back to local SQLite."""
        if self.uri and PYMONGO_AVAILABLE:
            try:
                client = MongoClient(self.uri, serverSelectionTimeoutMS=2000)
                # Verify connection with ping
                client.admin.command("ping")
                self.mongo_client = client
                self.mongo_db = client[self.db_name]
                self.use_sqlite = False
                self._create_mongo_indexes()
                logger.info("Successfully connected to MongoDB (%s)", self.db_name)
                return
            except (ConnectionFailure, ServerSelectionTimeoutError, Exception) as e:
                logger.warning(
                    "MongoDB unavailable at %s (%s). Falling back to local SQLite database at %s",
                    self.uri,
                    str(e),
                    self.sqlite_path,
                )

        self.use_sqlite = True
        logger.info("Using embedded SQLite database at: %s", self.sqlite_path)
        self._init_sqlite()

    def _create_mongo_indexes(self):
        """Create standard indexes on MongoDB collections for query efficiency."""
        try:
            self.mongo_db["analyses"].create_index([("created_at", DESCENDING)])
            self.mongo_db["claims"].create_index([("analysis_id", ASCENDING)])
            self.mongo_db["evidence"].create_index([("analysis_id", ASCENDING)])
            self.mongo_db["evidence"].create_index([("claim_id", ASCENDING)])
            self.mongo_db["search_cache"].create_index([("cache_key", ASCENDING)], unique=True)
            self.mongo_db["search_cache"].create_index([("expires_at", ASCENDING)], expireAfterSeconds=0)
        except Exception as e:
            logger.warning("Failed to create some MongoDB indexes: %s", e)

    def _init_sqlite(self):
        """Initialize SQLite tables for analyses, claims, evidence, and cache."""
        with sqlite3.connect(self.sqlite_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS analyses (
                    id TEXT PRIMARY KEY,
                    input_type TEXT,
                    original_input TEXT,
                    article_title TEXT,
                    article_url TEXT,
                    status TEXT,
                    created_at TEXT,
                    completed_at TEXT,
                    summary TEXT,
                    metadata_json TEXT
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS claims (
                    id TEXT PRIMARY KEY,
                    analysis_id TEXT,
                    claim_text TEXT,
                    claim_type TEXT,
                    assessment TEXT,
                    explanation TEXT,
                    supporting_source_ids TEXT,
                    contradicting_source_ids TEXT,
                    limitations TEXT,
                    uncertainty_notes TEXT,
                    metadata_json TEXT
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS evidence (
                    id TEXT PRIMARY KEY,
                    analysis_id TEXT,
                    claim_id TEXT,
                    source_url TEXT,
                    source_domain TEXT,
                    source_title TEXT,
                    excerpt TEXT,
                    published_at TEXT,
                    retrieved_at TEXT,
                    relation TEXT
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS search_cache (
                    cache_key TEXT PRIMARY KEY,
                    data_json TEXT,
                    created_at TEXT,
                    expires_at TEXT
                )
                """
            )
            conn.commit()

    # --------------------------------------------------------------------------
    # Status & Diagnostic
    # --------------------------------------------------------------------------
    def is_mongodb(self) -> bool:
        return not self.use_sqlite and self.mongo_db is not None

    def get_storage_type(self) -> str:
        return "MongoDB" if self.is_mongodb() else "SQLite (Local Embedded)"

    # --------------------------------------------------------------------------
    # Analyses
    # --------------------------------------------------------------------------
    def save_analysis(self, analysis_data: Dict[str, Any]) -> str:
        """Create or update an analysis record."""
        record = dict(analysis_data)
        record_id = record.get("_id") or record.get("id") or generate_id()
        record["_id"] = record_id

        if "created_at" not in record or not record["created_at"]:
            record["created_at"] = datetime.now(timezone.utc).isoformat()

        if self.is_mongodb():
            mongo_record = dict(record)
            # Use string or ObjectId consistently
            self.mongo_db["analyses"].replace_one({"_id": record_id}, mongo_record, upsert=True)
            return record_id

        # SQLite Mode
        metadata = {
            k: v
            for k, v in record.items()
            if k
            not in (
                "_id",
                "id",
                "input_type",
                "original_input",
                "article_title",
                "article_url",
                "status",
                "created_at",
                "completed_at",
                "summary",
            )
        }
        with sqlite3.connect(self.sqlite_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT OR REPLACE INTO analyses 
                (id, input_type, original_input, article_title, article_url, status, created_at, completed_at, summary, metadata_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record_id,
                    record.get("input_type", "claim"),
                    record.get("original_input", ""),
                    record.get("article_title", ""),
                    record.get("article_url", ""),
                    record.get("status", "processing"),
                    record.get("created_at"),
                    record.get("completed_at"),
                    record.get("summary", ""),
                    json.dumps(metadata),
                ),
            )
            conn.commit()
        return record_id

    def get_analysis(self, analysis_id: str) -> Optional[Dict[str, Any]]:
        """Fetch single analysis by ID."""
        if self.is_mongodb():
            doc = self.mongo_db["analyses"].find_one({"_id": analysis_id})
            if not doc and PYMONGO_AVAILABLE:
                try:
                    doc = self.mongo_db["analyses"].find_one({"_id": ObjectId(analysis_id)})
                except Exception:
                    pass
            if doc:
                doc["id"] = str(doc.get("_id"))
                return doc
            return None

        with sqlite3.connect(self.sqlite_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM analyses WHERE id = ?", (analysis_id,))
            row = cursor.fetchone()
            if not row:
                return None
            res = dict(row)
            res["_id"] = res["id"]
            if res.get("metadata_json"):
                try:
                    meta = json.loads(res["metadata_json"])
                    res.update(meta)
                except Exception:
                    pass
            res.pop("metadata_json", None)
            return res

    def list_analyses(self, limit: int = 20, skip: int = 0) -> List[Dict[str, Any]]:
        """List analyses sorted chronologically descending."""
        if self.is_mongodb():
            cursor = (
                self.mongo_db["analyses"]
                .find({})
                .sort("created_at", DESCENDING)
                .skip(skip)
                .limit(limit)
            )
            results = []
            for doc in cursor:
                doc["id"] = str(doc.get("_id"))
                results.append(doc)
            return results

        with sqlite3.connect(self.sqlite_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT * FROM analyses ORDER BY created_at DESC LIMIT ? OFFSET ?
                """,
                (limit, skip),
            )
            results = []
            for row in cursor.fetchall():
                res = dict(row)
                res["_id"] = res["id"]
                if res.get("metadata_json"):
                    try:
                        meta = json.loads(res["metadata_json"])
                        res.update(meta)
                    except Exception:
                        pass
                res.pop("metadata_json", None)
                results.append(res)
            return results

    def delete_analysis(self, analysis_id: str) -> bool:
        """Delete an analysis along with its claims and evidence."""
        if self.is_mongodb():
            r1 = self.mongo_db["analyses"].delete_one({"_id": analysis_id})
            self.mongo_db["claims"].delete_many({"analysis_id": analysis_id})
            self.mongo_db["evidence"].delete_many({"analysis_id": analysis_id})
            return r1.deleted_count > 0

        with sqlite3.connect(self.sqlite_path) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM analyses WHERE id = ?", (analysis_id,))
            cursor.execute("DELETE FROM claims WHERE analysis_id = ?", (analysis_id,))
            cursor.execute("DELETE FROM evidence WHERE analysis_id = ?", (analysis_id,))
            conn.commit()
            return cursor.rowcount > 0

    # --------------------------------------------------------------------------
    # Claims
    # --------------------------------------------------------------------------
    def save_claims(self, claims: List[Dict[str, Any]]) -> List[str]:
        """Save a list of claims associated with an analysis."""
        saved_ids = []
        for claim in claims:
            cid = claim.get("_id") or claim.get("id") or generate_id()
            claim["_id"] = cid
            claim["id"] = cid
            saved_ids.append(cid)

            if self.is_mongodb():
                self.mongo_db["claims"].replace_one({"_id": cid}, claim, upsert=True)
            else:
                meta = {
                    k: v
                    for k, v in claim.items()
                    if k
                    not in (
                        "_id",
                        "id",
                        "analysis_id",
                        "claim_text",
                        "claim_type",
                        "assessment",
                        "explanation",
                        "supporting_source_ids",
                        "contradicting_source_ids",
                        "limitations",
                        "uncertainty_notes",
                    )
                }
                with sqlite3.connect(self.sqlite_path) as conn:
                    cursor = conn.cursor()
                    cursor.execute(
                        """
                        INSERT OR REPLACE INTO claims
                        (id, analysis_id, claim_text, claim_type, assessment, explanation,
                         supporting_source_ids, contradicting_source_ids, limitations, uncertainty_notes, metadata_json)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            cid,
                            claim.get("analysis_id", ""),
                            claim.get("claim_text", ""),
                            claim.get("claim_type", "factual"),
                            claim.get("assessment", "Insufficient Evidence"),
                            claim.get("explanation", ""),
                            json.dumps(claim.get("supporting_source_ids", [])),
                            json.dumps(claim.get("contradicting_source_ids", [])),
                            json.dumps(claim.get("limitations", [])),
                            claim.get("uncertainty_notes", ""),
                            json.dumps(meta),
                        ),
                    )
                    conn.commit()
        return saved_ids

    def get_claims_by_analysis(self, analysis_id: str) -> List[Dict[str, Any]]:
        """Retrieve all claims for a given analysis."""
        if self.is_mongodb():
            cursor = self.mongo_db["claims"].find({"analysis_id": analysis_id})
            claims = []
            for c in cursor:
                c["id"] = str(c.get("_id"))
                claims.append(c)
            return claims

        with sqlite3.connect(self.sqlite_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM claims WHERE analysis_id = ?", (analysis_id,))
            claims = []
            for row in cursor.fetchall():
                c = dict(row)
                c["_id"] = c["id"]
                c["supporting_source_ids"] = (
                    json.loads(c["supporting_source_ids"]) if c.get("supporting_source_ids") else []
                )
                c["contradicting_source_ids"] = (
                    json.loads(c["contradicting_source_ids"])
                    if c.get("contradicting_source_ids")
                    else []
                )
                c["limitations"] = (
                    json.loads(c["limitations"]) if c.get("limitations") else []
                )
                if c.get("metadata_json"):
                    try:
                        c.update(json.loads(c["metadata_json"]))
                    except Exception:
                        pass
                c.pop("metadata_json", None)
                claims.append(c)
            return claims

    # --------------------------------------------------------------------------
    # Evidence
    # --------------------------------------------------------------------------
    def save_evidence(self, evidence_items: List[Dict[str, Any]]) -> List[str]:
        """Save a list of retrieved evidence records."""
        saved_ids = []
        for item in evidence_items:
            eid = item.get("_id") or item.get("id") or generate_id()
            item["_id"] = eid
            item["id"] = eid
            saved_ids.append(eid)

            if self.is_mongodb():
                self.mongo_db["evidence"].replace_one({"_id": eid}, item, upsert=True)
            else:
                with sqlite3.connect(self.sqlite_path) as conn:
                    cursor = conn.cursor()
                    cursor.execute(
                        """
                        INSERT OR REPLACE INTO evidence
                        (id, analysis_id, claim_id, source_url, source_domain, source_title, excerpt, published_at, retrieved_at, relation)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            eid,
                            item.get("analysis_id", ""),
                            item.get("claim_id", ""),
                            item.get("source_url", ""),
                            item.get("source_domain", ""),
                            item.get("source_title", ""),
                            item.get("excerpt", ""),
                            item.get("published_at", ""),
                            item.get("retrieved_at", datetime.now(timezone.utc).isoformat()),
                            item.get("relation", "unverified"),
                        ),
                    )
                    conn.commit()
        return saved_ids

    def get_evidence_by_analysis(self, analysis_id: str) -> List[Dict[str, Any]]:
        """Retrieve all evidence items for an analysis."""
        if self.is_mongodb():
            cursor = self.mongo_db["evidence"].find({"analysis_id": analysis_id})
            items = []
            for doc in cursor:
                doc["id"] = str(doc.get("_id"))
                items.append(doc)
            return items

        with sqlite3.connect(self.sqlite_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM evidence WHERE analysis_id = ?", (analysis_id,))
            items = []
            for row in cursor.fetchall():
                d = dict(row)
                d["_id"] = d["id"]
                items.append(d)
            return items

    # --------------------------------------------------------------------------
    # Caching Layer (Search results & analyses)
    # --------------------------------------------------------------------------
    def get_cached_item(self, cache_key: str) -> Optional[Any]:
        """Fetch cached data if present and not expired."""
        now_iso = datetime.now(timezone.utc).isoformat()
        if self.is_mongodb():
            doc = self.mongo_db["search_cache"].find_one({"cache_key": cache_key})
            if doc and doc.get("expires_at", "") > now_iso:
                return doc.get("data")
            return None

        with sqlite3.connect(self.sqlite_path) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(
                "SELECT data_json, expires_at FROM search_cache WHERE cache_key = ?", (cache_key,)
            )
            row = cursor.fetchone()
            if row and row["expires_at"] > now_iso:
                try:
                    return json.loads(row["data_json"])
                except Exception:
                    return None
            return None

    def set_cached_item(self, cache_key: str, data: Any, ttl_seconds: int = 86400):
        """Set cached data with expiration timestamp."""
        now = datetime.now(timezone.utc)
        expires = datetime.fromtimestamp(now.timestamp() + ttl_seconds, tz=timezone.utc).isoformat()
        created = now.isoformat()

        if self.is_mongodb():
            self.mongo_db["search_cache"].replace_one(
                {"cache_key": cache_key},
                {
                    "cache_key": cache_key,
                    "data": data,
                    "created_at": created,
                    "expires_at": expires,
                },
                upsert=True,
            )
            return

        with sqlite3.connect(self.sqlite_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT OR REPLACE INTO search_cache (cache_key, data_json, created_at, expires_at)
                VALUES (?, ?, ?, ?)
                """,
                (cache_key, json.dumps(data), created, expires),
            )
            conn.commit()


# Singleton database instance for convenience
db_instance: Optional[DatabaseManager] = None


def get_db(uri: Optional[str] = None, db_name: Optional[str] = None) -> DatabaseManager:
    """Get or create singleton DatabaseManager."""
    global db_instance
    if db_instance is None:
        from config import Config

        target_uri = uri if uri is not None else Config.MONGODB_URI
        target_name = db_name if db_name is not None else Config.DATABASE_NAME
        db_instance = DatabaseManager(uri=target_uri, db_name=target_name)
    return db_instance
