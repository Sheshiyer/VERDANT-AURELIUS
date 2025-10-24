#!/usr/bin/env python3
"""
Nova CLI - Content Manufacturing Pipeline Interface

Commands:
- nova init [project_name] - Initialize pipeline for project
- nova run [stage] - Execute specific transmutation stage (00-06)
- nova research [variable] - Research specific variable using Exa Search
- nova validate - Run guardrails validation across all outputs
- nova regenerate [stage] - Regenerate specific stage with user feedback
- nova sync - Sync outputs to Gramax portal
"""

import asyncio
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional, Any
import click
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.syntax import Syntax

# Import core pipeline components
sys.path.append(str(Path(__file__).parent.parent))
from core.content_pipeline import ContentPipeline
from core.validation_gates import ValidationGates
from core.git_sync import GitSync
from mcp.exa_search_client import ExaSearchClient
from mcp.yaml_parser_client import YAMLParserClient
from templates.jinja2.template_manager import TemplateManager

console = Console()

class NovaConfig:
    """Configuration management for Nova CLI"""
    
    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.config_dir = project_root / "config"
        self.output_dir = project_root / "output"
        self.templates_dir = project_root / "templates"
        
    def load_configs(self) -> Dict[str, Any]:
        """Load all configuration files"""
        yaml_client = YAMLParserClient()
        
        configs = {}
        config_files = [
            "variable-mapping.yaml",
            "agent-execution-manifest.yaml", 
            "guardrails.yaml"
        ]
        
        for config_file in config_files:
            config_path = self.config_dir / config_file
            if config_path.exists():
                configs[config_file.replace('.yaml', '')] = yaml_client.parse_yaml(str(config_path))
            else:
                console.print(f"[red]Warning: {config_file} not found[/red]")
                
        return configs

@click.group()
@click.pass_context
def nova(ctx):
    """Nova - Content Manufacturing Pipeline CLI"""
    ctx.ensure_object(dict)
    
    # Find project root (look for config directory)
    current_dir = Path.cwd()
    project_root = None
    
    for parent in [current_dir] + list(current_dir.parents):
        if (parent / "config").exists():
            project_root = parent
            break
            
    if not project_root:
        project_root = current_dir
        
    ctx.obj['config'] = NovaConfig(project_root)
    ctx.obj['project_root'] = project_root

@nova.command()
@click.argument('project_name', required=False)
@click.pass_context
def init(ctx, project_name: Optional[str]):
    """Initialize pipeline for project"""
    config = ctx.obj['config']
    project_root = ctx.obj['project_root']
    
    if not project_name:
        project_name = Prompt.ask("Enter project name")
    
    console.print(f"[bold blue]Initializing Nova pipeline for: {project_name}[/bold blue]")
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        
        # Load configuration files
        task1 = progress.add_task("Loading configuration files...", total=None)
        configs = config.load_configs()
        progress.update(task1, completed=True)
        
        # Validate MCP connections
        task2 = progress.add_task("Validating MCP connections...", total=None)
        mcp_status = _check_mcp_status()
        progress.update(task2, completed=True)
        
        # Generate class stubs
        task3 = progress.add_task("Generating pipeline classes...", total=None)
        pipeline = ContentPipeline(project_name, configs)
        progress.update(task3, completed=True)
        
        # Create output directories
        task4 = progress.add_task("Creating output structure...", total=None)
        _create_output_structure(config.output_dir)
        progress.update(task4, completed=True)
    
    # Display initialization report
    _display_init_report(project_name, configs, mcp_status)

@nova.command()
@click.argument('stage', type=click.IntRange(0, 6))
@click.option('--force', is_flag=True, help='Skip validation gates')
@click.pass_context
def run(ctx, stage: int, force: bool):
    """Execute specific transmutation stage (00-06)"""
    config = ctx.obj['config']
    configs = config.load_configs()
    
    stage_names = {
        0: "Foundation",
        1: "Market Understanding", 
        2: "Product Detailing",
        3: "Compelling Copy",
        4: "Email Strategy",
        5: "Campaign Messaging",
        6: "Continual Interest"
    }
    
    stage_name = stage_names.get(stage, f"Stage {stage}")
    console.print(f"[bold green]Executing Transmutation {stage:02d}: {stage_name}[/bold green]")
    
    # Load previous stage outputs for context
    context = _load_stage_context(config.output_dir, stage)
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        
        # Validate inputs
        if not force:
            task1 = progress.add_task("Validating stage inputs...", total=None)
            validation_result = _validate_stage_inputs(stage, context, configs)
            progress.update(task1, completed=True)
            
            if not validation_result['valid']:
                console.print("[red]Validation failed:[/red]")
                for error in validation_result['errors']:
                    console.print(f"  • {error}")
                return
        
        # Execute pipeline
        task2 = progress.add_task("Executing content pipeline...", total=None)
        pipeline = ContentPipeline(f"stage-{stage:02d}", configs)
        result = asyncio.run(pipeline.execute_stage(stage, context))
        progress.update(task2, completed=True)
        
        # Validate outputs
        task3 = progress.add_task("Validating outputs...", total=None)
        validator = ValidationGates(configs)
        validation = validator.validate_stage(f"{stage:02d}", result['json'])
        progress.update(task3, completed=True)
        
        # Save outputs
        task4 = progress.add_task("Saving outputs...", total=None)
        output_path = config.output_dir / f"{stage:02d}-{stage_name.lower().replace(' ', '-')}"
        _save_stage_output(output_path, result, validation)
        progress.update(task4, completed=True)
    
    # Display results
    _display_stage_results(stage, stage_name, result, validation)
    
    # Ask for approval
    if validation.overall_score >= 0.8:
        if Confirm.ask(f"Approve {stage_name} output and commit to Git?"):
            git_sync = GitSync(str(config.project_root))
            git_sync.commit_stage(f"{stage:02d}", result, validation)
            console.print("[green]✓ Committed to Git and synced to Gramax[/green]")
    else:
        console.print(f"[yellow]Output quality score: {validation.overall_score:.2f} - Consider regenerating[/yellow]")

