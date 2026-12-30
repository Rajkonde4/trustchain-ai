import argparse
import os
from pymongo import MongoClient

from app.services.masking_service import (
    keyed_hash,
    mask_aadhaar,
    mask_dob,
    mask_pan,
)


def scrub_collection(collection, apply: bool = False) -> dict:
    scanned = 0
    updated = 0

    for doc in collection.find({}):
        scanned += 1
        set_fields = {}
        unset_fields = {}

        if "extracted_text" in doc:
            raw_text = doc.get("extracted_text") or ""
            set_fields["has_extracted_text"] = bool(str(raw_text).strip())
            set_fields["extracted_text_length"] = len(str(raw_text))
            unset_fields["extracted_text"] = ""

        for raw_key, masked_key, hash_key, mask_fn in (
            ("pan_number", "pan_masked", "pan_hash", mask_pan),
            ("aadhaar_number", "aadhaar_masked", "aadhaar_hash", mask_aadhaar),
            ("dob", "dob_masked", None, mask_dob),
        ):
            if raw_key in doc:
                raw_val = doc.get(raw_key)
                if doc.get(masked_key) is None:
                    set_fields[masked_key] = mask_fn(raw_val)
                if hash_key and doc.get(hash_key) is None:
                    set_fields[hash_key] = keyed_hash(raw_val)
                unset_fields[raw_key] = ""

        pdf_val = doc.get("pdf_report")
        if isinstance(pdf_val, str) and ("/" in pdf_val or "\\" in pdf_val):
            set_fields["pdf_report"] = f"report_{doc['_id']}.pdf"

        if set_fields or unset_fields:
            updated += 1
            if apply:
                update_op = {}
                if set_fields:
                    update_op["$set"] = set_fields
                if unset_fields:
                    update_op["$unset"] = unset_fields
                collection.update_one({"_id": doc["_id"]}, update_op)

    return {"scanned": scanned, "updated": updated, "applied": apply}


def main() -> None:
    parser = argparse.ArgumentParser(description="Scrub legacy PII fields from reports.")
    parser.add_argument("--apply", action="store_true", help="Apply updates in MongoDB.")
    args = parser.parse_args()

    mongo_uri = os.getenv("MONGO_URI", "")
    if not mongo_uri:
        raise RuntimeError("MONGO_URI is required")

    client = MongoClient(mongo_uri)
    db_name = os.getenv("MONGO_DB_NAME", "trustchain_ai")
    col_name = os.getenv("REPORTS_COLLECTION", "reports")
    stats = scrub_collection(client[db_name][col_name], apply=args.apply)
    print(f"scanned={stats['scanned']} updated={stats['updated']} applied={stats['applied']}")


if __name__ == "__main__":
    main()