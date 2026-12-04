
from app.services.vector_store import collection

USER_ID = "f06ea49b-102e-4314-ae10-570c0e10b1c4"

# Fetch all existing records.
records = collection.get(include=["metadatas"])

if not records["ids"]:
    print("No existing records found.")
else:
    updated_count = 0

    for chunk_id, metadata in zip(
        records["ids"],
        records["metadatas"]
    ):
        # Only migrate records that do not already have an owner.
        if not metadata.get("user_id"):
            metadata["user_id"] = USER_ID

            collection.update(
                ids=[chunk_id],
                metadatas=[metadata]
            )

            updated_count += 1

    print(f"Migration completed: {updated_count} chunks updated.")

    # Verify ownership.
    result = collection.get(
        where={"user_id": USER_ID},
        include=["metadatas"]
    )

    print(f"Verified chunks: {len(result['ids'])}")
