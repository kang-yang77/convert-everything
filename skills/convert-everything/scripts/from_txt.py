#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from common import default_output_path, markdown_title, read_text, wrap_markdown_document, write_text


def main() -> None:
    parser = argparse.ArgumentParser(description="Normalize a TXT or Markdown file into Markdown.")
    parser.add_argument("input", help="Path to the source .txt or .md file")
    parser.add_argument("-o", "--output", help="Output Markdown path")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = default_output_path(input_path, args.output, ".md")
    content = read_text(input_path)

    if input_path.suffix.lower() == ".md":
        markdown = content.strip() + "\n"
    else:
        markdown = wrap_markdown_document(markdown_title(input_path), content)

    write_text(output_path, markdown)
    print(output_path)


if __name__ == "__main__":
    main()
