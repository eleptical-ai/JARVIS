"""Dependency-free local retrieval index for Eleptical's GitHub knowledge JSONL.

Uses SQLite FTS5 when available. Stores document chunks and source provenance.
Does not train model weights or send collected data to a cloud service.
"""
from __future__ import annotations
import argparse, json, re, sqlite3
from pathlib import Path
from typing import Iterator

def chunks(text: str, size: int = 1200, overlap: int = 180) -> Iterator[str]:
    if size < 100 or overlap < 0 or overlap >= size:
        raise ValueError("Require size >= 100 and 0 <= overlap < size")
    text = re.sub(r"\s+", " ", text).strip()
    start = 0
    while start < len(text):
        part = text[start:start + size].strip()
        if part:
            yield part
        if start + size >= len(text):
            break
        start += size - overlap

def connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.execute("""CREATE TABLE IF NOT EXISTS documents (
        id INTEGER PRIMARY KEY, repo TEXT NOT NULL, path TEXT NOT NULL,
        source_url TEXT NOT NULL, license TEXT NOT NULL, chunk_no INTEGER NOT NULL,
        content TEXT NOT NULL, UNIQUE(repo,path,chunk_no))""")
    try:
        conn.execute("""CREATE VIRTUAL TABLE IF NOT EXISTS documents_fts USING fts5(
            repo, path, content, source_url, content='documents', content_rowid='id')""")
        conn.executescript("""
        CREATE TRIGGER IF NOT EXISTS documents_ai AFTER INSERT ON documents BEGIN
          INSERT INTO documents_fts(rowid,repo,path,content,source_url)
          VALUES(new.id,new.repo,new.path,new.content,new.source_url);
        END;
        CREATE TRIGGER IF NOT EXISTS documents_ad AFTER DELETE ON documents BEGIN
          INSERT INTO documents_fts(documents_fts,rowid,repo,path,content,source_url)
          VALUES('delete',old.id,old.repo,old.path,old.content,old.source_url);
        END;
        """)
    except sqlite3.OperationalError as exc:
        conn.close()
        raise RuntimeError("This Python SQLite build does not support FTS5.") from exc
    conn.commit()
    return conn

def index_jsonl(input_path: str, db_path: str) -> int:
    conn = connect(db_path)
    added = 0
    with Path(input_path).open(encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            if not line.strip(): continue
            row = json.loads(line)
            required = ("repo", "path", "source_url", "license", "content")
            if any(not isinstance(row.get(k), str) for k in required):
                raise ValueError(f"line {line_no} missing required string metadata")
            for n, part in enumerate(chunks(row["content"])):
                conn.execute("""INSERT OR IGNORE INTO documents
                    (repo,path,source_url,license,chunk_no,content) VALUES(?,?,?,?,?,?)""",
                    (row["repo"],row["path"],row["source_url"],row["license"],n,part))
                added += conn.execute("SELECT changes()").fetchone()[0]
    conn.commit()
    conn.close()
    return added

def search(db_path: str, query: str, limit: int = 5) -> list[dict]:
    if not query.strip(): return []
    # Treat terms as literals to avoid FTS query syntax errors.
    terms = re.findall(r"[\w.-]+", query, flags=re.UNICODE)
    if not terms: return []
    fts_query = " AND ".join('"' + term.replace('"','""') + '"' for term in terms[:12])
    conn = connect(db_path)
    rows = conn.execute("""SELECT d.repo,d.path,d.source_url,d.license,d.content,
        bm25(documents_fts) AS score
        FROM documents_fts JOIN documents d ON d.id=documents_fts.rowid
        WHERE documents_fts MATCH ? ORDER BY score LIMIT ?""", (fts_query, max(1,min(limit,20)))).fetchall()
    conn.close()
    return [dict(zip(("repo","path","source_url","license","content","score"), row)) for row in rows]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    ix=sub.add_parser("index"); ix.add_argument("--input",required=True); ix.add_argument("--db",default="data/eleptical_knowledge.sqlite")
    q=sub.add_parser("search"); q.add_argument("--query",required=True); q.add_argument("--db",default="data/eleptical_knowledge.sqlite"); q.add_argument("--limit",type=int,default=5)
    args=p.parse_args()
    if args.command=="index":
        print(f"Added {index_jsonl(args.input,args.db)} chunks to {args.db}")
    else:
        for item in search(args.db,args.query,args.limit):
            print(json.dumps(item,ensure_ascii=False))
if __name__=="__main__": main()
