# Kochchi Desk: discover the true harness of multi-agent systems

A model is not an agent, and several agents are not a system. In this 90-minute workshop you hand-wire **Kochchi Desk**, a multi-agent helpdesk for a Sri Lankan train booking app, in LangGraph. You build the harness yourself: the loop, the tools, the state, the routing, the memory and a human approval before any refund.

| Notebook | Open in Colab |
|---|---|
| **Student notebook** (start here) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/machinelearningzuu/multi-agent-harness-workshop/blob/main/notebooks/workshop_student.ipynb) |

## Student setup in 5 steps

1. Click **Open in Colab** next to the student notebook, then choose **File > Save a copy in Drive** so your work is kept.
2. Have the Gemini API key you were given ready to paste.
3. In Colab, click the **key icon** in the left sidebar, then **Add new secret**. Name it `GOOGLE_API_KEY`, paste your key as the value, and switch on **Notebook access**.
4. Run the first three code cells: install, key and workshop helpers. The key cell should print `Gemini API key loaded: True`.
5. Run the two cells under **A model is not an agent**. If Gemini replies, you are ready.

Never paste your key into a code cell, and never share a notebook that has your key in it.

## Prefer your own laptop?

Colab needs nothing installed. If you would rather run locally, follow [LOCAL_SETUP.md](LOCAL_SETUP.md): install uv, make an environment, add your key to `.env`, and open the notebook in Jupyter or VS Code.

## What you build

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

| Part | Minutes | You build |
|---|---|---|
| Setup | 0 to 10 | Colab, your key, and one bare model call |
| 1 | 10 to 35 | One agent, one tool, and a hand-wired loop |
| 2 | 35 to 65 | A supervisor handing off to two specialists, with shared state and streaming |
| 3 | 65 to 80 | Memory with `InMemorySaver`, then a refund that waits for `interrupt()` |

The trains, fares and bookings are made up for the workshop. They are not a real timetable.

Stack: LangGraph 1.2.25, langchain-google-genai 4.5.4, langchain-core 1.8.5 and Gemini 3.8 Flash (`gemini-3.8-flash`). No deployment, no LangSmith and no extra accounts.
