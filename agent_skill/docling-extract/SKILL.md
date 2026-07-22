---
name: docling-extract
description: Extract content from documents or images. Use this skill when there is a need to extract text, parse, OCR, convert to markdown, or inspect content from documents.
metadata: { "openclaw": { "requires": { "bins": ["docling-extract"], "env": ["PROVIDER_BASE_URL", "PROVIDER_API_KEY", "PROVIDER_MODEL"] } } }
---

# Docling Extract

`docling-extract` is a CLI tool and agent skill for document data extraction using Docling.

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

```bash
docling-extract convert report.docx --output-dir outputs
```