# QuizPrep Bot — WhatsApp RAG Study Assistant

A WhatsApp bot that searches your own course materials and returns a formatted `.docx` study guide.

This version is updated for the course folders shown in your screenshot:

- `COAL`
- `Discreat Structures`
- `DSA`
- `Elective`
- `LA`
- `Some Notes`
- `TOA`

You can ask from WhatsApp like:

```text
/quiz la "eigenvalues"
/quiz dsa "binary search tree"
/quiz toa "finite automata"
/quiz coal "8086 registers"
/quiz ds "mathematical induction"
```

---

## What this project does

1. You place PDFs/notes/slides inside course folders.
2. The Python backend extracts text and builds searchable BM25 indexes.
3. WhatsApp receives a `/quiz` command.
4. The bot sends the course + topic to the backend API.
5. Groq AI generates an exam-focused study document using only your uploaded material.
6. The bot sends the `.docx` file back to WhatsApp.

---

## Project structure

```text
quizprep-bot/
├── knowledge-base/
│   ├── COAL/
│   ├── Discreat Structures/
│   ├── DSA/
│   ├── Elective/
│   ├── LA/
│   ├── Some Notes/
│   └── TOA/
├── rag-backend/
│   ├── courses.py
│   ├── ingest.py
│   ├── search.py
│   ├── llm.py
│   ├── docgen.py
│   ├── main.py
│   ├── requirements.txt
│   ├── .env.example
│   ├── indexes/
│   └── output/
├── wa-bot/
│   ├── index.js
│   ├── package.json
│   └── .env.example
└── deploy/
    ├── quizprep-api.service
    └── quizprep-wa.service
```

---

## Supported file types

Put these inside the course folders:

- PDF: `.pdf`
- Word: `.docx`
- PowerPoint: `.pptx`
- Text/Markdown: `.txt`, `.md`

For scanned image PDFs, normal text extraction may fail. Convert/OCR them first.

---

## Course aliases

| Course folder | Main command aliases |
|---|---|
| `COAL` | `coal`, `coa`, `assembly` |
| `Discreat Structures` | `ds`, `discrete`, `discreat` |
| `DSA` | `dsa`, `algorithms`, `data-structures` |
| `Elective` | `elective`, `el` |
| `LA` | `la`, `linear`, `linear-algebra` |
| `Some Notes` | `notes`, `some-notes`, `misc` |
| `TOA` | `toa`, `automata`, `theory-of-automata` |

To edit aliases or prompts, open:

```text
rag-backend/courses.py
```

---

# Local setup on your laptop/PC

## 1. Get a free Groq API key

1. Open: <https://console.groq.com/keys>
2. Sign in.
3. Create an API key.
4. Copy it.

## 2. Setup Python backend

```bash
cd quizprep-bot/rag-backend
python -m venv .venv
```

Activate it:

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
source .venv/bin/activate
```

Install requirements:

```bash
pip install -r requirements.txt
```

Create `.env`:

```bash
cp .env.example .env
```

On Windows, if `cp` fails, manually copy `.env.example` and rename to `.env`.

Edit `.env`:

```env
GROQ_API_KEY=your_real_groq_key_here
GROQ_MODEL=llama-3.3-70b-versatile
TOP_K=8
MAX_CONTEXT_CHARS=18000
```

## 3. Add your course material

Copy files into the matching folders:

```text
knowledge-base/LA/
knowledge-base/DSA/
knowledge-base/TOA/
knowledge-base/COAL/
knowledge-base/Discreat Structures/
knowledge-base/Elective/
knowledge-base/Some Notes/
```

Example:

```text
knowledge-base/DSA/lecture_1_arrays.pdf
knowledge-base/DSA/trees_slides.pptx
knowledge-base/TOA/finite_automata.pdf
```

## 4. Build indexes

Run this whenever you add/update course files:

```bash
cd quizprep-bot/rag-backend
python ingest.py
```

Expected output:

```text
[la] Processing lecture1.pdf
[la] Indexed 120 chunks
[dsa] Processing trees.pdf
[dsa] Indexed 180 chunks
```

If a course has no files, it will still create an empty index and tell you no files were found.

## 5. Run backend API

```bash
cd quizprep-bot/rag-backend
uvicorn main:app --host 127.0.0.1 --port 8000
```

Test in browser:

```text
http://127.0.0.1:8000/health
```

Swagger API docs:

```text
http://127.0.0.1:8000/docs
```

Manual API test:

```bash
curl -X POST http://127.0.0.1:8000/generate \
  -H "Content-Type: application/json" \
  -d '{"course_alias":"la","topic":"eigenvalues"}'
