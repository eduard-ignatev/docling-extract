from pathlib import Path

from click.testing import CliRunner

from docling_extract import cli as cli_module
from docling_extract.converter import ConversionError, ConversionResult


def test_cli_convert_reports_output_paths(monkeypatch, tmp_path: Path) -> None:
    input_path = tmp_path / "sample.docx"
    input_path.write_text("placeholder", encoding="utf-8")
    markdown_path = tmp_path / "out" / "sample.md"

    def fake_convert_document(input_path: Path, output_dir: Path, config) -> ConversionResult:
        return ConversionResult(
            input_path=input_path,
            markdown="# Converted",
            docling_json=None,
            markdown_path=markdown_path,
            json_path=None,
            status="success",
        )

    monkeypatch.setattr(cli_module, "convert_document", fake_convert_document)

    result = CliRunner().invoke(
        cli_module.cli,
        ["convert", str(input_path), "--output-dir", str(tmp_path / "out")],
    )

    assert result.exit_code == 0
    assert f"Markdown: {markdown_path}" in result.output
    assert "Docling JSON:" not in result.output


def test_cli_convert_can_select_json_output(monkeypatch, tmp_path: Path) -> None:
    input_path = tmp_path / "sample.docx"
    input_path.write_text("placeholder", encoding="utf-8")
    json_path = tmp_path / "out" / "sample.json"
    captured_config = None

    def fake_convert_document(input_path: Path, output_dir: Path, config) -> ConversionResult:
        nonlocal captured_config
        captured_config = config
        return ConversionResult(
            input_path=input_path,
            markdown=None,
            docling_json='{\n  "title": "Converted"\n}',
            markdown_path=None,
            json_path=json_path,
            status="success",
        )

    monkeypatch.setattr(cli_module, "convert_document", fake_convert_document)

    result = CliRunner().invoke(
        cli_module.cli,
        [
            "convert",
            str(input_path),
            "--output-dir",
            str(tmp_path / "out"),
            "--output-format",
            "json",
        ],
    )

    assert result.exit_code == 0
    assert captured_config.output_format == "json"
    assert "Markdown:" not in result.output
    assert f"Docling JSON: {json_path}" in result.output


def test_cli_convert_prints_markdown_when_output_dir_is_omitted(monkeypatch, tmp_path: Path) -> None:
    input_path = tmp_path / "sample.docx"
    input_path.write_text("placeholder", encoding="utf-8")
    captured_output_dir = "unset"

    def fake_convert_document(input_path: Path, output_dir: Path | None, config) -> ConversionResult:
        nonlocal captured_output_dir
        captured_output_dir = output_dir
        return ConversionResult(
            input_path=input_path,
            markdown="# Converted",
            docling_json=None,
            markdown_path=None,
            json_path=None,
            status="success",
        )

    monkeypatch.setattr(cli_module, "convert_document", fake_convert_document)

    result = CliRunner().invoke(cli_module.cli, ["convert", str(input_path)])

    assert result.exit_code == 0
    assert captured_output_dir is None
    assert result.output == "# Converted\n"


def test_cli_convert_prints_json_when_selected_without_output_dir(
    monkeypatch,
    tmp_path: Path,
) -> None:
    input_path = tmp_path / "sample.docx"
    input_path.write_text("placeholder", encoding="utf-8")

    def fake_convert_document(input_path: Path, output_dir: Path | None, config) -> ConversionResult:
        return ConversionResult(
            input_path=input_path,
            markdown=None,
            docling_json='{\n  "title": "Converted"\n}',
            markdown_path=None,
            json_path=None,
            status="success",
        )

    monkeypatch.setattr(cli_module, "convert_document", fake_convert_document)

    result = CliRunner().invoke(
        cli_module.cli,
        ["convert", str(input_path), "--output-format", "json"],
    )

    assert result.exit_code == 0
    assert result.output == '{\n  "title": "Converted"\n}\n'


def test_cli_convert_prints_conversion_error(monkeypatch, tmp_path: Path) -> None:
    input_path = tmp_path / "sample.pdf"
    input_path.write_bytes(b"%PDF placeholder")

    def fake_convert_document(input_path: Path, output_dir: Path | None, config) -> ConversionResult:
        raise ConversionError("missing config")

    monkeypatch.setattr(cli_module, "convert_document", fake_convert_document)

    result = CliRunner().invoke(cli_module.cli, ["convert", str(input_path)])

    assert result.exit_code == 1
    assert "Error: missing config" in result.output
