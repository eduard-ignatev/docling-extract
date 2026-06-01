from pathlib import Path

import click

from docling_plugin.converter import ConversionConfig, ConversionError, convert_document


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
    default=Path("outputs"),
    show_default=True,
    help="Directory where Markdown and JSON outputs are written.",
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
    output_dir: Path,
    timeout: float,
    max_tokens: int,
    prompt: str | None,
) -> None:
    """Convert INPUT_PATH to Markdown and Docling JSON."""
    try:
        result = convert_document(
            input_path=input_path,
            output_dir=output_dir,
            config=ConversionConfig(
                timeout=timeout,
                max_tokens=max_tokens,
                **({"prompt": prompt} if prompt is not None else {}),
            ),
        )
    except ConversionError as error:
        click.echo(f"Error: {error}", err=True)
        raise SystemExit(1) from error

    click.echo(f"Markdown: {result.markdown_path}")
    click.echo(f"JSON: {result.json_path}")
