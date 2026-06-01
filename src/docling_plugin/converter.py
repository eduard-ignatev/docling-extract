import json
import os
from dataclasses import dataclass
from pathlib import Path

from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import VlmPipelineOptions
from docling.datamodel.pipeline_options_vlm_model import ApiVlmOptions, ResponseFormat
from docling.document_converter import DocumentConverter, PdfFormatOption
from docling.pipeline.vlm_pipeline import VlmPipeline
from dotenv import load_dotenv


class ConversionError(RuntimeError):
    """Raised when conversion cannot be configured or completed."""


@dataclass(frozen=True)
class AlibabaVlmConfig:
    base_url: str
    api_key: str
    model: str
    timeout: float = 120.0
    max_tokens: int = 4096


@dataclass(frozen=True)
class ConversionConfig:
    timeout: float = 120.0
    max_tokens: int = 4096
    alibaba: AlibabaVlmConfig | None = None


@dataclass(frozen=True)
class ConversionResult:
    input_path: Path
    markdown_path: Path
    json_path: Path
    status: str


def convert_document(
    input_path: Path,
    output_dir: Path,
    config: ConversionConfig | None = None,
) -> ConversionResult:
    """Convert a document and write Markdown plus DoclingDocument JSON."""
    resolved_config = config or ConversionConfig()
    input_path = input_path.expanduser().resolve()
    output_dir = output_dir.expanduser().resolve()

    if not input_path.is_file():
        raise ConversionError(f"Input file does not exist: {input_path}")

    converter = _build_converter(input_path, resolved_config)

    try:
        conversion = converter.convert(input_path)
        document = conversion.document
    except Exception as error:
        raise ConversionError(f"Docling conversion failed for {input_path}: {error}") from error

    output_dir.mkdir(parents=True, exist_ok=True)
    markdown_path = output_dir / f"{input_path.stem}.md"
    json_path = output_dir / f"{input_path.stem}.json"

    markdown_path.write_text(document.export_to_markdown(), encoding="utf-8")
    json_path.write_text(
        json.dumps(document.export_to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    return ConversionResult(
        input_path=input_path,
        markdown_path=markdown_path,
        json_path=json_path,
        status=str(getattr(conversion, "status", "unknown")),
    )


def _build_converter(input_path: Path, config: ConversionConfig) -> DocumentConverter:
    if input_path.suffix.casefold() != ".pdf":
        return DocumentConverter()

    alibaba_config = config.alibaba or _load_alibaba_config(
        timeout=config.timeout,
        max_tokens=config.max_tokens,
    )
    vlm_options = ApiVlmOptions(
        url=_normalize_chat_completions_url(alibaba_config.base_url),
        headers={"Authorization": f"Bearer {alibaba_config.api_key}"},
        params={
            "model": alibaba_config.model,
            "max_tokens": alibaba_config.max_tokens,
        },
        prompt="Convert this page to docling.",
        response_format=ResponseFormat.DOCTAGS,
        timeout=alibaba_config.timeout,
    )
    pipeline_options = VlmPipelineOptions(
        vlm_options=vlm_options,
        force_backend_text=True,
        generate_page_images=True,
        enable_remote_services=True,
    )

    return DocumentConverter(
        format_options={
            InputFormat.PDF: PdfFormatOption(
                pipeline_cls=VlmPipeline,
                pipeline_options=pipeline_options,
            )
        }
    )


def _load_alibaba_config(timeout: float, max_tokens: int) -> AlibabaVlmConfig:
    load_dotenv()

    env: dict[str, str | None] = {
        "ALIBABA_BASE_URL": os.getenv("ALIBABA_BASE_URL"),
        "ALIBABA_API_KEY": os.getenv("ALIBABA_API_KEY"),
        "ALIBABA_MODEL": os.getenv("ALIBABA_MODEL"),
    }
    missing = [key for key, value in env.items() if value is None or value.strip() == ""]
    if missing:
        joined = ", ".join(missing)
        raise ConversionError(f"Missing Alibaba VLM configuration: {joined}")

    return AlibabaVlmConfig(
        base_url=_required_env(env, "ALIBABA_BASE_URL"),
        api_key=_required_env(env, "ALIBABA_API_KEY"),
        model=_required_env(env, "ALIBABA_MODEL"),
        timeout=timeout,
        max_tokens=max_tokens,
    )


def _required_env(env: dict[str, str | None], key: str) -> str:
    value = env[key]
    if value is None:
        raise ConversionError(f"Missing required environment variable: {key}")
    return value.strip()


def _normalize_chat_completions_url(base_url: str) -> str:
    normalized = base_url.strip().rstrip("/")
    if normalized.endswith("/chat/completions"):
        return normalized
    if normalized.endswith("/v1"):
        return f"{normalized}/chat/completions"
    return f"{normalized}/v1/chat/completions"
