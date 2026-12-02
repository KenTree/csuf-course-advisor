# CSUF Course Advisor

CSUF Course Advisor is a local next-semester planner for the Cal State Fullerton Computer Science B.S. general track. It reads a Titan Degree Audit (TDA), tracks major and general education progress, and shows courses that can apply to open requirements.

## Try the demo

You need Git and Python 3.10 or newer. The repository includes the built frontend and a fictional sample audit, so you can demo the advisor without Node.js, Ollama, or a student PDF.

```sh
git clone https://github.com/KenTree/csuf-course-advisor.git
cd csuf-course-advisor
python3 -m backend.server
```

Open [the local advisor](http://127.0.0.1:8787) and choose **Try sample audit**.

- Filter options by requirement or recommendation priority.
- Open **Course description** to read the catalog text.
- Select courses and watch the projected CS requirement totals update. The semester total includes existing enrollment and caps new selections at 18 units.
- Check **General education progress** when the audit has an open GE requirement.

Press **Ctrl+C** in the terminal to stop the server. If you already have Node.js and npm installed, `npm start` also starts the server.

## Upload a Titan Degree Audit

Download the PDF from the CSUF student portal. The advisor automatically chooses the next spring or fall semester using the date in Fullerton. It accepts PDFs up to 16 MB and 24 pages.

On macOS, install Poppler and Tesseract with Homebrew. Install and start the [Ollama app](https://ollama.com/download/mac). Then run:

```sh
brew install poppler tesseract
ollama pull qwen3.5:9b
```

On Linux, install Poppler, Tesseract with English OCR data, and Ollama. On Windows, the same tools can run in WSL. You can override the model with the `OLLAMA_MODEL` environment variable.

The advisor reads the text layer directly when available and uses local OCR for scanned pages. It handles supported audit layouts with structured text extraction and uses Ollama locally for ambiguous text or more complex eligibility rules. The first model request can take longer while Ollama loads. The web server binds to loopback, and the repository excludes student PDF files.

## How recommendations work

The advisor uses earned credits and projects eligible in-progress credits through the next semester. It lists alternatives against open requirements and groups required lecture/lab pairs when both courses are needed. **Conditional** means eligibility can depend on completing an in-progress prerequisite.

The bundled catalog covers the 2026–27 general track. The planner uses the audit’s course lists where provided and flags bundled catalog options that need older-catalog verification. Typical offerings are seasonal estimates. Confirm live sections, substitutions, and graduation clearance through CSUF.

## Develop and test

Use Node.js 22.12 or newer for frontend development. Start the Python server in one terminal, then run:

```sh
npm ci
npm run dev
```

Open the Vite URL printed in the terminal. Vite proxies API requests to the Python server on port 8787. Run the tests and rebuild the bundled frontend with:

```sh
npm test
npm run build
```

Keep `frontend/dist` with the source when committing UI changes so the demo can run with Python alone.

| Path | Contents |
| --- | --- |
| `backend/` | Local server, PDF extraction, audit analysis, and course planning |
| `frontend/src/` | React interface and typed API client |
| `frontend/dist/` | Built frontend served by Python |
| `data/catalog.json` | Degree requirements, course descriptions, prerequisites, and typical offerings |
| `csuf_cs_course_descriptions_2026_2027.csv` | Source spreadsheet for course descriptions |
| `tests/` | Audit parsing, planning, and upload tests |

This is an independent student project.
