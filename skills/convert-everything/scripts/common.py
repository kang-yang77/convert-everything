#!/usr/bin/env python3
from __future__ import annotations

import html
import re
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path
import xml.etree.ElementTree as ET


WORD_NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
DRAWING_NS = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}


def ensure_parent(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def write_text(path: Path, text: str) -> Path:
    ensure_parent(path)
    path.write_text(text, encoding="utf-8")
    return path


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def normalize_text(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def default_output_path(input_path: Path, output: str | None, suffix: str) -> Path:
    return Path(output) if output else input_path.with_suffix(suffix)


def markdown_title(path: Path) -> str:
    return path.stem.replace("_", " ").replace("-", " ").strip().title() or "Untitled"


def wrap_markdown_document(title: str, body: str) -> str:
    body = normalize_text(body)
    if not body:
        body = "_No extractable text found._"
    return f"# {title}\n\n{body}\n"


def run_text_command(command: list[str]) -> str:
    result = subprocess.run(
        command,
        check=True,
        text=True,
        capture_output=True,
    )
    return normalize_text(result.stdout)


def textutil_extract_text(path: Path) -> str:
    binary = shutil.which("textutil")
    if not binary:
        raise RuntimeError("macOS textutil is not available")
    return run_text_command([binary, "-convert", "txt", "-stdout", str(path)])


def extract_docx_xml_text(path: Path) -> str:
    paragraphs: list[str] = []
    with zipfile.ZipFile(path) as archive:
        xml_bytes = archive.read("word/document.xml")
    root = ET.fromstring(xml_bytes)
    for paragraph in root.findall(".//w:p", WORD_NS):
        runs = [node.text or "" for node in paragraph.findall(".//w:t", WORD_NS)]
        text = "".join(runs).strip()
        if text:
            paragraphs.append(text)
    return normalize_text("\n\n".join(paragraphs))


def slide_sort_key(name: str) -> int:
    match = re.search(r"slide(\d+)\.xml$", name)
    return int(match.group(1)) if match else 0


def extract_pptx_slides(path: Path) -> list[list[str]]:
    slides: list[list[str]] = []
    with zipfile.ZipFile(path) as archive:
        slide_names = sorted(
            [
                name
                for name in archive.namelist()
                if re.match(r"ppt/slides/slide\d+\.xml$", name)
            ],
            key=slide_sort_key,
        )
        for slide_name in slide_names:
            root = ET.fromstring(archive.read(slide_name))
            texts = [
                (node.text or "").strip()
                for node in root.findall(".//a:t", DRAWING_NS)
            ]
            cleaned = [text for text in texts if text]
            if cleaned:
                slides.append(cleaned)
    return slides


def libreoffice_convert(input_path: Path, target_format: str, out_dir: Path) -> Path:
    binary = shutil.which("soffice") or shutil.which("libreoffice")
    if not binary:
        raise RuntimeError("LibreOffice is not installed")
    subprocess.run(
        [binary, "--headless", "--convert-to", target_format, str(input_path), "--outdir", str(out_dir)],
        check=True,
        text=True,
        capture_output=True,
    )
    output_path = out_dir / f"{input_path.stem}.{target_format}"
    if not output_path.exists():
        raise RuntimeError(f"LibreOffice did not create {output_path.name}")
    return output_path


def extract_pdf_text(path: Path) -> str:
    pdftotext = shutil.which("pdftotext")
    if pdftotext:
        try:
            text = run_text_command([pdftotext, "-layout", str(path), "-"])
            if text:
                return text
        except Exception:
            pass

    python = shutil.which("python3") or shutil.which("python")
    if python:
        script = """
from pathlib import Path
import sys

path = Path(sys.argv[1])
for module_name in ("pypdf", "PyPDF2"):
    try:
        module = __import__(module_name)
    except Exception:
        continue
    reader = module.PdfReader(str(path))
    chunks = []
    for page in reader.pages:
        chunks.append((page.extract_text() or "").strip())
    text = "\\n\\n".join(chunk for chunk in chunks if chunk)
    if text.strip():
        print(text.strip())
        sys.exit(0)
sys.exit(1)
"""
        result = subprocess.run(
            [python, "-c", script, str(path)],
            text=True,
            capture_output=True,
        )
        if result.returncode == 0 and result.stdout.strip():
            return normalize_text(result.stdout)

    mdls = shutil.which("mdls")
    if mdls:
        result = subprocess.run(
            [mdls, "-name", "kMDItemTextContent", "-raw", str(path)],
            text=True,
            capture_output=True,
        )
        text = normalize_text(result.stdout)
        if text and text != "(null)":
            return text

    raise RuntimeError(
        "Unable to extract PDF text. Install pdftotext or a Python PDF library such as pypdf."
    )


def render_inline(text: str) -> str:
    escaped = html.escape(text, quote=False)
    escaped = re.sub(
        r"\[([^\]]+)\]\(([^)]+)\)",
        lambda match: f'<a href="{html.escape(match.group(2), quote=True)}">{match.group(1)}</a>',
        escaped,
    )
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)
    escaped = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", escaped)
    return escaped


def markdown_to_html(markdown: str) -> str:
    lines = normalize_text(markdown).splitlines()
    parts: list[str] = []
    paragraph: list[str] = []
    list_items: list[str] = []
    quote_lines: list[str] = []
    code_lines: list[str] = []
    in_code_block = False

    def flush_paragraph() -> None:
        if paragraph:
            parts.append(f"<p>{render_inline(' '.join(paragraph))}</p>")
            paragraph.clear()

    def flush_list() -> None:
        if list_items:
            items = "".join(f"<li>{render_inline(item)}</li>" for item in list_items)
            parts.append(f"<ul>{items}</ul>")
            list_items.clear()

    def flush_quote() -> None:
        if quote_lines:
            quote = " ".join(quote_lines)
            parts.append(f"<blockquote><p>{render_inline(quote)}</p></blockquote>")
            quote_lines.clear()

    def flush_code() -> None:
        nonlocal in_code_block
        if code_lines:
            content = html.escape("\n".join(code_lines))
            parts.append(f"<pre><code>{content}</code></pre>")
            code_lines.clear()
        in_code_block = False

    for raw_line in lines + [""]:
        line = raw_line.rstrip()
        if in_code_block:
            if line.startswith("```"):
                flush_code()
            else:
                code_lines.append(raw_line)
            continue

        if line.startswith("```"):
            flush_paragraph()
            flush_list()
            flush_quote()
            in_code_block = True
            continue

        heading_match = re.match(r"^(#{1,6})\s+(.+)$", line)
        if heading_match:
            flush_paragraph()
            flush_list()
            flush_quote()
            level = len(heading_match.group(1))
            parts.append(f"<h{level}>{render_inline(heading_match.group(2).strip())}</h{level}>")
            continue

        unordered_match = re.match(r"^[-*]\s+(.+)$", line)
        ordered_match = re.match(r"^\d+\.\s+(.+)$", line)
        if unordered_match or ordered_match:
            flush_paragraph()
            flush_quote()
            list_items.append((unordered_match or ordered_match).group(1).strip())
            continue

        quote_match = re.match(r"^>\s+(.+)$", line)
        if quote_match:
            flush_paragraph()
            flush_list()
            quote_lines.append(quote_match.group(1).strip())
            continue

        if not line.strip():
            flush_paragraph()
            flush_list()
            flush_quote()
            continue

        paragraph.append(line.strip())

    return "\n".join(parts)


def build_html_document(body_html: str, title: str, lang: str) -> str:
    safe_title = html.escape(title, quote=True)
    return f"""<!DOCTYPE html>
<html lang="{html.escape(lang, quote=True)}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{safe_title}</title>
  <style>
    :root {{
      --bg: #f5efe3;
      --paper: rgba(255, 252, 247, 0.95);
      --ink: #1b2b34;
      --muted: #566b78;
      --accent: #0d7a72;
      --accent-soft: rgba(13, 122, 114, 0.12);
      --line: rgba(27, 43, 52, 0.12);
    }}
    * {{
      box-sizing: border-box;
    }}
    body {{
      margin: 0;
      color: var(--ink);
      background:
        radial-gradient(circle at top left, rgba(13, 122, 114, 0.18), transparent 32%),
        linear-gradient(135deg, #f3e7d3 0%, #f8f4ec 45%, #e9f2ef 100%);
      font-family: "Baskerville", "Iowan Old Style", "Songti SC", "STSong", Georgia, serif;
      line-height: 1.7;
    }}
    .page {{
      max-width: 860px;
      margin: 48px auto;
      padding: 56px clamp(24px, 6vw, 72px);
      background: var(--paper);
      border: 1px solid var(--line);
      border-radius: 28px;
      box-shadow: 0 24px 70px rgba(27, 43, 52, 0.12);
      backdrop-filter: blur(8px);
    }}
    .eyebrow {{
      margin-bottom: 16px;
      color: var(--accent);
      font-family: "Avenir Next", "Helvetica Neue", Helvetica, Arial, sans-serif;
      font-size: 12px;
      font-weight: 700;
      letter-spacing: 0.18em;
      text-transform: uppercase;
    }}
    h1, h2, h3, h4, h5, h6 {{
      color: #132026;
      line-height: 1.2;
      margin: 1.4em 0 0.45em;
    }}
    h1 {{
      margin-top: 0;
      font-size: clamp(34px, 5vw, 52px);
      letter-spacing: -0.03em;
    }}
    h2 {{
      font-size: clamp(26px, 3vw, 34px);
      padding-top: 12px;
      border-top: 1px solid var(--line);
    }}
    p, li, blockquote {{
      font-size: 18px;
    }}
    p {{
      margin: 0 0 1em;
    }}
    ul {{
      padding-left: 1.3em;
      margin: 0 0 1em;
    }}
    li {{
      margin: 0.3em 0;
    }}
    code {{
      padding: 0.12em 0.38em;
      border-radius: 0.35em;
      background: rgba(27, 43, 52, 0.08);
      font-family: "SFMono-Regular", Menlo, Consolas, monospace;
      font-size: 0.92em;
    }}
    pre {{
      overflow-x: auto;
      padding: 18px;
      border-radius: 18px;
      background: #152126;
      color: #f2f6f4;
    }}
    blockquote {{
      margin: 1.4em 0;
      padding: 0.2em 1.2em;
      border-left: 4px solid var(--accent);
      background: var(--accent-soft);
      color: var(--muted);
      border-radius: 12px;
    }}
    a {{
      color: var(--accent);
    }}
    @media print {{
      body {{
        background: white;
      }}
      .page {{
        margin: 0;
        max-width: none;
        border: 0;
        box-shadow: none;
        border-radius: 0;
      }}
    }}
  </style>
</head>
<body>
  <main class="page">
    <div class="eyebrow">Converted Document</div>
    {body_html}
  </main>
</body>
</html>
"""


def load_as_html(input_path: Path, title: str, lang: str) -> str:
    text = read_text(input_path)
    if input_path.suffix.lower() == ".html" or "<html" in text[:400].lower():
        return text
    return build_html_document(markdown_to_html(text), title, lang)


def browser_candidates() -> list[str]:
    candidates = [
        shutil.which("google-chrome"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    ]
    return [candidate for candidate in candidates if candidate and Path(candidate).exists()]


def render_via_chrome(html_path: Path, output_path: Path, mode: str) -> None:
    candidates = browser_candidates()
    if not candidates:
        raise RuntimeError("Chrome, Chromium, or Microsoft Edge is not available")
    file_url = html_path.resolve().as_uri()
    errors: list[str] = []

    for browser in candidates:
        temp_profile = Path(tempfile.mkdtemp(prefix="convert-everything-browser-"))
        base_command = [
            browser,
            "--headless",
            "--disable-gpu",
            "--disable-dev-shm-usage",
            "--no-first-run",
            f"--user-data-dir={temp_profile}",
        ]
        if mode == "pdf":
            command = base_command + [
                "--no-pdf-header-footer",
                f"--print-to-pdf={output_path}",
                file_url,
            ]
        elif mode == "png":
            command = base_command + [
                "--hide-scrollbars",
                "--window-size=1600,2400",
                f"--screenshot={output_path}",
                file_url,
            ]
        else:
            raise ValueError(f"Unsupported render mode: {mode}")

        try:
            subprocess.run(command, check=True, text=True, capture_output=True)
            if output_path.exists():
                return
            errors.append(f"{Path(browser).name}: completed without creating output")
        except subprocess.CalledProcessError as exc:
            detail = (exc.stderr or exc.stdout or "").strip() or f"exit code {exc.returncode}"
            errors.append(f"{Path(browser).name}: {detail}")

    joined = "; ".join(errors) if errors else "no browser diagnostics available"
    raise RuntimeError(f"Headless browser rendering failed: {joined}")


def render_pdf_with_wkhtmltopdf(html_path: Path, output_path: Path) -> None:
    binary = shutil.which("wkhtmltopdf")
    if not binary:
        raise RuntimeError("wkhtmltopdf is not available")
    subprocess.run([binary, str(html_path), str(output_path)], check=True, text=True, capture_output=True)


def temporary_html_document(html: str) -> Path:
    temp_dir = Path(tempfile.mkdtemp(prefix="convert-everything-"))
    html_path = temp_dir / "document.html"
    write_text(html_path, html)
    return html_path
