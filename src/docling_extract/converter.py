import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import (
    ConvertPipelineOptions,
    PictureDescriptionApiOptions,
    VlmPipelineOptions,
)
from docling.datamodel.pipeline_options_vlm_model import ApiVlmOptions, ResponseFormat
from docling.document_converter import (
    DocumentConverter,
    ImageFormatOption,
    PdfFormatOption,
    WordFormatOption,
)
from docling.pipeline.vlm_pipeline import VlmPipeline
from dotenv import load_dotenv

OCR_PROMPT = (
    "Прочитай текст со страницы в формате markdown. "
    "Не делай заключений, выведи только то, что написано на странице."
)
SUPPORTED_FORMATS = [
    InputFormat.PDF,
    InputFormat.IMAGE,
    InputFormat.DOCX,
    InputFormat.PPTX,
    InputFormat.XLSX,
    InputFormat.CSV,
    InputFormat.MD,
]
VLM_SUFFIXES = {".pdf", ".docx", ".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}
type OutputFormat = Literal["markdown", "json", "both"]


class ConversionError(RuntimeError):
    """Raised when conversion cannot be configured or completed."""


@dataclass(frozen=True)
class ProviderVlmConfig:
    base_url: str
    api_key: str
    model: str
    timeout: float = 120.0
    max_tokens: int = 4096
    prompt: str = OCR_PROMPT


@dataclass(frozen=True)
class ConversionConfig:
    timeout: float = 120.0
    max_tokens: int = 4096
    prompt: str = OCR_PROMPT
    output_format: OutputFormat = "markdown"
    provider: ProviderVlmConfig | None = None


@dataclass(frozen=True)
class ConversionResult:
    input_path: Path
    markdown: str | None
    docling_json: str | None
    markdown_path: Path | None
    json_path: Path | None
    status: str


def convert_document(
    input_path: Path,
    output_dir: Path | None = None,
    config: ConversionConfig | None = None,
) -> ConversionResult:
    """Convert a document and write the requested output format."""
    resolved_config = config or ConversionConfig()
    input_path = input_path.expanduser().resolve()
    if output_dir is not None:
        output_dir = output_dir.expanduser().resolve()

    if not input_path.is_file():
        raise ConversionError(f"Input file does not exist: {input_path}")

    converter = _build_converter(input_path, resolved_config)

    try:
        conversion = converter.convert(input_path)
        document = conversion.document
    except Exception as error:
        raise ConversionError(f"Docling conversion failed for {input_path}: {error}") from error

    markdown: str | None = None
    docling_json: str | None = None
    markdown_path: Path | None = None
    json_path: Path | None = None

    if resolved_config.output_format in {"markdown", "both"}:
        markdown = document.export_to_markdown()
    if resolved_config.output_format in {"json", "both"}:
        docling_json = json.dumps(document.export_to_dict(), ensure_ascii=False, indent=2)

    if output_dir is not None:
        output_dir.mkdir(parents=True, exist_ok=True)
        if markdown is not None:
            markdown_path = output_dir / f"{input_path.stem}.md"
            markdown_path.write_text(markdown, encoding="utf-8")
        if docling_json is not None:
            json_path = output_dir / f"{input_path.stem}.json"
            json_path.write_text(docling_json, encoding="utf-8")

    return ConversionResult(
        input_path=input_path,
        markdown=markdown,
        docling_json=docling_json,
        markdown_path=markdown_path,
        json_path=json_path,
        status=str(getattr(conversion, "status", "unknown")),
    )


def _build_converter(input_path: Path, config: ConversionConfig) -> DocumentConverter:
    format_options = {}

    if input_path.suffix.casefold() in VLM_SUFFIXES:
        provider_config = config.provider or _load_provider_config(
            timeout=config.timeout,
            max_tokens=config.max_tokens,
            prompt=config.prompt,
        )
        vlm_pipeline_options = VlmPipelineOptions(
            vlm_options=_build_vlm_options(provider_config),
            generate_page_images=True,
            enable_remote_services=True,
        )
        word_pipeline_options = ConvertPipelineOptions(
            do_picture_description=True,
            enable_remote_services=True,
            picture_description_options=_build_picture_description_options(provider_config),
        )
        format_options = {
            InputFormat.PDF: PdfFormatOption(
                pipeline_cls=VlmPipeline,
                pipeline_options=vlm_pipeline_options,
            ),
            InputFormat.IMAGE: ImageFormatOption(
                pipeline_cls=VlmPipeline,
                pipeline_options=vlm_pipeline_options,
            ),
            InputFormat.DOCX: WordFormatOption(
                pipeline_options=word_pipeline_options,
            ),
        }

    return DocumentConverter(
        allowed_formats=SUPPORTED_FORMATS,
        format_options=format_options,
    )


def _build_vlm_options(config: ProviderVlmConfig) -> ApiVlmOptions:
    return ApiVlmOptions(
        url=_normalize_chat_completions_url(config.base_url),
        headers={"Authorization": config.api_key},
        params={
            "model": config.model,
            "max_tokens": config.max_tokens,
        },
        prompt=config.prompt,
        response_format=ResponseFormat.MARKDOWN,
        timeout=config.timeout,
    )


def _build_picture_description_options(config: ProviderVlmConfig) -> PictureDescriptionApiOptions:
    return PictureDescriptionApiOptions(
        url=_normalize_chat_completions_url(config.base_url),
        headers={"Authorization": config.api_key},
        params={
            "model": config.model,
            "max_tokens": config.max_tokens,
        },
        prompt=config.prompt,
        timeout=config.timeout,
    )


def _load_provider_config(timeout: float, max_tokens: int, prompt: str) -> ProviderVlmConfig:
    load_dotenv()

    env: dict[str, str | None] = {
        "PROVIDER_BASE_URL": os.getenv("PROVIDER_BASE_URL"),
        "PROVIDER_API_KEY": os.getenv("PROVIDER_API_KEY"),
        "PROVIDER_MODEL": os.getenv("PROVIDER_MODEL"),
    }
    missing = [key for key, value in env.items() if value is None or value.strip() == ""]
    if missing:
        joined = ", ".join(missing)
        raise ConversionError(f"Missing OpenAI-compatible provider configuration: {joined}")

    return ProviderVlmConfig(
        base_url=_required_env(env, "PROVIDER_BASE_URL"),
        api_key=_required_env(env, "PROVIDER_API_KEY"),
        model=_required_env(env, "PROVIDER_MODEL"),
        timeout=timeout,
        max_tokens=max_tokens,
        prompt=prompt,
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
