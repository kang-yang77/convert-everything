---
description: Convert a local file with optional translation and export
argument-hint: <input-path> [target-language] [output-format] [output-path]
---

Use the `convert-everything` subagent to handle this request:

$ARGUMENTS

Infer the source file path, target language, target format, and destination from the arguments. Follow `skills/convert-everything/SKILL.md`, use the matching script under `skills/convert-everything/scripts/`, and save the result beside the source file when no destination is provided.
