#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from common import default_output_path, extract_pdf_text, markdown_title, wrap_markdown_document, write_text


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract PDF text into Markdown.")
    parser.add_argument("input", help="Path to the source PDF")
    parser.add_argument("-o", "--output", help="Output Markdown path")
    args = parser.parse_args()

    input_path = Path(args.input)
    if input_path.suffix.lower() != ".pdf":
        raise SystemExit("from_pdf.py only supports .pdf files")

    output_path = default_output_path(input_path, args.output, ".md")
    text = extract_pdf_text(input_path)
    markdown = wrap_markdown_document(markdown_title(input_path), text)
    write_text(output_path, markdown)
    print(output_path)


if __name__ == "__main__":
    main()