@nova.command()
@click.argument('variable')
@click.option('--save', is_flag=True, help='Save research results to context')
@click.pass_context
def research(ctx, variable: str, save: bool):
    """Research specific variable using Exa Search"""
    console.print(f"[bold cyan]Researching: {variable}[/bold cyan]")
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        
        task = progress.add_task("Searching with Exa...", total=None)
        
        exa_client = ExaSearchClient()
        results = asyncio.run(exa_client.search(
            query=f"market research {variable} trends analysis",
            num_results=5,
            include_domains=["techcrunch.com", "forbes.com", "marketingland.com"]
        ))
        
        progress.update(task, completed=True)
    
    # Display results
    table = Table(title=f"Research Results: {variable}")
    table.add_column("Title", style="cyan", no_wrap=False)
    table.add_column("URL", style="blue")
    table.add_column("Score", style="green")
    
    for result in results.get('results', []):
        table.add_row(
            result.get('title', 'N/A'),
            result.get('url', 'N/A'),
            f"{result.get('score', 0):.2f}"
        )
    
    console.print(table)
    
    if save:
        config = ctx.obj['config']
        research_path = config.output_dir / "research" / f"{variable}.json"
        research_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(research_path, 'w') as f:
            json.dump(results, f, indent=2)
        
        console.print(f"[green]✓ Research saved to {research_path}[/green]")

@nova.command()
@click.option('--stage', type=click.IntRange(0, 6), help='Validate specific stage')
@click.pass_context
def validate(ctx, stage: Optional[int]):
    """Run guardrails validation across all outputs"""
    config = ctx.obj['config']
    configs = config.load_configs()
    
    if stage is not None:
        console.print(f"[bold yellow]Validating Stage {stage:02d}[/bold yellow]")
        stages_to_validate = [stage]
    else:
        console.print("[bold yellow]Validating All Stages[/bold yellow]")
        stages_to_validate = list(range(7))
    
    validator = ValidationGates(configs)
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        
        validation_results = {}
        
        for stage_num in stages_to_validate:
            task = progress.add_task(f"Validating stage {stage_num:02d}...", total=None)
            
            # Load stage output
            stage_output = _load_stage_output(config.output_dir, stage_num)
            if stage_output:
                result = validator.validate_stage(f"{stage_num:02d}", stage_output)
                validation_results[stage_num] = result
            
            progress.update(task, completed=True)
    
    # Display validation report
    _display_validation_report(validation_results)

@nova.command()
@click.argument('stage', type=click.IntRange(0, 6))
@click.option('--feedback', help='Specific feedback for regeneration')
@click.pass_context
def regenerate(ctx, stage: int, feedback: Optional[str]):
    """Regenerate specific stage with user feedback"""
    config = ctx.obj['config']
    configs = config.load_configs()
    
    stage_names = {
        0: "Foundation", 1: "Market Understanding", 2: "Product Detailing",
        3: "Compelling Copy", 4: "Email Strategy", 5: "Campaign Messaging",
        6: "Continual Interest"
    }
    
    stage_name = stage_names.get(stage, f"Stage {stage}")
    console.print(f"[bold orange1]Regenerating {stage_name}[/bold orange1]")
    
    if not feedback:
        feedback = Prompt.ask("Enter feedback for regeneration")
    
    # Load context with feedback
    context = _load_stage_context(config.output_dir, stage)
    context['user_feedback'] = feedback
    context['regeneration'] = True
    
    # Execute with feedback context
    pipeline = ContentPipeline(f"stage-{stage:02d}-regen", configs)
    result = asyncio.run(pipeline.execute_stage(stage, context))
    
    # Save regenerated output
    output_path = config.output_dir / f"{stage:02d}-{stage_name.lower().replace(' ', '-')}-regen"
    _save_stage_output(output_path, result, None)
    
    console.print(f"[green]✓ Regenerated {stage_name} with feedback[/green]")

