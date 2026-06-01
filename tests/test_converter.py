from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from docling_plugin import converter
from docling_plugin.converter import (
    AlibabaVlmConfig,
    ConversionConfig,
    ConversionError,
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


def test_non_pdf_conversion_writes_markdown_and_json(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(converter, "DocumentConverter", FakeConverter)
    input_path = tmp_path / "sample.docx"
    input_path.write_text("placeholder", encoding="utf-8")

    result = convert_document(input_path=input_path, output_dir=tmp_path / "out")

    assert result.markdown_path.read_text(encoding="utf-8") == "# Converted"
    assert result.json_path.read_text(encoding="utf-8") == '{\n  "title": "Converted"\n}'
    assert FakeConverter.instances[0].kwargs == {}


def test_pdf_conversion_configures_hybrid_remote_vlm(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(converter, "DocumentConverter", FakeConverter)
    input_path = tmp_path / "sample.pdf"
    input_path.write_bytes(b"%PDF placeholder")
    config = ConversionConfig(
        alibaba=AlibabaVlmConfig(
            base_url="https://example.aliyuncs.com/compatible-mode/v1",
            api_key="test-key",
            model="qwen-vl-plus",
            timeout=33.0,
            max_tokens=1234,
        )
    )

    convert_document(input_path=input_path, output_dir=tmp_path / "out", config=config)

    format_options = FakeConverter.instances[0].kwargs["format_options"]
    pdf_option = format_options[converter.InputFormat.PDF]
    pipeline_options = pdf_option.pipeline_options
    vlm_options = pipeline_options.vlm_options

    assert pdf_option.pipeline_cls is converter.VlmPipeline
    assert pipeline_options.force_backend_text is True
    assert pipeline_options.enable_remote_services is True
    assert str(vlm_options.url) == "https://example.aliyuncs.com/compatible-mode/v1/chat/completions"
    assert vlm_options.headers == {"Authorization": "Bearer test-key"}
    assert vlm_options.params["model"] == "qwen-vl-plus"
    assert vlm_options.params["max_tokens"] == 1234
    assert vlm_options.timeout == 33.0


def test_pdf_conversion_requires_alibaba_config(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.delenv("ALIBABA_BASE_URL", raising=False)
    monkeypatch.delenv("ALIBABA_API_KEY", raising=False)
    monkeypatch.delenv("ALIBABA_MODEL", raising=False)
    monkeypatch.setattr(converter, "load_dotenv", lambda: None)
    input_path = tmp_path / "sample.pdf"
    input_path.write_bytes(b"%PDF placeholder")

    with pytest.raises(ConversionError, match="Missing Alibaba VLM configuration"):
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
