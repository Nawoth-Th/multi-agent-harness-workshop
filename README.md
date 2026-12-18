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
| 3 | Memory with `InMemorySaver`, then a refund that waits for `interrupt()` |

The trains, fares and bookings are made up for the workshop. They are not a real timetable.

Stack: LangGraph 1.2.25, langchain-google-genai 4.5.4, langchain-core 1.8.5 and Gemini 3.8 Flash (`gemini-3.8-flash`). No deployment, no LangSmith and no extra accounts.
