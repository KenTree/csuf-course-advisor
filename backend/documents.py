"""Read text PDFs and scanned audit pages with local system utilities."""

import os
import re
import subprocess
import tempfile
from pathlib import Path


def run(*args):
    try:
        result = subprocess.run(
            args,
            capture_output=True,
            timeout=60,
            env=dict(os.environ, OMP_THREAD_LIMIT="1"),
        )
    except FileNotFoundError as exc:
        raise ValueError(
            f"Missing {args[0]}. Install Poppler and Tesseract using the README."
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise ValueError(
            "PDF processing timed out. Try a smaller audit export."
        ) from exc
    if result.returncode:
        raise ValueError(
            "Unable to read this PDF. Export an unlocked copy of your TDA."
        )
    return result.stdout.decode(errors="replace")


def extract_pdf(blob):
    if not blob.startswith(b"%PDF-"):
        raise ValueError("Choose a valid TDA PDF.")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp, "audit.pdf")
        path.write_bytes(blob)
        match = re.search(r"^Pages:\s+(\d+)", run("pdfinfo", path), re.M)
        if not match or not 1 <= int(match[1]) <= 24:
            raise ValueError("Upload a degree audit of 1 to 24 pages.")
        pages = run("pdftotext", "-layout", path, "-").split("\f")
        output = []
        for i in range(int(match[1])):
            page = pages[i] if i < len(pages) else ""
            if len(page.strip()) < 80:
                prefix = Path(tmp, "page")
                run(
                    "pdftoppm",
                    "-f",
                    str(i + 1),
                    "-l",
                    str(i + 1),
                    "-scale-to",
                    "2200",
                    "-singlefile",
                    "-png",
                    path,
                    prefix,
                )
                page = run("tesseract", prefix.with_suffix(".png"), "stdout")
            output.append(page)
        text = "\n".join(output)
    standard = re.search(r"TITAN\s+DEGREE\s+AUDIT|CPSCLD", text, re.I)
    alternate = re.search(r"\bDEGREE\s+AUDIT\b", text, re.I) and re.search(
        r"\bCOMPUTER\s+SCIENCE\b", text, re.I
    )
    if not (standard or alternate):
        raise ValueError("This PDF could not be recognized as a Titan Degree Audit.")
    return text
