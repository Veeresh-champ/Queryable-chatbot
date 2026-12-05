"""Remove the built-in sample data and all chat history from MongoDB.

Deletes:
  * the built-in sample collections (SPAN companies, IBM HR, Kaggle e-commerce, employees)
  * the project cards that were seeded for them, and their catalog tags
  * every chat thread, saved artifact and answer feedback (chat history)

Users, sessions, API keys and your own uploaded datasets are kept.

Usage (from the project root):

    MONGODB_URI="mongodb+srv://..." python -m scripts.reset_data          # dry run: shows what would go
    MONGODB_URI="mongodb+srv://..." python -m scripts.reset_data --yes    # delete for real
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.config import INTERNAL_COLLECTIONS, settings  # noqa: E402
from backend.db import db  # noqa: E402

SAMPLE_COLLECTIONS = ["span_companies", "ibm_hr_employees", "customers", "orders", "order_items",
                      "products", "sales_cleaned", "employees"]
SAMPLE_PROJECTS = ["span-hr-tech", "ecommerce-sales", "people-analytics"]
CHAT_HISTORY = ["chat_threads", "app_artifacts", "app_feedback"]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--yes", action="store_true", help="actually delete (default is a dry run)")
    args = parser.parse_args()

    existing = set(db.list_collection_names())
    uploaded = {d["_id"] for d in db["app_datasets"].find({}, {"_id": 1})} if "app_datasets" in existing else set()
    print(f"Database: {settings.mongodb_db}")

    samples = [c for c in SAMPLE_COLLECTIONS if c in existing and c not in uploaded]
    print("\nBuilt-in sample collections to drop:")
    for name in samples:
        print(f"  - {name} ({db[name].estimated_document_count():,} documents)")
    if not samples:
        print("  (none)")

    projects = list(db["app_projects"].find({"_id": {"$in": SAMPLE_PROJECTS}}, {"name": 1}))
    print("\nBuilt-in project cards to delete:")
    for p in projects:
        print(f"  - {p['_id']} ({p.get('name')})")
    if not projects:
        print("  (none)")

    print("\nChat history to delete:")
    for name in CHAT_HISTORY:
        print(f"  - {name}: {db[name].count_documents({}):,} documents")

    others = sorted(c for c in existing if c not in INTERNAL_COLLECTIONS and c not in samples
                    and not c.startswith("system."))
    print("\nOther data collections that stay:")
    for name in others:
        print(f"  - {name}{' (uploaded)' if name in uploaded else ''}")
    if not others:
        print("  (none)")

    if not args.yes:
        print("\nDry run: nothing deleted. Re-run with --yes to delete.")
        return

    for name in samples:
        db.drop_collection(name)
    db["app_catalog_meta"].delete_many({"_id": {"$in": SAMPLE_COLLECTIONS}})
    db["app_projects"].delete_many({"_id": {"$in": SAMPLE_PROJECTS}})
    # Datasets of the deleted projects may still be listed in other projects.
    db["app_projects"].update_many({}, {"$pull": {"datasets": {"$in": SAMPLE_COLLECTIONS}}})
    for name in CHAT_HISTORY:
        db[name].delete_many({})
    print("\nDone: built-in data and chat history deleted.")


if __name__ == "__main__":
    main()