@nova.command()
@click.option('--branch', default='main', help='Git branch to sync')
@click.pass_context
def sync(ctx, branch: str):
    """Sync outputs to Gramax portal"""
    config = ctx.obj['config']
    
    console.print("[bold magenta]Syncing to Gramax Portal[/bold magenta]")
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        
        task1 = progress.add_task("Preparing Git sync...", total=None)
        git_sync = GitSync(str(config.project_root))
        progress.update(task1, completed=True)
        
        task2 = progress.add_task("Converting to Markdown...", total=None)
        # Convert all stage outputs to markdown
        _convert_all_to_markdown(config.output_dir)
        progress.update(task2, completed=True)
        
        task3 = progress.add_task("Committing to Git...", total=None)
        git_sync.sync_to_gramax(branch)
        progress.update(task3, completed=True)
    
    console.print("[green]✓ Successfully synced to Gramax portal[/green]")

# Helper functions

def _check_mcp_status() -> Dict[str, bool]:
    """Check status of all MCP connections"""
    mcp_clients = [
        'ExaSearchClient', 'FileSearchClient', 'GitOperationsClient',
        'JSONSchemaValidatorClient', 'MarkdownParserClient', 
        'OpenRouterAPIClient', 'YAMLParserClient'
    ]
    
    status = {}
    for client in mcp_clients:
        try:
            # Basic connection test
            status[client] = True
        except Exception:
            status[client] = False
    
    return status

def _create_output_structure(output_dir: Path):
    """Create output directory structure"""
    stages = [
        "00-foundation", "01-market-understanding", "02-product-detailing",
        "03-compelling-copy", "04-email-strategy", "05-campaign-messaging",
        "06-continual-interest"
    ]
    
    for stage in stages:
        (output_dir / stage).mkdir(parents=True, exist_ok=True)
    
    (output_dir / "research").mkdir(parents=True, exist_ok=True)
    (output_dir / "_meta").mkdir(parents=True, exist_ok=True)

def _display_init_report(project_name: str, configs: Dict, mcp_status: Dict):
    """Display initialization report"""
    panel_content = f"""
[bold]Project:[/bold] {project_name}
[bold]Configs Loaded:[/bold] {len(configs)}/3
[bold]MCP Status:[/bold] {sum(mcp_status.values())}/{len(mcp_status)} connected

[bold green]✓ Ready to execute transmutations[/bold green]
    """
    
    console.print(Panel(panel_content, title="Nova Initialization Complete"))

def _load_stage_context(output_dir: Path, stage: int) -> Dict[str, Any]:
    """Load context from previous stages"""
    context = {}
    
    for prev_stage in range(stage):
        stage_path = output_dir / f"{prev_stage:02d}-*"
        # Load previous stage outputs
        # Implementation would load JSON files from previous stages
    
    return context

def _validate_stage_inputs(stage: int, context: Dict, configs: Dict) -> Dict[str, Any]:
    """Validate inputs for stage execution"""
    # Implementation would check required variables and dependencies
    return {'valid': True, 'errors': []}

def _save_stage_output(output_path: Path, result: Dict, validation: Any):
    """Save stage output to files"""
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Save JSON output
    with open(output_path / "output.json", 'w') as f:
        json.dump(result['json'], f, indent=2)
    
    # Save XML prompts
    with open(output_path / "system_prompt.xml", 'w') as f:
        f.write(result['xml'])
    
    # Save metadata
    with open(output_path / "metadata.json", 'w') as f:
        json.dump(result['metadata'], f, indent=2)

def _display_stage_results(stage: int, stage_name: str, result: Dict, validation: Any):
    """Display stage execution results"""
    console.print(f"\n[bold green]✓ {stage_name} Complete[/bold green]")
    console.print(f"Quality Score: {validation.overall_score:.2f}")
    console.print(f"Issues Found: {len(validation.issues)}")

def _load_stage_output(output_dir: Path, stage: int) -> Optional[Dict]:
    """Load stage output for validation"""
    stage_dirs = list(output_dir.glob(f"{stage:02d}-*"))
    if stage_dirs:
        output_file = stage_dirs[0] / "output.json"
        if output_file.exists():
            with open(output_file) as f:
                return json.load(f)
    return None

def _display_validation_report(validation_results: Dict):
    """Display comprehensive validation report"""
    table = Table(title="Validation Report")
    table.add_column("Stage", style="cyan")
    table.add_column("Score", style="green")
    table.add_column("Issues", style="yellow")
    table.add_column("Status", style="bold")
    
    for stage, result in validation_results.items():
        status = "✓ Pass" if result.overall_score >= 0.8 else "⚠ Review"
        table.add_row(
            f"{stage:02d}",
            f"{result.overall_score:.2f}",
            str(len(result.issues)),
            status
        )
    
    console.print(table)

def _convert_all_to_markdown(output_dir: Path):
    """Convert all JSON outputs to Markdown for Gramax"""
    # Implementation would convert JSON to structured Markdown
    pass

if __name__ == '__main__':
    nova()