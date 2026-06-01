from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from docling_extract import converter
from docling_extract.converter import (
    ConversionConfig,
    ConversionError,
    ProviderVlmConfig,
    convert_document,
)


class FakeDocument:
    def export_to_markdown(self) -> str:
        return "# Converted"

    def export_to_dict(self) -> dict[str, Any]:
        return {"title": "Converted"}


class FakeConverter:
    instances: list["FakeConverter"] = []

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self.args = args
        self.kwargs = kwargs
        FakeConverter.instances.append(self)

    def convert(self, input_path: Path) -> SimpleNamespace:
        return SimpleNamespace(document=FakeDocument(), status="success", input_path=input_path)


@pytest.fixture(autouse=True)
def reset_fake_converter() -> None:
    FakeConverter.instances = []


def test_conversion_writes_markdown_by_default(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(converter, "DocumentConverter", FakeConverter)
    input_path = tmp_path / "sample.csv"
    input_path.write_text("placeholder", encoding="utf-8")

    result = convert_document(input_path=input_path, output_dir=tmp_path / "out")

    assert result.markdown == "# Converted"
    assert result.markdown_path is not None
    assert result.markdown_path.read_text(encoding="utf-8") == "# Converted"
    assert result.docling_json is None
    assert result.json_path is None
    assert not (tmp_path / "out" / "sample.json").exists()
    assert FakeConverter.instances[0].kwargs == {
        "allowed_formats": converter.SUPPORTED_FORMATS,
        "format_options": {},
    }


def test_conversion_can_write_docling_json_only(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(converter, "DocumentConverter", FakeConverter)
    input_path = tmp_path / "sample.csv"
    input_path.write_text("placeholder", encoding="utf-8")

    result = convert_document(
        input_path=input_path,
        output_dir=tmp_path / "out",
        config=ConversionConfig(output_format="json"),
    )

    assert result.markdown is None
    assert result.markdown_path is None
    assert result.docling_json == '{\n  "title": "Converted"\n}'
    assert result.json_path is not None
    assert result.json_path.read_text(encoding="utf-8") == '{\n  "title": "Converted"\n}'
    assert not (tmp_path / "out" / "sample.md").exists()


def test_conversion_can_write_both_formats(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(converter, "DocumentConverter", FakeConverter)
    input_path = tmp_path / "sample.csv"
    input_path.write_text("placeholder", encoding="utf-8")

    result = convert_document(
        input_path=input_path,
        output_dir=tmp_path / "out",
        config=ConversionConfig(output_format="both"),
    )

    assert result.markdown == "# Converted"
    assert result.docling_json == '{\n  "title": "Converted"\n}'
    assert result.markdown_path is not None
    assert result.json_path is not None
    assert result.markdown_path.read_text(encoding="utf-8") == "# Converted"
    assert result.json_path.read_text(encoding="utf-8") == '{\n  "title": "Converted"\n}'


def test_conversion_returns_output_without_writing_when_output_dir_is_omitted(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(converter, "DocumentConverter", FakeConverter)
    input_path = tmp_path / "sample.csv"
    input_path.write_text("placeholder", encoding="utf-8")

    result = convert_document(input_path=input_path)

    assert result.markdown == "# Converted"
    assert result.markdown_path is None
    assert result.json_path is None
    assert not (tmp_path / "sample.md").exists()


def test_pdf_conversion_configures_hybrid_remote_vlm(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(converter, "DocumentConverter", FakeConverter)
    input_path = tmp_path / "sample.pdf"
    input_path.write_bytes(b"%PDF placeholder")
    config = ConversionConfig(
        provider=ProviderVlmConfig(
            base_url="https://example.aliyuncs.com/compatible-mode/v1",
            api_key="test-key",
            model="qwen-vl-plus",
            timeout=33.0,
            max_tokens=1234,
        )
    )

    convert_document(input_path=input_path, output_dir=tmp_path / "out", config=config)

    assert FakeConverter.instances[0].kwargs["allowed_formats"] == converter.SUPPORTED_FORMATS
    format_options = FakeConverter.instances[0].kwargs["format_options"]
    pdf_option = format_options[converter.InputFormat.PDF]
    pipeline_options = pdf_option.pipeline_options
    vlm_options = pipeline_options.vlm_options

    assert pdf_option.pipeline_cls is converter.VlmPipeline
    assert pipeline_options.enable_remote_services is True
    assert str(vlm_options.url) == "https://example.aliyuncs.com/compatible-mode/v1/chat/completions"
    assert vlm_options.headers == {"Authorization": "test-key"}
    assert vlm_options.params["model"] == "qwen-vl-plus"
    assert vlm_options.params["max_tokens"] == 1234
    assert vlm_options.prompt == converter.OCR_PROMPT
    assert vlm_options.response_format is converter.ResponseFormat.MARKDOWN
    assert vlm_options.timeout == 33.0


def test_image_conversion_uses_vlm_pipeline(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(converter, "DocumentConverter", FakeConverter)
    input_path = tmp_path / "sample.jpg"
    input_path.write_bytes(b"image placeholder")
    config = ConversionConfig(
        provider=ProviderVlmConfig(
            base_url="https://example.aliyuncs.com/compatible-mode/v1",
            api_key="test-key",
            model="qwen-vl-plus",
        )
    )

    convert_document(input_path=input_path, output_dir=tmp_path / "out", config=config)

    image_option = FakeConverter.instances[0].kwargs["format_options"][converter.InputFormat.IMAGE]
    pipeline_options = image_option.pipeline_options

    assert image_option.pipeline_cls is converter.VlmPipeline
    assert pipeline_options.generate_page_images is True
    assert pipeline_options.enable_remote_services is True
    assert pipeline_options.vlm_options.response_format is converter.ResponseFormat.MARKDOWN


def test_docx_conversion_configures_picture_description(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(converter, "DocumentConverter", FakeConverter)
    input_path = tmp_path / "sample.docx"
    input_path.write_text("placeholder", encoding="utf-8")
    config = ConversionConfig(
        provider=ProviderVlmConfig(
            base_url="https://example.aliyuncs.com/compatible-mode/v1",
            api_key="test-key",
            model="qwen-vl-plus",
        )
    )

    convert_document(input_path=input_path, output_dir=tmp_path / "out", config=config)

    word_option = FakeConverter.instances[0].kwargs["format_options"][converter.InputFormat.DOCX]
    pipeline_options = word_option.pipeline_options
    picture_options = pipeline_options.picture_description_options

    assert pipeline_options.do_picture_description is True
    assert pipeline_options.enable_remote_services is True
    assert str(picture_options.url) == "https://example.aliyuncs.com/compatible-mode/v1/chat/completions"
    assert picture_options.headers == {"Authorization": "test-key"}
    assert picture_options.params["model"] == "qwen-vl-plus"
    assert picture_options.prompt == converter.OCR_PROMPT


@pytest.mark.parametrize("filename", ["sample.pdf", "sample.jpg", "sample.docx"])
def test_vlm_formats_require_provider_config(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    filename: str,
) -> None:
    monkeypatch.delenv("PROVIDER_BASE_URL", raising=False)
    monkeypatch.delenv("PROVIDER_API_KEY", raising=False)
    monkeypatch.delenv("PROVIDER_MODEL", raising=False)
    monkeypatch.setattr(converter, "load_dotenv", lambda: None)
    input_path = tmp_path / filename
    input_path.write_bytes(b"placeholder")

    with pytest.raises(ConversionError, match="Missing OpenAI-compatible provider configuration"):
        convert_document(input_path=input_path, output_dir=tmp_path / "out")


@pytest.mark.parametrize(
    ("base_url", "expected"),
    [
        ("https://example.com/compatible-mode/v1", "https://example.com/compatible-mode/v1/chat/completions"),
        ("https://example.com/compatible-mode/v1/chat/completions", "https://example.com/compatible-mode/v1/chat/completions"),
        ("https://example.com/compatible-mode", "https://example.com/compatible-mode/v1/chat/completions"),
    ],
)
def test_normalize_chat_completions_url(base_url: str, expected: str) -> None:
    assert converter._normalize_chat_completions_url(base_url) == expected
