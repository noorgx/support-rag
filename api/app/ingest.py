"""Load help pages: only changed pages (sha) are re-chunked and re-embedded; removed pages are deleted."""
import hashlib
from pathlib import Path

from .chunking import split, title_of
from .config import settings
from .db import conn, migrate
from .models import embed


def doc_id(path: Path, root: Path) -> str:
    rel = path.relative_to(root).as_posix()
    return rel[rel.index("doc/") + 4:] if "doc/" in rel else rel


def url_of(doc: str) -> str:
    page = doc.removesuffix(".md").removesuffix("/_index")
    return settings.docs_base_url + page + "/"


def ingest(root: Path) -> dict:
    migrate()
    files = sorted(p for p in root.rglob("*.md") if p.is_file())
    seen, changed, chunks_written = set(), 0, 0
    with conn() as c:
        known = dict(c.execute("select id, sha from docs").fetchall())
        for f in files:
            md = f.read_text(encoding="utf-8")
            did = doc_id(f, root)
            seen.add(did)
            sha = hashlib.sha256(md.encode()).hexdigest()
            if known.get(did) == sha:
                continue
            title = title_of(md, did)
            parts = split(md, title)
            if not parts:
                continue
            vecs = embed([f"{p.heading}\n{p.body}" for p in parts])
            with c.transaction():
                c.execute("insert into docs (id, title, url, sha) values (%s,%s,%s,%s) on conflict (id) do update set title=excluded.title, "
                          "url=excluded.url, sha=excluded.sha, updated_at=now()", (did, title, url_of(did), sha))
                c.execute("delete from chunks where doc_id = %s", (did,))
                with c.cursor() as cur:
                    cur.executemany("insert into chunks (doc_id, ord, heading, body, embedding) values (%s,%s,%s,%s,%s)",
                                    [(did, i, p.heading, p.body, v) for i, (p, v) in enumerate(zip(parts, vecs))])
            changed += 1
            chunks_written += len(parts)
        gone = set(known) - seen
        if gone:
            c.execute("delete from docs where id = any(%s)", (list(gone),))
        total = c.execute("select count(*) from chunks").fetchone()[0]
    return {"pages": len(files), "changed": changed, "removed": len(gone), "chunks_written": chunks_written, "chunks_total": total}


if __name__ == "__main__":
    import json, sys, time
    t = time.time()
    r = ingest(Path(sys.argv[1] if len(sys.argv) > 1 else "/data/docs"))
    r["seconds"] = round(time.time() - t, 1)
    print(json.dumps(r))
