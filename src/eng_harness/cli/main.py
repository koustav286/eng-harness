"""``eng-harness`` commands. Answers go to stdout, diagnostics to stderr."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Annotated

import typer

from eng_harness.cli import circuits as circuits_cli
from eng_harness.cli import compaction as compaction_cli
from eng_harness.cli import execution as execution_cli
from eng_harness.cli import parts as parts_cli
from eng_harness.config import Config, load_config
from eng_harness.core.compiler import CompiledPrompt
from eng_harness.core.context import dedupe, with_context
from eng_harness.core.tokens import ENCODING, TokenCounter
from eng_harness.engine import Engine
from eng_harness.errors import ConfigError, HarnessError
from eng_harness.registry import Registry
from eng_harness.scaffold import add_domain as scaffold_domain
from eng_harness.validation import footprint

app = typer.Typer(
    help="Compact coding-agent tool output and run engineering research workflows.",
    no_args_is_help=True,
    add_completion=False,
    pretty_exceptions_enable=False,
)
app.add_typer(execution_cli.catalog, name="catalog")
app.add_typer(execution_cli.evidence, name="evidence")
app.command("capabilities")(execution_cli.discover)
app.command("execute")(execution_cli.execute)
app.add_typer(circuits_cli.spice_app, name="spice")
app.add_typer(circuits_cli.kicad_app, name="kicad")
app.add_typer(parts_cli.parts_app, name="parts")
app.command("doctor")(circuits_cli.doctor)
app.command("compact")(compaction_cli.terminal)
app.command("compact-mcp")(compaction_cli.proxy)
app.command("compact-hook")(compaction_cli.claude_hook)
app.command("compact-shims")(compaction_cli.shims)

ConfigOption = Annotated[Path | None, typer.Option("--config", help="Path to config.yaml.")]


def _note(message: str) -> None:
    typer.echo(message, err=True)


def _registry(config: Config) -> Registry:
    return Registry.discover(config.domain_dirs)


def _describe(prompt: CompiledPrompt) -> str:
    skills = ", ".join(f"{s.domain}/{s.name}" for s in prompt.selection.skills) or "none"
    domains = ", ".join(prompt.selection.domains) or "none (no trigger matched)"
    return f"domains: {domains} | skills: {skills} | system prompt: {prompt.tokens} tokens"


@app.command()
def run(
    prompt: Annotated[str, typer.Argument(help="The research question, or '-' for stdin.")],
    domain: Annotated[str | None, typer.Option("--domain", "-d", help="Domain id.")] = None,
    skill: Annotated[
        list[str] | None, typer.Option("--skill", "-s", help="Skill name (up to two).")
    ] = None,
    auto: Annotated[
        bool, typer.Option("--auto", help="Infer domain and skill (default without --domain).")
    ] = False,
    provider: Annotated[
        str | None, typer.Option(help="Provider profile. See eng-harness providers.")
    ] = None,
    model: Annotated[str | None, typer.Option(help="Model id for the provider.")] = None,
    context: Annotated[
        list[Path] | None, typer.Option("--context", "-c", help="Text file to include.")
    ] = None,
    digest: Annotated[
        bool, typer.Option("--digest", help="Condense --context files first; cached per chunk.")
    ] = False,
    max_output_tokens: Annotated[int | None, typer.Option(min=1)] = None,
    effort: Annotated[str | None, typer.Option(help="Reasoning effort, e.g. low.")] = None,
    no_cache: Annotated[bool, typer.Option("--no-cache", help="Skip the disk cache.")] = False,
    dry_run: Annotated[
        bool, typer.Option("--dry-run", help="Print the system prompt; call no model.")
    ] = False,
    export_prompt: Annotated[
        bool, typer.Option("--export-prompt", help="Output system and user prompts as JSON.")
    ] = False,
    config_path: ConfigOption = None,
) -> None:
    """Answer PROMPT using only the matching domain rules and skills."""
    if auto and (domain or skill):
        raise typer.BadParameter("--auto cannot be combined with --domain or --skill")
    if export_prompt and (dry_run or digest):
        raise typer.BadParameter("--export-prompt cannot be combined with --dry-run or --digest")
    text = sys.stdin.read() if prompt == "-" else prompt
    if not text.strip():
        raise typer.BadParameter("the prompt is empty")
    config = load_config(config_path)
    if provider and provider not in config.provider_names():
        raise typer.BadParameter(f"unknown provider '{provider}'", param_hint="--provider")
    if no_cache:
        config.cache.enabled = False
    engine = Engine(config, _registry(config), provider, model)

    reason = "stop"
    if dry_run or export_prompt:
        compiled, budgeter = engine.compile(text, domain, skill or ())
        if export_prompt:
            documents = dedupe(_read_context(path) for path in context or ())
            typer.echo(json.dumps({"system": compiled.text, "user": with_context(text, documents)}))
        else:
            typer.echo(compiled.text)
        warnings = tuple(budgeter.warnings)
        _note(f"\n[{_describe(compiled)}]")
    else:
        result = engine.run(
            text,
            domain,
            skill or (),
            [_read_context(p) for p in context or ()],
            digest,
            max_output_tokens,
            effort,
        )
        compiled, warnings = result.prompt, result.warnings
        reason = result.response.finish_reason
        typer.echo(result.response.text)
        usage = result.usage
        source = "disk cache" if result.from_cache else result.response.model
        _note(
            f"\n[{_describe(compiled)}]\n[{source} | calls: {result.calls} | "
            f"in: {usage.input} (cached {usage.cached}) | out: {usage.output}]"
        )
    for dropped in compiled.dropped:
        _note(f"warning: dropped {dropped} to fit max_system_tokens")
    for warning in warnings:
        _note(f"warning: {warning}")
    if reason != "stop":
        hint = "; raise --max-output-tokens" if reason == "length" else ""
        raise HarnessError(f"the answer is incomplete (finish reason: {reason}{hint})")


@app.command("providers")
def list_providers(config_path: ConfigOption = None) -> None:
    """List available model provider profiles."""
    for name in load_config(config_path).provider_names():
        typer.echo(name)


def _read_context(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raise ConfigError(f"{path}: not UTF-8 text; convert PDFs to text first") from None
    except OSError as exc:
        raise ConfigError(f"{path}: {exc.strerror}") from exc


@app.command("list")
def list_domains(
    config_path: ConfigOption = None,
    sector: Annotated[
        str | None, typer.Option(help="Only show skills tagged with this sector.")
    ] = None,
) -> None:
    """Show installed domains and skills with their token footprints."""
    counter = TokenCounter()
    shown = 0
    for domain in _registry(load_config(config_path)):
        manifest = domain.manifest
        sizes = footprint(domain, counter)
        specs = [s for s in manifest.skills if sector is None or s.sector == sector]
        if not specs:
            continue
        shown += len(specs)
        typer.echo(f"{manifest.id}  {manifest.name}  (budget {manifest.token_budget})")
        typer.echo(f"  {'primitives':<26}{sizes.primitives:>5}")
        # The sector column only appears for domains that tag their workflows.
        tagged = any(s.sector for s in manifest.skills)
        for spec in specs:
            schema = sizes.schemas[spec.output_schema] if spec.output_schema else 0
            size = f"{sizes.skills[spec.name]:>5} +{schema:>3} schema"
            tag = f"{spec.sector or '-':<18}" if tagged else ""
            typer.echo(f"  {spec.name:<26}{size}  {tag}{spec.description}")
    if sector is not None and shown == 0:
        raise ConfigError(f"no skill is tagged with sector '{sector}'")
    kind = f"exact {ENCODING} counts" if counter.exact else "ESTIMATES (tokenizer unavailable)"
    _note(f"\n[tokens: {kind}]")


@app.command("add-domain")
def add_domain(
    name: Annotated[str, typer.Argument(help="Folder name and id, e.g. 'aero'.")],
    directory: Annotated[Path, typer.Option("--dir", help="Folder that holds the domains.")] = Path(
        "domains"
    ),
) -> None:
    """Scaffold a new domain folder."""
    folder = scaffold_domain(name, directory)
    typer.echo(f"created {folder}")
    typer.echo("next: edit manifest.yaml and primitives.md, then run scripts/validate_domains.py")


def main() -> None:
    """Entry point: UTF-8 output everywhere, one-line errors instead of tracebacks."""
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        app()
    except HarnessError as exc:
        _note(f"error: {exc}")
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
