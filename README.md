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
uv run docling-plugin convert resources/1705886223_1951246960.docx --output-dir outputs
uv run docling-plugin convert resources/presentation-ru.cdae762a.pdf --output-dir outputs
```

Each conversion writes:

- `<output-dir>/<input-stem>.md`
- `<output-dir>/<input-stem>.json`

## Python API

```python
from pathlib import Path

from docling_plugin import convert_document

result = convert_document(
    input_path=Path("resources/1705886223_1951246960.docx"),
    output_dir=Path("outputs"),
)
print(result.markdown_path)
print(result.json_path)
```

## MVP Scope

- PDFs use Docling VLM conversion with `force_backend_text=True`.
- Non-PDF documents use Docling's default converter.
- Tests mock remote VLM behavior and do not call Alibaba.
