#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from common import (
    default_output_path,
    extract_docx_xml_text,
    markdown_title,
    textutil_extract_text,
    wrap_markdown_document,
    write_text,
)


def extract_document_text(path: Path) -> str:
    try:
        return textutil_extract_text(path)
    except Exception:
        if path.suffix.lower() == ".docx":
            return extract_docx_xml_text(path)
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract DOC or DOCX content into Markdown.")
    parser.add_argument("input", help="Path to the source .doc or .docx file")
    parser.add_argument("-o", "--output", help="Output Markdown path")
    args = parser.parse_args()

    input_path = Path(args.input)
    if input_path.suffix.lower() not in {".doc", ".docx"}:
        raise SystemExit("from_doc.py only supports .doc and .docx files")

    output_path = default_output_path(input_path, args.output, ".md")
    text = extract_document_text(input_path)
    markdown = wrap_markdown_document(markdown_title(input_path), text)
    write_text(output_path, markdown)
    print(output_path)


if __name__ == "__main__":
    main()
