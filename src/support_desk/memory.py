"""Long-term memory in one SQLite file: episodic, semantic and procedural.

- Episodic: SqliteSaver keeps every conversation thread, so it survives a restart.
- Semantic: facts about the railway, found by meaning (vector search).
- Procedural: how the desk should handle a situation, found by meaning too.

Semantic and procedural memory live in LangGraph's SqliteStore. Its vector
search comes from sqlite-vec, a SQLite extension, so no separate vector
database is needed. All of it is made up for the workshop.
"""

import os
import shutil
import sqlite3
from pathlib import Path

import httpx
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.store.sqlite import SqliteStore

# Everything memory lives in data/: the seeded copy (in git) and your working copy (git-ignored).
SEED_DB = "kochchi_memory_seed.db"
MEMORY_DB = "kochchi_memory.db"
SEED_URL = ("https://raw.githubusercontent.com/machinelearningzuu/"
            "multi-agent-harness-workshop/main/data/" + SEED_DB)
EMBEDDING_MODEL = "gemini-embedding-001"
EMBEDDING_DIMS = 768

# Semantic memory: facts about the railway, one per item.
FACTS = {
    "bicycles": "Bicycles travel in the guard's van for LKR 200 per journey. "
                "Bring the bicycle to the station 30 minutes before departure.",
    "pets": "Pets: cats, dogs and other small pets may travel in a closed carrier in "
            "second and third class. No pets in the observation car.",
    "students": "Students with a valid university ID get 25% off third-class fares.",
    "observation": "Observation car seats on the Kandy to Ella line sell out fast. "
                   "Booking opens 30 days before travel.",
    "food": "There is no dining car. Hot food is sold on the platforms at "
            "Peradeniya and Nanu Oya.",
}

# Procedural memory: how to handle a situation, one per item.
PROCEDURES = {
    "cancellation": "Cancellation and refund: after the booking is cancelled, tell the "
                    "passenger the refund amount in LKR and that it reaches their card "
                    "in 5 working days.",
    "delay": "Delayed train: if the train arrived more than two hours late, apologise and "
             "tell the passenger they can claim a 50% voucher at kochchi.lk/delay. "
             "The booking stays as it is.",
    "lost_ticket": "Lost ticket: the e-ticket can be sent again, free of charge, to the "
                   "phone number on the booking. Nothing else needs to change.",
    "waitlist": "Waitlisted booking: a waitlisted seat is confirmed by SMS up to 24 hours "
                "before departure. If it is not confirmed, the full fare is refunded "
                "automatically.",
    "seat_change": "Seat change: seats cannot be changed online. The passenger can change "
                   "it at any station counter with the booking ID.",
}

# Episodic memory: one earlier conversation, already in the file.
PAST_THREAD = "ayesha-last-week"
PAST_CHAT = [
    HumanMessage("Hi, is there a dining car on the Udarata Menike?"),
    AIMessage("There is no dining car, but hot food is sold at Peradeniya and Nanu Oya."),
    HumanMessage("Thanks. My booking is KD1002. Which seat do I have?"),
    AIMessage("KD1002 is seat 2B-31, second class, Colombo Fort to Ella on 22 Dec."),
]


# Two read-only views, so the file is easy to browse in a SQLite viewer (VS Code, DB Browser).
VIEWS = """
CREATE VIEW IF NOT EXISTS long_term_memory AS
    SELECT s.prefix AS kind, s.key, json_extract(s.value, '$.text') AS text,
           length(v.embedding) / 4 AS embedding_numbers, s.updated_at
    FROM store s LEFT JOIN store_vectors v ON v.prefix = s.prefix AND v.key = s.key;
CREATE VIEW IF NOT EXISTS episodic_memory AS
    SELECT thread_id,
           json_extract(CAST(metadata AS TEXT), '$.step') AS step,
           json_extract(CAST(metadata AS TEXT), '$.source') AS source
    FROM checkpoints;
"""


def data_dir() -> Path:
    """The repo's data/ folder (from the repo root or notebooks/), or ./data on Colab."""
    for candidate in (Path("data"), Path("..") / "data"):
        if (candidate / SEED_DB).exists():
            return candidate
    Path("data").mkdir(exist_ok=True)
    return Path("data")


def get_memory_db() -> str:
    """Your working memory file, data/kochchi_memory.db, started from the seeded copy."""
    folder = data_dir()
    working, seed = folder / MEMORY_DB, folder / SEED_DB
    if working.exists():
        return str(working)
    if seed.exists():  # running inside the repo
        shutil.copy(seed, working)
        return str(working)
    try:  # running on Colab: fetch the seeded copy from GitHub
        response = httpx.get(SEED_URL, timeout=20, follow_redirects=True)
        response.raise_for_status()
        working.write_bytes(response.content)
    except httpx.HTTPError:
        pass  # open_memory() creates an empty file; seed_memory() fills it
    return str(working)


def embeddings_index(embed=None) -> dict | None:
    """The vector index config: Gemini embeddings, or None when there is no key."""
    if embed is None:
        if not os.environ.get("GOOGLE_API_KEY"):
            return None
        from langchain_google_genai import GoogleGenerativeAIEmbeddings
        embed = GoogleGenerativeAIEmbeddings(model=EMBEDDING_MODEL,
                                             output_dimensionality=EMBEDDING_DIMS)
    return {"dims": EMBEDDING_DIMS, "embed": embed, "fields": ["text"]}


def open_memory(path: str, embed=None) -> tuple[SqliteSaver, SqliteStore]:
    """Open the memory file: a checkpointer for episodes, a store for facts and procedures."""
    saver = SqliteSaver(sqlite3.connect(path, check_same_thread=False))
    saver.setup()
    store_conn = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
    try:
        store = SqliteStore(store_conn, index=embeddings_index(embed))
        store.setup()
    except Exception:  # noqa: BLE001  no sqlite-vec here: keep the store, lose the ranking
        store = SqliteStore(store_conn)
        store.setup()
        print("Vector search is unavailable here, so memory is loaded without ranking.")
    store_conn.executescript(VIEWS)
    return saver, store


# Threads the notebook writes to. Clearing them lets Part 3 run again from the start.
DEMO_THREADS = [PAST_THREAD, "bike", "delay", "passenger-1", "passenger-2"]


def reset_demo_threads(saver: SqliteSaver) -> None:
    """Forget the notebook's demo conversations (facts and procedures stay)."""
    for thread_id in DEMO_THREADS:
        saver.delete_thread(thread_id)


def seed_memory(store: SqliteStore, graph=None) -> None:
    """Write the facts, the procedures and the earlier conversation, unless already there."""
    if not store.search(("facts",), limit=1):  # embeds 10 short texts, once
        for key, text in FACTS.items():
            store.put(("facts",), key, {"text": text})
        for key, text in PROCEDURES.items():
            store.put(("procedures",), key, {"text": text})
    if graph is not None:  # a desk built with this file's checkpointer
        past = {"configurable": {"thread_id": PAST_THREAD}}
        if not graph.get_state(past).values:
            graph.update_state(past, {"messages": PAST_CHAT, "active_agent": "bookings_agent"},
                               as_node="supervisor")