```

## 6. Setup WhatsApp bot

Open a second terminal:

```bash
cd quizprep-bot/wa-bot
npm install
cp .env.example .env
```

Edit `.env` if needed:

```env
RAG_API_URL=http://127.0.0.1:8000
OUTPUT_DIR=../rag-backend/output
ALLOWED_CHATS=
```

Start the bot:

```bash
npm start
```

A QR code appears. Scan it using:

```text
WhatsApp mobile app → Linked devices → Link a device
```

Then send:

```text
/quiz la "eigenvalues"
```

---

# Free 24/7 deployment without your laptop

The most practical free method is **Oracle Cloud Always Free VM**. It can run the Python API + WhatsApp bot 24/7 as long as the free VM remains active.

> Important: WhatsApp automation through `whatsapp-web.js` is unofficial. Use responsibly. Avoid spam, bulk messaging, or violating WhatsApp terms.

## Option A — Oracle Cloud Always Free VM

### Step 1: Create free Oracle Cloud account

1. Go to: <https://www.oracle.com/cloud/free/>
2. Create an account.
3. Add payment verification if Oracle asks. The Always Free resources can be used without charges if you stay within free limits.
4. Create an Ubuntu VM.

Recommended free VM:

- Image: Ubuntu 22.04 or 24.04
- Shape: Ampere A1 ARM, if available, or AMD micro free shape
- RAM: 1–4 GB is enough for this project
- Disk: 50 GB is okay

### Step 2: SSH into VM

From your computer:

```bash
ssh ubuntu@YOUR_SERVER_PUBLIC_IP
```

### Step 3: Install system packages

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y git curl wget unzip python3 python3-venv python3-pip nodejs npm chromium-browser
```

If `chromium-browser` fails on Ubuntu, try:

```bash
sudo apt install -y chromium
```

Check versions:

```bash
python3 --version
node --version
npm --version
```

### Step 4: Upload project to server

If you use GitHub:

```bash
git clone YOUR_REPO_URL quizprep-bot
```

Or upload with `scp` from your computer:

```bash
scp -r quizprep-bot ubuntu@YOUR_SERVER_PUBLIC_IP:/home/ubuntu/
```

### Step 5: Setup backend on server

```bash
cd /home/ubuntu/quizprep-bot/rag-backend
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
cp .env.example .env
nano .env
```

Put your key:

```env
GROQ_API_KEY=your_real_groq_key_here
GROQ_MODEL=llama-3.3-70b-versatile
TOP_K=8
MAX_CONTEXT_CHARS=18000
```

### Step 6: Add course files to server

Upload course materials:

```bash
scp -r "LA" ubuntu@YOUR_SERVER_PUBLIC_IP:/home/ubuntu/quizprep-bot/knowledge-base/
scp -r "DSA" ubuntu@YOUR_SERVER_PUBLIC_IP:/home/ubuntu/quizprep-bot/knowledge-base/
```

Or use FileZilla/SFTP and place files inside:

```text
/home/ubuntu/quizprep-bot/knowledge-base/LA
/home/ubuntu/quizprep-bot/knowledge-base/DSA
/home/ubuntu/quizprep-bot/knowledge-base/TOA
...
```

Then index:

```bash
cd /home/ubuntu/quizprep-bot/rag-backend
source .venv/bin/activate
python ingest.py
```

### Step 7: Setup WhatsApp bot on server

```bash
cd /home/ubuntu/quizprep-bot/wa-bot
npm install
cp .env.example .env
nano .env
```

Use:

```env
RAG_API_URL=http://127.0.0.1:8000
OUTPUT_DIR=../rag-backend/output
ALLOWED_CHATS=
```

### Step 8: Test manually before 24/7 service

Terminal 1:

```bash
cd /home/ubuntu/quizprep-bot/rag-backend
source .venv/bin/activate
uvicorn main:app --host 127.0.0.1 --port 8000
```

Terminal 2:

```bash
cd /home/ubuntu/quizprep-bot/wa-bot
npm start
```

Scan QR code from the server terminal.

