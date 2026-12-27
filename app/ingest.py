"""Load data/policies/*.md into policy_chunks. Run: python -m app.ingest

Each "## " section becomes one chunk, so a citation points to a real section.
Uses the admin connection because the app's own role can only read policies.
"""
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from pgvector.psycopg import register_vector

from app.embeddings import embed_passages

POLICY_DIR = Path(__file__).resolve().parent.parent / "data" / "policies"


def split_sections(text):
    """Return (section title, section body) pairs from a markdown document."""
    sections = []
    for part in text.split("\n## ")[1:]:
        title, _, body = part.partition("\n")
        sections.append((title.strip(), body.strip()))
    return sections


def ingest():
    chunks = []
    for path in sorted(POLICY_DIR.glob("*.md")):
        for title, body in split_sections(path.read_text(encoding="utf-8")):
            chunks.append((path.name, title, body))
    if not chunks:
        raise SystemExit(f"No policy sections found in {POLICY_DIR}")

    # The title is embedded with the body because it often holds the key words.
    vectors = embed_passages([f"{title}\n{body}" for _, title, body in chunks])

    # One transaction: if an insert fails, the old chunks are kept.
    with psycopg.connect(os.environ["ADMIN_DATABASE_URL"]) as conn:
        register_vector(conn)
        conn.execute("DELETE FROM policy_chunks")
        for (source, title, body), vector in zip(chunks, vectors):
            conn.execute(
                "INSERT INTO policy_chunks (source, section, content, embedding)"
                " VALUES (%s, %s, %s, %s)",
                (source, title, body, vector),
            )
    return len(chunks)


if __name__ == "__main__":
    load_dotenv()
    print(f"Stored {ingest()} policy chunks")
