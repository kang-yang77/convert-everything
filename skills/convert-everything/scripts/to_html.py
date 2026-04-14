#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from common import build_html_document, default_output_path, markdown_title, markdown_to_html, read_text, write_text


def main() -> None:
    parser = argparse.ArgumentParser(description="Render Markdown or TXT content as a styled HTML page.")
    parser.add_argument("input", help="Path to the source .md, .txt, or .html file")
    parser.add_argument("-o", "--output", help="Output HTML path")
    parser.add_argument("--title", help="Document title")
    parser.add_argument("--lang", default="en", help="HTML language code")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = default_output_path(input_path, args.output, ".html")
    title = args.title or markdown_title(input_path)
    content = read_text(input_path)

    if input_path.suffix.lower() == ".html" or "<html" in content[:400].lower():
        html = content
    else:
        html = build_html_document(markdown_to_html(content), title, args.lang)

    write_text(output_path, html)
    print(output_path)


if __name__ == "__main__":
    main()