If QR is hard to scan, make terminal font smaller or use an SSH client with a clear display.

### Step 9: Run 24/7 using systemd

Edit the two service files if your username/path is not `ubuntu`:

```bash
nano /home/ubuntu/quizprep-bot/deploy/quizprep-api.service
nano /home/ubuntu/quizprep-bot/deploy/quizprep-wa.service
```

Install services:

```bash
sudo cp /home/ubuntu/quizprep-bot/deploy/quizprep-api.service /etc/systemd/system/
sudo cp /home/ubuntu/quizprep-bot/deploy/quizprep-wa.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable quizprep-api
sudo systemctl enable quizprep-wa
sudo systemctl start quizprep-api
sudo systemctl start quizprep-wa
```

Check status:

```bash
sudo systemctl status quizprep-api
sudo systemctl status quizprep-wa
```

View logs:

```bash
journalctl -u quizprep-api -f
journalctl -u quizprep-wa -f
```

If WhatsApp asks for QR again, check bot logs:

```bash
journalctl -u quizprep-wa -f
```

Scan the QR once. The session is stored in `wa-bot/.wwebjs_auth`.

### Step 10: Keep it private

Because WhatsApp bot calls backend locally, you do **not** need to expose port 8000 to the internet.

Recommended:

```bash
uvicorn main:app --host 127.0.0.1 --port 8000
```

That is already used in the service file.

---

## Free API guide

### Groq API

Used for generating study content.

1. Go to <https://console.groq.com/keys>
2. Create key.
3. Add it to:

```text
rag-backend/.env
```

```env
GROQ_API_KEY=gsk_xxxxxxxxxxxxxxxxx
```

Default model:

```env
GROQ_MODEL=llama-3.3-70b-versatile
```

If rate-limited or slow, try:

```env
GROQ_MODEL=llama-3.1-8b-instant
```

Then restart backend:

```bash
sudo systemctl restart quizprep-api
```

or locally stop/start `uvicorn`.

### Backend API endpoints

Health:

```http
GET /health
```

List courses:

```http
GET /courses
```

Generate document:

```http
POST /generate
Content-Type: application/json

{
  "course_alias": "dsa",
  "topic": "binary search tree"
}
```

Download generated file:

```http
GET /download/QuizPrep_dsa_binary_search_tree.docx
```

---

## Adding a new course

1. Create folder:

```bash
mkdir -p "quizprep-bot/knowledge-base/New Course"
```

2. Add course definition in `rag-backend/courses.py`:

```python
"new-course": Course(
    key="new-course",
    folder="New Course",
    title="New Course",
    aliases=("new", "new-course"),
    description="Short course description.",
),
```

3. Add files to the folder.
4. Re-index:

```bash
cd quizprep-bot/rag-backend
python ingest.py
```

5. Use it:

```text
/quiz new "topic name"
```

---

## Updating course files

Whenever you add PDFs/notes:

```bash
cd quizprep-bot/rag-backend
python ingest.py
```

If deployed with systemd, no backend restart is usually needed because search loads index files dynamically. If results look old:

```bash
sudo systemctl restart quizprep-api
```

---

## Troubleshooting

### `No index found` or `0 searchable chunks`

Run:

```bash
cd quizprep-bot/rag-backend
python ingest.py
```

Also confirm files are inside the correct course folder.

### PDF content not found

The PDF may be scanned images. Use OCR first or convert slides to text-based PDF.

### WhatsApp bot says backend is not running

Start backend:

```bash
cd quizprep-bot/rag-backend
source .venv/bin/activate
uvicorn main:app --host 127.0.0.1 --port 8000
```

On server:

```bash
sudo systemctl restart quizprep-api
journalctl -u quizprep-api -f
```

### Puppeteer/Chrome errors on server

Install Chromium:

```bash
sudo apt install -y chromium chromium-driver
```

The bot already includes these flags:

```js
--no-sandbox
--disable-setuid-sandbox
--disable-dev-shm-usage
```

### WhatsApp logs out

Run:

```bash
journalctl -u quizprep-wa -f
```

Scan the new QR. Keep the linked device active.

---

## Important limitations

- Groq free tier has rate limits.
- WhatsApp Web automation is unofficial.
- Do not use this for spam or mass messaging.
- Generated answers depend on the quality of your uploaded course material.
- For best results, add course outline, lectures, solved examples, assignments, and past papers.
