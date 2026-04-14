---
name: convert-everything
description: Extract content from PDF, DOC, DOCX, TXT, MD, PPT, and PPTX files, optionally translate or rewrite the content, then export it as Markdown, HTML, PDF, or PNG. Use this skill when the user wants to turn an uploaded document into another format, generate a clean web page from a file, or translate a document before saving it.
---

# Convert Everything

## Overview

Use this skill for document conversion workflows that follow the same pipeline: identify the input format, extract content with a matching script, perform translation or rewriting in the conversation, then export the result into the requested format.

## Workflow Decision Tree

1. Identify the source file, target language, target format, and output path.
2. Extract the source content with the matching script in `scripts/`.
3. Clean up obvious extraction noise and preserve structure in Markdown.
4. Translate only after extraction and before export.
5. Export to `.md`, `.html`, `.pdf`, or `.png`.
6. Report the saved file path and any missing dependency.

## Input Routing

- `.txt` and `.md`: run `python3 skills/convert-everything/scripts/from_txt.py <input> -o <output.md>`
- `.doc` and `.docx`: run `python3 skills/convert-everything/scripts/from_doc.py <input> -o <output.md>`
- `.pdf`: run `python3 skills/convert-everything/scripts/from_pdf.py <input> -o <output.md>`
- `.ppt` and `.pptx`: run `python3 skills/convert-everything/scripts/from_ppt.py <input> -o <output.md>`

If the user does not give an output path, save beside the source file with the same stem.

## Extraction Rules

- Prefer the script that matches the file suffix instead of inventing an ad hoc extraction method.
- Normalize extracted content to Markdown before translating or exporting.
- Preserve headings, lists, slide boundaries, figure captions, and table-like structures when possible.
- Repair minor extraction artifacts, but do not invent missing facts or citations.
- If extraction fails because a local dependency is missing, say which tool is needed and save the best intermediate artifact you can.

## Translation Rules

- Translate after extraction, not directly from the binary file.
- Keep the translated content layout-friendly. Prefer short paragraphs, headings, bullets, and simple tables that render well in HTML and PDF.
- Preserve proper nouns, bibliography entries, code, formulas, and filenames unless the user explicitly asks to translate them.
- If the user asks for a "good-looking page", translate into polished Markdown first, then export from that Markdown.

## Output Routing

- `.md`: save the cleaned or translated Markdown directly.
- `.html`: run `python3 skills/convert-everything/scripts/to_html.py <input.{md|txt|html}> -o <output.html> --title "<title>" --lang <lang>`
- `.pdf`: run `python3 skills/convert-everything/scripts/to_pdf.py <input.{md|txt|html}> -o <output.pdf> --title "<title>" --lang <lang>`
- `.png`: run `python3 skills/convert-everything/scripts/to_png.py <input.{md|txt|html}> -o <output.png> --title "<title>" --lang <lang>`

## Script Notes

- `from_doc.py` prefers macOS `textutil` and falls back to direct `.docx` XML extraction when needed.
- `from_pdf.py` prefers `pdftotext`, then tries `pypdf` or `PyPDF2`, then falls back to macOS Spotlight metadata.
- `from_ppt.py` reads `.pptx` directly and uses LibreOffice only as a fallback for legacy `.ppt`.
- `to_pdf.py` and `to_png.py` prefer Chrome or Chromium headless rendering. `to_pdf.py` also supports `wkhtmltopdf` as a fallback.

## Expected Result

At the end of the workflow, provide:

1. The saved output path.
2. The intermediate Markdown path when it helps the user iterate.
3. Any unmet dependency or fidelity caveat in one short sentence.

## Resources (optional)

### scripts/
The scripts in this skill are designed to be called directly from Claude during extraction and export. Read them only when you need to patch behavior or inspect a failed conversion path.
