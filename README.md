# Kochchi Desk: discover the true harness of multi-agent systems

A model is not an agent, and several agents are not a system. In this 90-minute workshop you hand-wire **Kochchi Desk**, a multi-agent helpdesk for a Sri Lankan train booking app, in LangGraph. You build the harness yourself: the loop, the tools, the state, the routing, the memory and a human approval before any refund.

| Notebook | Open in Colab |
|---|---|
| **Student notebook** (start here) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/YOUR_GITHUB_OWNER/multi-agent-harness-workshop/blob/main/notebooks/workshop_student.ipynb) |
| Solution notebook | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/YOUR_GITHUB_OWNER/multi-agent-harness-workshop/blob/main/notebooks/workshop_solution.ipynb) |
| Slide 3 demo (instructor) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/YOUR_GITHUB_OWNER/multi-agent-harness-workshop/blob/main/notebooks/demo_the_problem.ipynb) |

## Student setup in 5 steps

1. Click **Open in Colab** next to the student notebook, then choose **File > Save a copy in Drive** so your work is kept.
2. Have the Gemini API key you were given ready to paste.
3. In Colab, click the **key icon** in the left sidebar, then **Add new secret**. Name it `GOOGLE_API_KEY`, paste your key as the value, and switch on **Notebook access**.
4. Run the first three code cells: install, key and workshop helpers. The key cell should print `Gemini API key loaded: True`.
5. Run the two cells under **A model is not an agent**. If Gemini replies, you are ready.

Never paste your key into a code cell, and never share a notebook that has your key in it.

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

## Repository layout

```
src/support_desk/      the reference implementation, and the single source of truth
  state.py             AgentState and DeskState
  tools.py             mock railway data and the three tools
  agents.py            the model, the prompts and every node
  graph.py             the two graphs, plus helpers to draw and watch them
  workshop.py          friendly error messages and the three checkpoints
notebooks/             generated from src: student, solution and the slide 3 demo
scripts/
  build_notebooks.py   regenerates the notebooks from src
  smoke_test.py        runs the solution once against live Gemini and counts model calls
  record_solution.py   saves a live run's outputs into the solution notebook
tests/                 offline pytest suite with a stub chat model: no key, no network
```

## For maintainers

The package is the source of truth. Change code in `src/support_desk`, then regenerate the notebooks:

```bash
python scripts/build_notebooks.py
```

Run the offline tests (Python 3.11 or newer):

```bash
pip install -r requirements-dev.txt && pytest
```

Check against live Gemini, with the key only in your terminal session:

```bash
read -s GOOGLE_API_KEY && export GOOGLE_API_KEY
```

```bash
python scripts/smoke_test.py
```

```bash
python scripts/record_solution.py
```

Before you share the repo, replace `YOUR_GITHUB_OWNER` in this README with the GitHub account that hosts it, and make the repo public so the Colab badges open for students.

Stack: LangGraph 1.2.25, langchain-google-genai 4.5.4, langchain-core 1.8.5 and Gemini 3.8 Flash (`gemini-3.8-flash`). No deployment, no LangSmith and no extra accounts.
# multi-agent-harness-workshop
