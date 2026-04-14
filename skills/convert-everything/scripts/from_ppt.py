#!/usr/bin/env python3
from __future__ import annotations

import argparse
import tempfile
from pathlib import Path

from common import (
    default_output_path,
    extract_pptx_slides,
    libreoffice_convert,
    markdown_title,
    write_text,
)


def load_slides(path: Path) -> list[list[str]]:
    if path.suffix.lower() == ".pptx":
        return extract_pptx_slides(path)
    if path.suffix.lower() == ".ppt":
        temp_dir = Path(tempfile.mkdtemp(prefix="convert-everything-ppt-"))
        converted = libreoffice_convert(path, "pptx", temp_dir)
        return extract_pptx_slides(converted)
    raise RuntimeError("from_ppt.py only supports .ppt and .pptx files")


def slides_to_markdown(path: Path, slides: list[list[str]]) -> str:
    title = markdown_title(path)
    blocks = [f"# {title}"]
    for index, slide in enumerate(slides, start=1):
        slide_title = slide[0]
        blocks.append(f"## Slide {index}: {slide_title}")
        for line in slide[1:]:
            blocks.append(f"- {line}")
        if len(slide) == 1:
            blocks.append("-")
    return "\n\n".join(blocks).replace("\n\n-\n\n", "\n\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract PPT or PPTX slide text into Markdown.")
    parser.add_argument("input", help="Path to the source .ppt or .pptx file")
    parser.add_argument("-o", "--output", help="Output Markdown path")
    args = parser.parse_args()

    input_path = Path(args.input)
    output_path = default_output_path(input_path, args.output, ".md")
    slides = load_slides(input_path)
    markdown = slides_to_markdown(input_path, slides)
    write_text(output_path, markdown + "\n")
    print(output_path)


if __name__ == "__main__":
    main()
