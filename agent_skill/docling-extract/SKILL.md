---
name: docling-extract
description: Extract document content using Docling.
metadata: { "openclaw": { "requires": { "bins": ["docling-extract"], "env": ["PROVIDER_BASE_URL", "PROVIDER_API_KEY", "PROVIDER_MODEL"] } } }
---

# Docling Extract

Use this skill when there is a need to parse, OCR, convert, extract, or inspect document content from local files with `docling-extract`.

PDF, IMAGE, and DOCX conversion use a remote OpenAI-compatible model provider. Expected environment variables are `PROVIDER_BASE_URL`, `PROVIDER_API_KEY`, and `PROVIDER_MODEL`.

## Inputs

Supported input formats:

- PDF
- IMAGE
- DOCX
- PPTX
- XLSX
- CSV
- MD

## Outputs

- Default stdout output is Markdown.
- With `--output-format json`, stdout is DoclingDocument JSON.
- With `--output-format both`, stdout prints Markdown followed by DoclingDocument JSON.
- With `--output-dir`, report the generated file paths to the user.

## Options

- `--timeout`: Remote VLM request timeout in seconds. (default: 120).
- `--max-tokens`: Maximum tokens requested from the remote VLM. (default: 4096).
- `--prompt`: Optional prompt to guide the VLM output.

## Example

```bash
docling-extract convert file.pdf
```
