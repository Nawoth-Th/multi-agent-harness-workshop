# Run the workshop on your own computer

Colab is the easiest way to do the workshop, and you need nothing installed for it. Use this guide only if you would rather run the workshop notebook on your own laptop. It takes about 10 minutes and works on macOS, Linux and Windows.

You will install **uv** (a fast Python installer), make a private Python environment for this workshop, add your Gemini key, and open the notebook in Jupyter or VS Code. You do not need Conda, and you do not need Python installed first: uv downloads the right Python for you.

## 1. Install uv

**macOS or Linux**, in Terminal:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

**Windows**, in PowerShell:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Close the terminal, open a new one, and check it worked:

```bash
uv --version
```

If you see `command not found`, open another new terminal. The installer adds uv to your PATH, and only new terminals see it.

## 2. Get the workshop files

Either clone the repo:

```bash
git clone https://github.com/machinelearningzuu/multi-agent-harness-workshop.git
```

or, on the GitHub page, click **Code > Download ZIP** and unzip it. Then move into the folder:

```bash
cd multi-agent-harness-workshop
```

Run every command below from inside this folder.

## 3. Make the environment

**If you use Anaconda or Miniconda, switch it off first**, or the packages can land in your Conda environment instead of this project's:

```bash
conda deactivate
```

Create the environment with Python 3.12. `--seed` adds pip, which the notebook's install cell needs:

```bash
uv venv --seed --python 3.12
```

Activate it. **Do this every time you open a new terminal for the workshop.**

macOS or Linux:

```bash
source .venv/bin/activate
```

Windows (PowerShell):

```powershell
.venv\Scripts\activate
```

Your prompt now starts with `(multi-agent-harness-workshop)` or `(.venv)`. Install the pinned packages, Jupyter, and a kernel so Jupyter can find this environment:

```bash
uv pip install -r requirements.txt jupyterlab ipykernel
```

```bash
python -m ipykernel install --sys-prefix --name kochchi-desk --display-name "Kochchi Desk (.venv)"
```

## 4. Add your Gemini key

Copy the example file to `.env`.

macOS or Linux:

```bash
cp .env.example .env
```

Windows (PowerShell):

```powershell
copy .env.example .env
```

Open `.env` in any text editor and paste your key after the `=`, with no spaces or quotes:

```
GOOGLE_API_KEY=your-key-here
```

Langfuse is optional. To send traces to your own Langfuse project, also fill in `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` and `LANGFUSE_BASE_URL`. Leave them empty to skip it.

`.env` is ignored by git, so it will not be committed. Never paste the key into a notebook cell, and never share your `.env` file.

## 5. Open the notebook

### Option A: JupyterLab

With the environment still active, start Jupyter:

```bash
uv run jupyter lab notebooks/kochchi_desk_workshop.ipynb
```

Your browser opens the notebook. At the top right, check the kernel says **Kochchi Desk (.venv)**. If it does not, click it and choose that kernel.

### Option B: VS Code

1. Install the **Python** and **Jupyter** extensions.
2. **File > Open Folder** and open `multi-agent-harness-workshop`.
3. Open `notebooks/kochchi_desk_workshop.ipynb`.
4. Click **Select Kernel** at the top right and choose **Kochchi Desk (.venv)**, or **Python Environments > .venv**.

You do not need to load the key yourself: the notebook's key cell finds `.env` in the workshop folder and reads it.

## 6. Run it

Run the cells from the top, as in Colab:

1. The install cell runs quickly, because everything is already installed. You can skip it.
2. The key cell reads `.env` and should print `Gemini API key loaded: True`. If it prints `False`, the key line in `.env` is empty or misspelled: check step 4.
3. Run the rest of the notebook from top to bottom.

## If something goes wrong

| What you see | Fix |
|---|---|
| `uv: command not found` | Open a new terminal. On Windows, restart PowerShell |
| `No module named pip` when the install cell runs | The environment was made without `--seed`. Delete the `.venv` folder and repeat step 3 |
| `No module named langgraph` in the notebook | The wrong kernel is selected. Choose **Kochchi Desk (.venv)** |
| Packages went into Conda, or `uv pip install` says `Using Python ... environment at: .../anaconda3` | Run `conda deactivate`, activate `.venv` (step 3), and install again |
| The key cell fails with `No module named 'google.colab'` | No `.env` was found, so it tried Colab Secrets. Create `.env` in the workshop folder (step 4) |
| The key cell prints `False` | `.env` was found but the key is missing. It must read `GOOGLE_API_KEY=your-key` with no spaces or quotes |
| The graph prints as text, not a picture | The picture comes from a web service that some networks block. The text is the same graph. Carry on |
| `Gemini rate limit reached (HTTP 429)` | Wait about 30 seconds and re-run the cell |

## Clean up afterwards

Everything lives inside the workshop folder. To remove it, delete the folder. To keep the folder but drop the environment, delete `.venv`. uv itself can stay: it is a single small program.
