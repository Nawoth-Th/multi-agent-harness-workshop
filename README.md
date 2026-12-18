# Kochchi Desk: discover the true harness of multi-agent systems

A model is not an agent, and several agents are not a system. This workshop walks through **Kochchi Desk**, a multi-agent helpdesk for a Sri Lankan train booking app, hand-wired in LangGraph. The notebook is complete and runs end to end: the loop, the tools, the state, the routing, the memory and a human approval before any refund.

| Notebook | Open in Colab |
|---|---|
| **Workshop notebook** | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/machinelearningzuu/multi-agent-harness-workshop/blob/main/notebooks/kochchi_desk_workshop.ipynb) |

## Run it in Colab in 5 steps

1. Click **Open in Colab** above, then choose **File > Save a copy in Drive** so you can run it and keep your changes.
2. Have your Gemini API key ready to paste.
3. In Colab, click the **key icon** in the left sidebar, then **Add new secret**. Name it `GOOGLE_API_KEY`, paste your key as the value, and switch on **Notebook access**.
4. Run the first three code cells: install, key and workshop helpers. The key cell should print `Gemini API key loaded: True`.
5. Run the two cells under **A model is not an agent**. If Gemini replies, run the rest of the notebook from top to bottom.

Never paste your key into a code cell, and never share a notebook that has your key in it.

## Prefer your own laptop?

Colab needs nothing installed. If you would rather run locally, follow [LOCAL_SETUP.md](LOCAL_SETUP.md): install uv, make an environment, add your key to `.env`, and open the notebook in Jupyter or VS Code.

## What's inside

```mermaid
flowchart LR
    start([START]) --> supervisor
    supervisor -.-> bookings_agent
    supervisor -.-> timetable_agent
    supervisor -.-> done([END])
    bookings_agent -.-> bookings_tools
    bookings_tools --> bookings_agent
    bookings_agent -.-> human_approval
    human_approval -.-> bookings_tools
    human_approval -.-> bookings_agent
    bookings_agent -.-> done
    timetable_agent -.-> timetable_tools
    timetable_tools --> timetable_agent
    timetable_agent -.-> done
```

Solid lines are fixed edges. Dashed lines are choices a node makes at run time with `Command(goto=...)`.

| Part | What it adds |
|---|---|
| Setup | Colab, your key, and one bare model call |
| 1 | One agent, one tool, and a hand-wired loop |
| 2 | A supervisor handing off to two specialists, with shared state and streaming |
| 3 | Memory in one SQLite file (episodic, semantic, procedural, with vector search), then a refund that waits for `interrupt()` |

## Memory and traces

- **Memory:** Part 3 keeps long-term memory in `data/kochchi_memory.db`, a git-ignored working copy of the seeded `data/kochchi_memory_seed.db`. `SqliteSaver` stores every conversation thread (episodic). `SqliteStore` stores railway facts (semantic) and desk procedures (procedural) with Gemini embeddings, searched with the sqlite-vec extension. Open the file in any SQLite viewer: the views `long_term_memory` and `episodic_memory` show it as plain rows.
- **Langfuse (optional):** add `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` and `LANGFUSE_BASE_URL` to `.env` or Colab Secrets. Agent prompts then load from Langfuse prompt management, and every `watch()` run is a trace showing each model call's prompt version, tokens, cost and latency. Without the keys, nothing is sent anywhere.

## The Kochchi Desk API

The agents' tools call a small mock API on Railway: https://kochchi-api-production.up.railway.app. Its source is [api/kochchi_api.ts](api/kochchi_api.ts).

| Endpoint | Tool |
|---|---|
| `GET /bookings/{id}` | `lookup_booking` |
| `GET /trains?origin=&destination=&travel_class=` | `search_trains` |
| `POST /bookings/{id}/cancel` with `{"reason": ...}` | `cancel_booking` |
| `POST /reset` | `reset_bookings` |

Each notebook sends its own `X-Session-Id`, so your cancellations never change anyone else's bookings. If the API cannot be reached, the tools answer from the same data held locally in `src/support_desk/backend.py`. To stay offline on purpose, set `KOCHCHI_API` to an empty string.

The trains, fares and bookings are made up for the workshop. They are not a real timetable.

Stack: LangGraph 1.2.25, langchain-google-genai 4.5.4, langchain-core 1.8.5 and Gemini 3.8 Flash (`gemini-3.8-flash`), with three fallback models. No LangSmith and no extra accounts.
