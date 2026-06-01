from pathlib import Path

import click

from docling_extract.converter import ConversionConfig, ConversionError, OutputFormat, convert_document


@click.group()
def cli() -> None:
    """Document extraction commands."""


@cli.command()
@click.argument(
    "input_path",
    type=click.Path(exists=True, file_okay=True, dir_okay=False, path_type=Path),
)
@click.option(
    "--output-dir",
    type=click.Path(file_okay=False, dir_okay=True, path_type=Path),
    default=None,
    help="Directory where output files are written.",
)
@click.option(
    "--output-format",
    type=click.Choice(["markdown", "json", "both"]),
    default="markdown",
    show_default=True,
    help="Output format to write.",
)
@click.option(
    "--timeout",
    type=float,
    default=120.0,
    show_default=True,
    help="Remote VLM request timeout in seconds.",
)
@click.option(
    "--max-tokens",
    type=int,
    default=4096,
    show_default=True,
    help="Maximum tokens requested from the remote VLM.",
)
@click.option(
    "--prompt",
    type=str,
    default=None,
    help="Prompt used for remote VLM OCR/page reading.",
)
def convert(
    input_path: Path,
    output_dir: Path | None,
    output_format: OutputFormat,
    timeout: float,
    max_tokens: int,
    prompt: str | None,
) -> None:
    """Convert INPUT_PATH to the selected output format."""
    try:
        result = convert_document(
            input_path=input_path,
            output_dir=output_dir,
            config=ConversionConfig(
                timeout=timeout,
                max_tokens=max_tokens,
                output_format=output_format,
                **({"prompt": prompt} if prompt is not None else {}),
            ),
        )
    except ConversionError as error:
        click.echo(f"Error: {error}", err=True)
        raise SystemExit(1) from error

    if result.markdown_path is not None:
        click.echo(f"Markdown: {result.markdown_path}")
    if result.json_path is not None:
        click.echo(f"Docling JSON: {result.json_path}")
    if output_dir is None:
        if result.markdown is not None:
            click.echo(result.markdown)
        if result.docling_json is not None:
            click.echo(result.docling_json)
