#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from common import default_output_path, load_as_html, render_via_chrome, temporary_html_document


def main() -> None:
    parser = argparse.ArgumentParser(description="Render HTML, Markdown, or TXT content to a PNG screenshot.")
    parser.add_argument("input", help="Path to the source .html, .md, or .txt file")
    parser.add_argument("-o", "--output", help="Output PNG path")
    parser.add_argument("--title", help="Document title")
    parser.add_argument("--lang", default="en", help="Document language code")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = default_output_path(input_path, args.output, ".png")
    title = args.title or input_path.stem
    html = load_as_html(input_path, title, args.lang)
    html_path = temporary_html_document(html)
    render_via_chrome(html_path, output_path, "png")
    print(output_path)


if __name__ == "__main__":
    main()
