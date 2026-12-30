import logging
from pymongo import ASCENDING, DESCENDING
from pymongo.errors import PyMongoError

logger = logging.getLogger(__name__)


def ensure_indexes(db) -> None:
    if db is None:
        return

    try:
        db["users"].create_index(
            [("email", ASCENDING)],
            unique=True,
            name="uniq_users_email",
        )
    except PyMongoError as exc:
        logger.error("Failed creating unique index on users.email: %s", exc.__class__.__name__)

    try:
        db["reports"].create_index(
            [("user_email", ASCENDING), ("created_at", DESCENDING)],
            name="idx_reports_user_created_at",
        )
        db["reports"].create_index(
            [("verification_token", ASCENDING)],
            unique=True,
            sparse=True,
            name="uniq_reports_verification_token",
        )
    except PyMongoError as exc:
        logger.error("Failed creating indexes on reports collection: %s", exc.__class__.__name__)