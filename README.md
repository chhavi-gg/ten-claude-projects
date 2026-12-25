# Ten Claude API Projects

![Ten projects from a letter in plain words to a help page that shows its proof](docs/cover.jpg)

Ten small projects, from one difficult letter to a help page that shows its proof. Each is one short Python file, and every one runs **without a key**, using example replies.

## Start

You need [Python](https://www.python.org/downloads/) 3.10 or newer.

```bash
git clone https://github.com/chhavi-gg/ten-claude-projects.git
cd ten-claude-projects
python 1_plain_words.py
```

To use the real model, install the package and sign in. You need a Claude Console account, and real requests [cost money](https://platform.claude.com/docs/en/about-claude/pricing).

```bash
python -m pip install anthropic
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
```

After `ant auth login`, tell the projects to leave practice mode. On Mac or Linux: `export ANTHROPIC_PROFILE=default`. In PowerShell: `$env:ANTHROPIC_PROFILE = "default"`. With a key, you don't need this.

## Basic

### 1. Put a letter in plain words

![How it works](docs/1.jpg)

```bash
python 1_plain_words.py data/letter.txt
```

**You learn:** Say who the reader is and what they need to do next. That beats "make it simple". [Read the code](1_plain_words.py)

### 2. Turn a meeting into tasks

![How it works](docs/2.jpg)

```bash
python 2_meeting_tasks.py data/meeting.txt
```

**You learn:** Ask for a fixed shape: who, what and by when. If nobody was named, it says so. [Read the code](2_meeting_tasks.py)

### 3. Practise an interview

![How it works](docs/3.jpg)

```bash
python 3_mock_interview.py "junior web developer"
```

**You learn:** The model remembers nothing by itself. Your code sends the whole chat every time. [Read the code](3_mock_interview.py)

## Middle

### 4. Ask a PDF

![How it works](docs/4.jpg)

```bash
python 4_ask_pdf.py "What is the deposit?" data/headset-guide.pdf
```

**You learn:** Get the page and the exact words with the answer, so anyone can check it. [Read the code](4_ask_pdf.py)

### 5. Find a gift that's in stock

![How it works](docs/5.jpg)

```bash
python 5_gift_finder.py "Something for my mother, under 500"
```

**You learn:** Give the model a tool to search your real list, so it can't make up a product. [Read the code](5_gift_finder.py)

### 6. Pay less for long text

![How it works](docs/6.jpg)

```bash
python 6_pay_less.py
```

**You learn:** Put the long part first and cache it. The next questions cost much less. [Read the code](6_pay_less.py)

### 7. Do a big job at half price

![How it works](docs/7.jpg)

```bash
python 7_half_price.py data/products.csv
```

Run it again later to get the result.

**You learn:** If it can wait, send it as a batch. Come back later and match answers by their id. [Read the code](7_half_price.py)

## Advanced

### 8. Tidy a folder

![How it works](docs/8.jpg)

```bash
python 8_tidy_folder.py
```

It starts with a practice folder. For your own, add its name, and try a copy first.

**You learn:** An agent can suggest each move. Your code keeps it inside the folder, and you say yes. [Read the code](8_tidy_folder.py)

### 9. Writer and editor

![How it works](docs/9.jpg)

```bash
python 9_writer_and_editor.py "a Wednesday workshop on headsets"
```

**You learn:** Use two prompts: one writes, one checks against your list. Always limit the rounds. [Read the code](9_writer_and_editor.py)

### 10. A help page with proof

![How it works](docs/10.jpg)

```bash
python 10_help_page.py
```

Then open `http://localhost:8000`. Without a key it only matches words, so try "How much is the deposit?".

**You learn:** Everything together: a page, your handbook, answers with proof, and a daily limit. [Read the code](10_help_page.py)

## If something goes wrong

| What you see | What to do |
|---|---|
| Still in practice mode after signing in | Set `ANTHROPIC_PROFILE` in the same window, as shown above. |
| `credit balance is too low` | Add credit under Billing in the Console. |
| `400` about data retention | `claude-opus-5-6` needs 30-day data retention. Set `CLAUDE_MODEL` to another model. |

## Good to know

- The code is tested with the real `anthropic` package and a stand-in for the network, not with a paid key yet. If a step fails for you, please open an issue.
- If the model's safety check stops a request, another model may answer it, and you pay for the one that answers. Batches (project 7) don't do this.
- `claude-opus-5-6` keeps requests for 30 days.

## Check your changes

```bash
python -m unittest
```

Next: [Ten OpenAI Projects](https://github.com/chhavi-gg/ten-openai-projects) · [Ten AI Agent Projects](https://github.com/chhavi-gg/ten-agent-projects) · [MIT licence](LICENSE)
