# Docling Plugin

Agent-friendly document extraction using Docling.

## Configuration

PDF conversion uses Docling's VLM pipeline in hybrid mode and requires an
OpenAI-compatible Alibaba Cloud Model Studio endpoint:

```bash
ALIBABA_BASE_URL=https://dashscope-intl.aliyuncs.com/compatible-mode/v1
ALIBABA_API_KEY=...
ALIBABA_MODEL=qwen-vl-plus
```

Values may be supplied in the environment or a local `.env` file.

## CLI

```bash
uv run docling-plugin convert resources/1705886223_1951246960.docx
uv run docling-plugin convert resources/presentation-ru.cdae762a.pdf
```

Supported input formats:

- PDF
- images
- DOCX
- PPTX
- XLSX
- CSV
- Markdown

Markdown is the standard output format. By default, conversion output is printed
to the terminal. Write files by passing `--output-dir`:

```bash
uv run docling-plugin convert file.pdf --output-dir outputs
```

This writes `<output-dir>/<input-stem>.md` for the default Markdown format.

Select Docling JSON or both formats when needed:

```bash
uv run docling-plugin convert file.pdf --output-format json
uv run docling-plugin convert file.pdf --output-dir outputs --output-format both
```

## Python API

```python
from pathlib import Path

from docling_plugin import convert_document

result = convert_document(
    input_path=Path("resources/1705886223_1951246960.docx"),
)
print(result.markdown)
```

## MVP Scope

- PDFs and images use Docling's VLM pipeline with Alibaba Cloud Model Studio.
- DOCX uses Docling's Word pipeline with remote picture description enabled.
- PPTX, XLSX, CSV, and Markdown use Docling's default format handling.
- Tests mock remote VLM behavior and do not call Alibaba.

The default VLM prompt is:

```text
Прочитай текст со страницы в формате markdown. Не делай заключений, выведи только то, что написано на странице.
```

Override it when needed:

```bash
uv run docling-plugin convert file.pdf --prompt "Read the page as Markdown."
```
