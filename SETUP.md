# Setup, step by step

Written for someone who has never run code before. Nothing here assumes prior
knowledge. It takes about 30 minutes, most of it waiting for downloads.

If something goes wrong, note the exact error message and ask — error messages
look alarming but they are usually one missing thing.

---

## Vocabulary, so the rest makes sense

| Word | What it actually means |
|---|---|
| **Terminal** | An app on your Mac where you type commands instead of clicking. |
| **Python** | The programming language this project is written in. |
| **package** | Someone else's code you install and use, like `pandas` for tables. |
| **virtual environment** (`.venv`) | A private box of packages that belongs to this project only, so projects can't break each other. |
| **repository** / **repo** | A project folder that git is tracking. |
| **git** | Software that records every version of your files. |
| **GitHub** | A website that stores repos online so you don't lose them. |
| **Streamlit** | The tool that turns Python into a web dashboard. |

---

## Step 1 — Open Terminal

Press `Cmd` + `Space`, type `Terminal`, press Enter.

A window opens with a line of text ending in `%`. That is the prompt, waiting
for you. You type a command, press Enter, it runs.

Two things worth knowing immediately:

- **Nothing you type is dangerous unless it deletes things.** No command in this
  guide deletes anything.
- **When a command finishes, you get the `%` prompt back.** If you don't get it
  back, the command is still running. That is normal for the dashboard.

---

## Step 2 — Install Python

macOS has a version of Python, but it is the one the system uses for itself and
is the wrong one to build on.

1. Go to <https://www.python.org/downloads/macos/>
2. Download the latest **macOS 64-bit universal2 installer**.
3. Open the downloaded file and click through the installer.

Then check it worked. In Terminal, type this and press Enter:

```
python3 --version
```

You should see something like `Python 3.13.1`. Any `3.11` or newer is fine.

---

## Step 3 — Install git (and the command line tools)

Type:

```
git --version
```

If a window pops up offering to install "command line developer tools", click
**Install** and wait. That gives you `git` and `make`, both of which this
project uses. If instead you see a version number, you already have them.

---

## Step 4 — Decide where the project lives

I suggest a folder in your home directory, not inside your Roblox folder:

```
/Users/andrewli/Projects/biointel
```

Create it by typing these two lines, one at a time:

```
mkdir -p ~/Projects
cd ~/Projects
```

`mkdir` makes a folder. `cd` means "change directory" — it moves you into it,
like double-clicking a folder in Finder. From now on the Terminal is "inside"
`~/Projects`, and commands run relative to there.

The `~` is shorthand for your home folder, `/Users/andrewli`.

Then put the `biointel` folder I made into `~/Projects`. (I can copy it onto
your Mac directly — see the message in the thread.)

Now move into the project:

```
cd ~/Projects/biointel
```

Check you are in the right place:

```
ls
```

`ls` lists what's here. You should see `README.md`, `Makefile`, `src`, `data`
and the rest.

---

## Step 5 — Make the virtual environment

Still inside `~/Projects/biointel`, type:

```
python3 -m venv .venv
```

That creates a hidden folder called `.venv` holding a private copy of Python.
Nothing appears to happen; that's fine.

Now switch it on:

```
source .venv/bin/activate
```

Your prompt now starts with `(.venv)`. That is how you know the private box is
active.

**You have to do this every time you open a new Terminal window.** If a command
later fails with "command not found", this is almost always why. Just run the
`source` line again.

---

## Step 6 — Install the packages

```
pip install -r requirements.txt
```

This reads `requirements.txt` and downloads everything listed. It prints a lot
and takes a few minutes. It is done when you get the `%` prompt back.

---

## Step 7 — Run it

Four commands, in order. Each one prints what it did.

```
make data
make features
make train
make app
```

- `make data` gathers the raw data.
- `make features` builds one tidy table of genes.
- `make train` scores and ranks them.
- `make app` opens the dashboard in your browser.

`make app` keeps running — that's the web server staying alive. Leave that
Terminal window alone while you use the dashboard. Press `Ctrl` + `C` in it to
stop.

If `make` isn't available for any reason, these do exactly the same thing:

```
python -m src.sources.collect
python -m src.features.build_table
python -m src.model.train
streamlit run src/app/Home.py
```

### What you should see

A page titled **BioIntel AI** with a table of 50 genes ranked by score, and
three tabs in the left sidebar: Home, Target detail, Methods.

**These are real numbers.** `make data` and `make features` call Open Targets,
ChEMBL and ClinicalTrials.gov for real, so the ranking reflects what those
databases actually say today. The Methods page lists which column came from
which database, and what the figures do not mean.

Two things to expect the first time:

- **It is slow once.** Building the table asks ChEMBL and ClinicalTrials.gov
  about each of the 50 genes in turn, which takes about a minute. Every
  answer is saved in `data/raw/`, so the next run takes seconds.
- **Most genes show zero drugs.** That is correct, not a bug. Only about ten of
  the top fifty pancreatic cancer genes have a drug recorded against them. The
  other forty are the ones the project is actually interested in.

If you have no internet, run `make offline` instead. It uses saved copies of
real API responses in `data/raw/sample/` and produces exactly the same ranking.
Refresh those copies with `make snapshot` when you next have a connection.

---

## Step 8 — Put it on GitHub

Worth doing before you write anything real. It backs up your work, gives you a
history of every change, and is where Streamlit deploys the dashboard from for
free.

The easy way, no commands:

1. Make a free account at <https://github.com/signup>.
2. Download **GitHub Desktop** from <https://desktop.github.com> and sign in.
3. In GitHub Desktop: **File → Add Local Repository**, choose
   `~/Projects/biointel`. It will offer to create a repository — accept.
4. Click **Publish repository**. Keep **"Keep this code private"** ticked.
5. From then on: GitHub Desktop shows every file you changed. Type a short note
   in the box ("add ChEMBL client"), click **Commit**, then **Push origin**.

Commit whenever something works. A commit is a save point you can return to.

Your `.gitignore` already stops raw downloads, your `.venv` and any `.env`
secrets from being uploaded. You don't need to think about it.

---

## Step 9 — Day-to-day

Each time you sit down to work:

```
cd ~/Projects/biointel
source .venv/bin/activate
```

Then work, and before you stop, commit in GitHub Desktop.

Two commands worth knowing:

```
make test    # checks the gene-joining logic still works. Run after any change.
make lint    # checks code style. Harmless to ignore while learning.
```

---

## When something breaks

| Message | What it means | Fix |
|---|---|---|
| `command not found: python` | The virtual environment isn't on. | `source .venv/bin/activate` |
| `No module named pandas` | Packages not installed, or wrong environment. | Activate, then `pip install -r requirements.txt` |
| `No such file or directory` | You're in the wrong folder. | `pwd` shows where you are; `cd ~/Projects/biointel` |
| `missing separator` from make | A tab in the Makefile became spaces. | Undo your edit to `Makefile` |
| `No ranking found yet` in the app | The pipeline hasn't run. | `make data && make features && make train` |
| Port 8501 already in use | A dashboard is still running elsewhere. | `Ctrl` + `C` in that window, or restart Terminal |

The general rule: read the **last** line of an error first. Everything above it
is usually just the path the computer took to get there.
