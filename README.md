# convert-everything

`convert-everything` is a Claude Code skill for document conversion workflows. It extracts content from common file formats, optionally translates or rewrites the content, and exports the result as Markdown, HTML, PDF, or PNG.

## What It Does

- Extracts content from `PDF`, `DOC`, `DOCX`, `TXT`, `MD`, `PPT`, and `PPTX`
- Normalizes extracted content into Markdown
- Lets Claude translate or rewrite the extracted text
- Exports polished results to `Markdown`, `HTML`, `PDF`, or `PNG`

## Workflow

1. Detect the input format
2. Run the matching extraction script
3. Convert the extracted content into clean Markdown
4. Translate or rewrite the Markdown if needed
5. Export to the requested output format

## Demo

Save the screenshot you want to show in this repository as:

`docs/images/claude-demo.png`

Then GitHub will render it here automatically:

![Claude demo](docs/images/claude-demo.png)

## Skill Structure

```text
skills/
  convert-everything/
    SKILL.md
    agents/
      openai.yaml
    scripts/
      common.py
      from_doc.py
      from_pdf.py
      from_ppt.py
      from_txt.py
      to_html.py
      to_pdf.py
      to_png.py
```

## Install In Claude Code

If this repository is on GitHub, install the skill with:

```bash
npx skills add <your-github-name>/<your-repo-name> --skill convert-everything -a claude-code
```

If you want to test locally before pushing:

```bash
npx skills add . --skill convert-everything -a claude-code
```

## Example Prompts

```text
帮我把 ./paper.pdf 提取内容，翻译成中文，并导出成 html
```

```text
把 ./slides.pptx 转成 markdown，保存在当前目录
```

```text
把 ./report.docx 转成一个好看的网页，并输出成 pdf
```

## Notes

- `from_doc.py` prefers macOS `textutil`
- `from_pdf.py` prefers `pdftotext`, then falls back to Python PDF libraries
- `from_ppt.py` supports direct `.pptx` extraction and uses LibreOffice as a fallback for legacy `.ppt`
- `to_pdf.py` and `to_png.py` prefer Chrome or Chromium headless rendering

## Development

Run a quick syntax check for the helper scripts:

```bash
python3 -m py_compile skills/convert-everything/scripts/*.py
```

## License

Add your preferred license before publishing this repository publicly.
