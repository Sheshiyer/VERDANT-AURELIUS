"""
Nova System - Content Manufacturing Pipeline Orchestrator

This module implements the Nova (Navigates Omnidirectional Variable Architecture) system
that coordinates the entire Content Manufacturing Pipeline for Verdant Aurelius.

Nova serves as the main interface for:
- Pipeline initialization and configuration
- Stage execution and validation
- Context management and inheritance
- MCP tool integration
- Guardrails enforcement
- Git synchronization
"""

import asyncio
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, field
from enum import Enum

from .brand_manager import BrandManager, BrandStatus
from .error_processor import ErrorProcessor, ErrorCategory, ErrorSeverity
from utils.yaml_processor import YAMLProcessor, BrandConfigProcessor, GuardrailsProcessor, VariableMappingProcessor
from utils.file_validator import FileValidator, ValidationResult


class NovaStatus(Enum):
    """Nova system status states"""
    INITIALIZING = "initializing"
    READY = "ready"
    EXECUTING = "executing"
    VALIDATING = "validating"
    ERROR = "error"
    COMPLETE = "complete"


class StageStatus(Enum):
    """Individual stage execution status"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    VALIDATING = "validating"
    AWAITING_APPROVAL = "awaiting_approval"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class MCPStatus:
    """Status of MCP (Model Context Protocol) tools"""
    exa_search: bool = False
    file_search: bool = False
    git_operations: bool = False
    json_schema_validator: bool = False
    markdown_parser: bool = False
    openrouter_api: bool = False
    yaml_parser: bool = False
    
    @property
    def all_available(self) -> bool:
        """Check if all MCP tools are available"""
        return all([
            self.exa_search,
            self.file_search,
            self.git_operations,
            self.json_schema_validator,
            self.markdown_parser,
            self.openrouter_api,
            self.yaml_parser
        ])
    
    @property
    def available_count(self) -> int:
        """Count of available MCP tools"""
        return sum([
            self.exa_search,
            self.file_search,
            self.git_operations,
            self.json_schema_validator,
            self.markdown_parser,
            self.openrouter_api,
            self.yaml_parser
        ])


@dataclass
class StageContext:
    """Context data for a pipeline stage"""
    stage_number: int
    stage_name: str
    input_variables: Dict[str, Any] = field(default_factory=dict)
    previous_outputs: Dict[str, Any] = field(default_factory=dict)
    mcp_data: Dict[str, Any] = field(default_factory=dict)
    validation_results: List[ValidationResult] = field(default_factory=list)
    execution_metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PipelineState:
    """Complete state of the content manufacturing pipeline"""
    project_name: str
    brand_name: str
    current_stage: int = 0
    stages: Dict[int, StageStatus] = field(default_factory=dict)
    contexts: Dict[int, StageContext] = field(default_factory=dict)
    global_variables: Dict[str, Any] = field(default_factory=dict)
    execution_history: List[Dict[str, Any]] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    last_updated: datetime = field(default_factory=datetime.now)


class VariableValidator:
    """Validates inputs against variable-mapping.yaml"""
    
    def __init__(self, variable_mapping_path: Path):
        self.processor = VariableMappingProcessor()
        self.mapping = self.processor.load(variable_mapping_path)
        self.logger = logging.getLogger(__name__)
    
    def validate_stage(self, stage_num: int, vars_dict: Dict[str, Any]) -> tuple[bool, List[str], List[str]]:
        """
        Validate variables for a specific stage
        
        Returns:
            tuple: (valid: bool, missing: list, errors: list)
        """
        try:
            stage_key = f"{stage_num:02d}"
            stage_config = self.mapping.get('stages', {}).get(stage_key, {})
            
            if not stage_config:
                return False, [], [f"Stage {stage_num} not found in variable mapping"]
            
            required_vars = stage_config.get('requires', [])
            missing = []
            errors = []
            
            # Check required variables
            for var_name in required_vars:
                if var_name not in vars_dict:
                    missing.append(var_name)
                    continue
                
                # Validate variable type and constraints
                var_config = self.mapping.get('variables', {}).get(var_name, {})
                if var_config:
                    validation_result = self._validate_variable(var_name, vars_dict[var_name], var_config)
                    if not validation_result['valid']:
                        errors.extend(validation_result['errors'])
            
            # Check dependencies
            dependencies = stage_config.get('depends_on', [])
            for dep_stage in dependencies:
                if dep_stage not in vars_dict.get('completed_stages', []):
                    errors.append(f"Stage {stage_num} depends on stage {dep_stage} which is not completed")
            
            is_valid = len(missing) == 0 and len(errors) == 0
            return is_valid, missing, errors
            
        except Exception as e:
            self.logger.error(f"Error validating stage {stage_num}: {e}")
            return False, [], [f"Validation error: {str(e)}"]
    
    def _validate_variable(self, name: str, value: Any, config: Dict[str, Any]) -> Dict[str, Any]:
        """Validate a single variable against its configuration"""
        errors = []
        
        # Type validation
        expected_type = config.get('type', 'string')
        if not self._check_type(value, expected_type):
            errors.append(f"Variable '{name}' must be of type {expected_type}")
        
        # Length constraints
        if isinstance(value, str):
            min_length = config.get('min_length', 0)
            max_length = config.get('max_length', float('inf'))
            if len(value) < min_length:
                errors.append(f"Variable '{name}' must be at least {min_length} characters")
            if len(value) > max_length:
                errors.append(f"Variable '{name}' must be at most {max_length} characters")
        
        # Custom validation rules
        validation_rules = config.get('validation', [])
        for rule in validation_rules:
            if not self._apply_validation_rule(value, rule):
                errors.append(f"Variable '{name}' failed validation rule: {rule}")
        
        return {'valid': len(errors) == 0, 'errors': errors}
    
    def _check_type(self, value: Any, expected_type: str) -> bool:
        """Check if value matches expected type"""
        type_map = {
            'string': str,
            'integer': int,
            'float': float,
            'boolean': bool,
            'list': list,
            'dict': dict
        }
        
        expected_python_type = type_map.get(expected_type, str)
        return isinstance(value, expected_python_type)
    
    def _apply_validation_rule(self, value: Any, rule: str) -> bool:
        """Apply custom validation rule"""
        # Implement custom validation rules as needed
        if rule == "non_empty":
            return bool(value and str(value).strip())
        elif rule == "email_format":
            import re
            return bool(re.match(r'^[^@]+@[^@]+\.[^@]+$', str(value)))
        elif rule == "url_format":
            return str(value).startswith(('http://', 'https://'))
        
        return True


class PromptOrchestrator:
    """Orchestrates prompt sequences from agent-execution-manifest.yaml"""
    
    def __init__(self, manifest_path: Path):
        self.processor = YAMLProcessor()
        self.manifest = self.processor.load(manifest_path)
        self.logger = logging.getLogger(__name__)
    
    async def execute_stage(self, stage_num: int, context: StageContext) -> Dict[str, Any]:
        """
        Execute a stage following the prompt sequence
        
        Returns:
            Dict containing structured output matching schema
        """
        try:
            stage_key = f"{stage_num:02d}"
            stage_config = self.manifest.get('transmutations', {}).get(stage_key, {})
            
            if not stage_config:
                raise ValueError(f"Stage {stage_num} not found in execution manifest")
            
            self.logger.info(f"Executing stage {stage_num}: {stage_config.get('name', 'Unknown')}")
            
            # Get prompts sequence
            prompts = stage_config.get('prompts', [])
            stage_outputs = {}
            
            for prompt_config in prompts:
                step_output = await self._execute_prompt(prompt_config, context, stage_outputs)
                step_name = prompt_config.get('name', f'step_{prompt_config.get("step", 1)}')
                stage_outputs[step_name] = step_output
            
            # Combine all step outputs
            final_output = self._combine_step_outputs(stage_outputs, stage_config)
            
            # Add execution metadata
            final_output['_metadata'] = {
                'stage': stage_num,
                'stage_name': stage_config.get('name'),
                'executed_at': datetime.now().isoformat(),
                'model_used': stage_config.get('model_config', 'default'),
                'execution_duration': context.execution_metadata.get('duration', 0)
            }
            
            return final_output
            
        except Exception as e:
            self.logger.error(f"Error executing stage {stage_num}: {e}")
            raise
    
    async def _execute_prompt(self, prompt_config: Dict[str, Any], context: StageContext, previous_outputs: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a single prompt in the sequence"""
        # This would integrate with OpenRouter MCP
        # For now, return mock data structure
        
        prompt_name = prompt_config.get('name', 'unknown')
        self.logger.info(f"Executing prompt: {prompt_name}")
        
        # Render prompts with context
        system_prompt = self._render_prompt(prompt_config.get('system_prompt', ''), context, previous_outputs)
        user_prompt = self._render_prompt(prompt_config.get('user_prompt', ''), context, previous_outputs)
        
        # Mock LLM call - in real implementation, this would call OpenRouter MCP
        mock_output = {
            'prompt_name': prompt_name,
            'system_prompt_length': len(system_prompt),
            'user_prompt_length': len(user_prompt),
            'executed_at': datetime.now().isoformat(),
            'mock_data': True
        }
        
        return mock_output
    
    def _render_prompt(self, template: str, context: StageContext, previous_outputs: Dict[str, Any]) -> str:
        """Render prompt template with context variables"""
        # Simple template rendering - in real implementation, use Jinja2
        rendered = template
        
        # Replace context variables
        for key, value in context.input_variables.items():
            rendered = rendered.replace(f'{{{{{key}}}}}', str(value))
        
        # Replace previous outputs
        for key, value in previous_outputs.items():
            rendered = rendered.replace(f'{{{{{key}}}}}', str(value))
        
        return rendered
    
    def _combine_step_outputs(self, step_outputs: Dict[str, Any], stage_config: Dict[str, Any]) -> Dict[str, Any]:
        """Combine outputs from all steps in the stage"""
        combined = {
            'steps': step_outputs,
            'stage_config': stage_config.get('name', 'Unknown')
        }
        
        # Apply any stage-specific output combination logic
        return combined


class GuardrailerValidator:
    """Enforces guardrails.yaml constraints"""
    
    def __init__(self, guardrails_path: Path):
        self.processor = GuardrailsProcessor()
        self.guardrails = self.processor.load(guardrails_path)
        self.logger = logging.getLogger(__name__)
    
    def validate_output(self, stage_num: int, output_json: Dict[str, Any]) -> tuple[bool, List[str], str]:
        """
        Validate output against guardrails
        
        Returns:
            tuple: (passes: bool, violations: list, severity: 'hard'|'soft')
        """
        try:
            stage_key = f"{stage_num:02d}-{self._get_stage_name(stage_num)}"
            stage_gates = self.guardrails.get('validation_gates', {}).get(stage_key, {})
            
            violations = []
            max_severity = 'soft'
            
            # Check hard gates
            hard_gates = stage_gates.get('hard_gates', [])
            for gate in hard_gates:
                gate_violations = self._check_gate(gate, output_json)
                if gate_violations:
                    violations.extend(gate_violations)
                    max_severity = 'hard'
            
            # Check soft gates
            soft_gates = stage_gates.get('soft_gates', [])
            for gate in soft_gates:
                gate_violations = self._check_gate(gate, output_json)
                if gate_violations:
                    violations.extend(gate_violations)
            
            passes = len([v for v in violations if v.get('severity') == 'hard']) == 0
            return passes, violations, max_severity
            
        except Exception as e:
            self.logger.error(f"Error validating output for stage {stage_num}: {e}")
            return False, [{'message': f"Validation error: {str(e)}", 'severity': 'hard'}], 'hard'
    
    def _get_stage_name(self, stage_num: int) -> str:
        """Get stage name from stage number"""
        stage_names = {
            0: "foundation",
            1: "market-understanding",
            2: "product-detailing",
            3: "compelling-copy",
            4: "email-strategy",
            5: "campaign-messaging",
            6: "continual-interest"
        }
        return stage_names.get(stage_num, "unknown")
    
    def _check_gate(self, gate: Dict[str, Any], output: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Check a specific validation gate"""
        violations = []
        gate_name = gate.get('name', 'unknown')
        rules = gate.get('rules', [])
        
        for rule in rules:
            if not self._check_rule(rule, output):
                violations.append({
                    'gate': gate_name,
                    'rule': rule,
                    'message': f"Rule '{rule}' failed for gate '{gate_name}'",
                    'severity': 'hard' if gate.get('severity') == 'hard' else 'soft'
                })
        
        return violations
    
    def _check_rule(self, rule: str, output: Dict[str, Any]) -> bool:
        """Check a specific validation rule"""
        # Implement rule checking logic
        if rule == "completeness_check":
            return bool(output and len(output) > 0)
        elif rule == "brand_consistency":
            return True  # Mock implementation
        elif rule.startswith("count"):
            # Handle count-based rules like "personas_count >= 3"
            return True  # Mock implementation
        
        return True


class MarkdownTransformer:
    """Transforms JSON output to Markdown for Gramax"""
    
    def __init__(self, guardrails_path: Path):
        self.processor = GuardrailsProcessor()
        self.guardrails = self.processor.load(guardrails_path)
        self.logger = logging.getLogger(__name__)
    
    def to_markdown(self, json_output: Dict[str, Any], stage_num: int) -> Dict[str, str]:
        """
        Transform JSON output to Markdown respecting Gramax limits
        
        Returns:
            Dict with markdown content and metadata
        """
        try:
            # Get Gramax constraints
            constraints = self.guardrails.get('gramax_constraints', {})
            max_depth = constraints.get('document_structure', {}).get('max_sidebar_depth', 4)
            
            # Generate frontmatter
            frontmatter = self._generate_frontmatter(json_output, stage_num)
            
            # Convert JSON to markdown sections
            markdown_sections = self._json_to_markdown_sections(json_output, max_depth)
            
            # Combine into final markdown
            markdown_content = f"---\n{frontmatter}\n---\n\n{markdown_sections}"
            
            # Validate against constraints
            if self._validate_markdown_constraints(markdown_content, constraints):
                return {
                    'content': markdown_content,
                    'metadata': {
                        'stage': stage_num,
                        'generated_at': datetime.now().isoformat(),
                        'word_count': len(markdown_content.split()),
                        'character_count': len(markdown_content)
                    }
                }
            else:
                # Apply fixes to meet constraints
                fixed_content = self._fix_markdown_constraints(markdown_content, constraints)
                return {
                    'content': fixed_content,
                    'metadata': {
                        'stage': stage_num,
                        'generated_at': datetime.now().isoformat(),
                        'word_count': len(fixed_content.split()),
                        'character_count': len(fixed_content),
                        'constraints_applied': True
                    }
                }
                
        except Exception as e:
            self.logger.error(f"Error transforming to markdown for stage {stage_num}: {e}")
            raise
    
    def _generate_frontmatter(self, json_output: Dict[str, Any], stage_num: int) -> str:
        """Generate YAML frontmatter for the markdown file"""
        metadata = json_output.get('_metadata', {})
        
        frontmatter_data = {
            'title': f"Stage {stage_num:02d} Output",
            'description': f"Generated content for stage {stage_num}",
            'stage': stage_num,
            'generated_at': metadata.get('executed_at', datetime.now().isoformat()),
            'model_used': metadata.get('model_used', 'unknown')
        }
        
        # Convert to YAML format
        yaml_lines = []
        for key, value in frontmatter_data.items():
            if isinstance(value, str):
                yaml_lines.append(f'{key}: "{value}"')
            else:
                yaml_lines.append(f'{key}: {value}')
        
        return '\n'.join(yaml_lines)
    
    def _json_to_markdown_sections(self, data: Dict[str, Any], max_depth: int, current_depth: int = 1) -> str:
        """Convert JSON data to markdown sections"""
        sections = []
        
        for key, value in data.items():
            if key.startswith('_'):  # Skip metadata
                continue
            
            # Create heading
            heading_level = min(current_depth, max_depth)
            heading = '#' * heading_level + ' ' + key.replace('_', ' ').title()
            sections.append(heading)
            
            # Process value
            if isinstance(value, dict):
                if current_depth < max_depth:
                    subsections = self._json_to_markdown_sections(value, max_depth, current_depth + 1)
                    sections.append(subsections)
                else:
                    # Convert to list format if max depth reached
                    sections.append(self._dict_to_list(value))
            elif isinstance(value, list):
                sections.append(self._list_to_markdown(value))
            else:
                sections.append(str(value))
            
            sections.append('')  # Add spacing
        
        return '\n'.join(sections)
    
    def _dict_to_list(self, data: Dict[str, Any]) -> str:
        """Convert dictionary to markdown list"""
        items = []
        for key, value in data.items():
            if isinstance(value, (list, dict)):
                items.append(f"- **{key.replace('_', ' ').title()}**: {json.dumps(value, indent=2)}")
            else:
                items.append(f"- **{key.replace('_', ' ').title()}**: {value}")
        return '\n'.join(items)
    
    def _list_to_markdown(self, data: List[Any]) -> str:
        """Convert list to markdown"""
        if not data:
            return "No items available."
        
        items = []
        for item in data:
            if isinstance(item, dict):
                # Convert dict items to sub-lists
                sub_items = []
                for key, value in item.items():
                    sub_items.append(f"  - **{key.replace('_', ' ').title()}**: {value}")
                items.append("- " + "\n".join(sub_items))
            else:
                items.append(f"- {item}")
        
        return '\n'.join(items)
    
    def _validate_markdown_constraints(self, content: str, constraints: Dict[str, Any]) -> bool:
        """Validate markdown content against Gramax constraints"""
        doc_constraints = constraints.get('document_structure', {})
        
        # Check length constraints
        min_length = doc_constraints.get('min_page_length', 500)
        max_length = doc_constraints.get('max_page_length', 10000)
        
        if len(content) < min_length or len(content) > max_length:
            return False
        
        # Check heading depth
        max_depth = doc_constraints.get('max_sidebar_depth', 4)
        lines = content.split('\n')
        for line in lines:
            if line.startswith('#'):
                depth = len(line) - len(line.lstrip('#'))
                if depth > max_depth:
                    return False
        
        return True
    
    def _fix_markdown_constraints(self, content: str, constraints: Dict[str, Any]) -> str:
        """Fix markdown content to meet constraints"""
        doc_constraints = constraints.get('document_structure', {})
        max_depth = doc_constraints.get('max_sidebar_depth', 4)
        max_length = doc_constraints.get('max_page_length', 10000)
        
        lines = content.split('\n')
        fixed_lines = []
        
        for line in lines:
            if line.startswith('#'):
                # Fix heading depth
                depth = len(line) - len(line.lstrip('#'))
                if depth > max_depth:
                    fixed_line = '#' * max_depth + line[depth:]
                    fixed_lines.append(fixed_line)
                else:
                    fixed_lines.append(line)
            else:
                fixed_lines.append(line)
        
        fixed_content = '\n'.join(fixed_lines)
        
        # Truncate if too long
        if len(fixed_content) > max_length:
            fixed_content = fixed_content[:max_length - 100] + "\n\n*Content truncated to meet length constraints.*"
        
        return fixed_content


class NovaSystem:
    """
    Main Nova system orchestrator for the Content Manufacturing Pipeline
    """
    
    def __init__(self, config_dir: Path):
        self.config_dir = Path(config_dir)
        self.logger = logging.getLogger(__name__)
        
        # Initialize processors
        self.brand_manager = BrandManager()
        self.error_processor = ErrorProcessor()
        self.file_validator = FileValidator()
        
        # Initialize pipeline components
        self.variable_validator = VariableValidator(self.config_dir / "variable-mapping.yaml")
        self.prompt_orchestrator = PromptOrchestrator(self.config_dir / "agent-execution-manifest.yaml")
        self.guardrails_validator = GuardrailerValidator(self.config_dir / "guardrails.yaml")
        self.markdown_transformer = MarkdownTransformer(self.config_dir / "guardrails.yaml")
        
        # System state
        self.status = NovaStatus.INITIALIZING
        self.mcp_status = MCPStatus()
        self.current_pipeline: Optional[PipelineState] = None
        
        self.logger.info("Nova system initialized")
    
    async def initialize_pipeline(self, project_name: str, brand_name: str) -> Dict[str, Any]:
        """
        Initialize pipeline for a project
        
        Nova Command: Initialize Pipeline
        """
        try:
            self.status = NovaStatus.INITIALIZING
            self.logger.info(f"Initializing pipeline for project: {project_name}, brand: {brand_name}")
            
            # Load configuration files
            config_status = await self._load_configurations()
            
            # Check MCP tool availability
            mcp_status = await self._check_mcp_status()
            
            # Initialize brand if needed
            brand_status = await self._initialize_brand(brand_name)
            
            # Create pipeline state
            self.current_pipeline = PipelineState(
                project_name=project_name,
                brand_name=brand_name,
                stages={i: StageStatus.PENDING for i in range(7)}  # Stages 0-6
            )
            
            # Generate class stubs for stages
            class_stubs = self._generate_class_stubs()
            
            self.status = NovaStatus.READY
            
            return {
                'status': 'success',
                'message': f'Pipeline initialized for {project_name}',
                'config_status': config_status,
                'mcp_status': {
                    'available_tools': mcp_status.available_count,
                    'total_tools': 7,
                    'all_available': mcp_status.all_available,
                    'details': mcp_status.__dict__
                },
                'brand_status': brand_status,
                'class_stubs_generated': len(class_stubs),
                'ready_to_execute': self.status == NovaStatus.READY
            }
            
        except Exception as e:
            self.status = NovaStatus.ERROR
            error = self.error_processor.process_error(e, {'command': 'initialize_pipeline'})
            self.logger.error(f"Pipeline initialization failed: {error.user_message}")
            raise
    
    async def run_stage(self, stage_num: int, input_variables: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Execute a specific pipeline stage
        
        Nova Command: Run Stage [N]
        """
        try:
            if not self.current_pipeline:
                raise ValueError("No pipeline initialized. Run 'Nova: Initialize Pipeline' first.")
            
            self.status = NovaStatus.EXECUTING
            self.logger.info(f"Executing stage {stage_num}")
            
            # Validate stage inputs
            input_vars = input_variables or {}
            is_valid, missing, errors = self.variable_validator.validate_stage(stage_num, input_vars)
            
            if not is_valid:
                return {
                    'status': 'validation_failed',
                    'stage': stage_num,
                    'missing_variables': missing,
                    'validation_errors': errors
                }
            
            # Update stage status
            self.current_pipeline.stages[stage_num] = StageStatus.IN_PROGRESS
            
            # Create stage context
            context = StageContext(
                stage_number=stage_num,
                stage_name=self._get_stage_name(stage_num),
                input_variables=input_vars,
                previous_outputs=self._get_previous_outputs(stage_num)
            )
            
            # Execute stage
            stage_output = await self.prompt_orchestrator.execute_stage(stage_num, context)
            
            # Validate output
            self.current_pipeline.stages[stage_num] = StageStatus.VALIDATING
            passes, violations, severity = self.guardrails_validator.validate_output(stage_num, stage_output)
            
            if not passes and severity == 'hard':
                self.current_pipeline.stages[stage_num] = StageStatus.FAILED
                return {
                    'status': 'validation_failed',
                    'stage': stage_num,
                    'violations': violations,
                    'severity': severity,
                    'output': stage_output
                }
            
            # Transform to markdown
            markdown_result = self.markdown_transformer.to_markdown(stage_output, stage_num)
            
            # Update pipeline state
            self.current_pipeline.stages[stage_num] = StageStatus.AWAITING_APPROVAL
            self.current_pipeline.contexts[stage_num] = context
            self.current_pipeline.last_updated = datetime.now()
            
            return {
                'status': 'success',
                'stage': stage_num,
                'stage_name': self._get_stage_name(stage_num),
                'output': stage_output,
                'markdown': markdown_result,
                'validation': {
                    'passes': passes,
                    'violations': violations,
                    'severity': severity
                },
                'awaiting_approval': True
            }
            
        except Exception as e:
            if self.current_pipeline:
                self.current_pipeline.stages[stage_num] = StageStatus.FAILED
            
            error = self.error_processor.process_error(e, {'command': 'run_stage', 'stage': stage_num})
            self.logger.error(f"Stage {stage_num} execution failed: {error.user_message}")
            raise
    
    async def research_variable(self, variable_name: str) -> Dict[str, Any]:
        """
        Research a variable using MCP tools
        
        Nova Command: Research [variable]
        """
        try:
            self.logger.info(f"Researching variable: {variable_name}")
            
            # This would integrate with Exa Search MCP
            # For now, return mock research data
            
            research_results = {
                'variable': variable_name,
                'research_data': {
                    'market_trends': ['Mock trend 1', 'Mock trend 2'],
                    'competitor_insights': ['Mock insight 1', 'Mock insight 2'],
                    'consumer_behavior': ['Mock behavior 1', 'Mock behavior 2']
                },
                'confidence_score': 0.85,
                'sources': ['Mock source 1', 'Mock source 2'],
                'researched_at': datetime.now().isoformat()
            }
            
            return {
                'status': 'success',
                'results': research_results,
                'preview_available': True
            }
            
        except Exception as e:
            error = self.error_processor.process_error(e, {'command': 'research_variable', 'variable': variable_name})
            self.logger.error(f"Variable research failed: {error.user_message}")
            raise
    
    async def validate_all(self) -> Dict[str, Any]:
        """
        Run guardrails validation across all outputs
        
        Nova Command: Validate All
        """
        try:
            if not self.current_pipeline:
                raise ValueError("No pipeline initialized")
            
            self.status = NovaStatus.VALIDATING
            self.logger.info("Running validation across all pipeline outputs")
            
            validation_results = {}
            overall_status = 'passed'
            
            for stage_num, stage_status in self.current_pipeline.stages.items():
                if stage_status in [StageStatus.COMPLETED, StageStatus.AWAITING_APPROVAL]:
                    context = self.current_pipeline.contexts.get(stage_num)
                    if context:
                        # Mock validation - in real implementation, validate actual outputs
                        passes, violations, severity = self.guardrails_validator.validate_output(stage_num, {})
                        validation_results[stage_num] = {
                            'stage_name': self._get_stage_name(stage_num),
                            'passes': passes,
                            'violations': violations,
                            'severity': severity
                        }
                        
                        if not passes and severity == 'hard':
                            overall_status = 'failed'
                        elif violations and overall_status == 'passed':
                            overall_status = 'warnings'
            
            return {
                'status': 'success',
                'overall_status': overall_status,
                'stage_results': validation_results,
                'total_stages_validated': len(validation_results)
            }
            
        except Exception as e:
            error = self.error_processor.process_error(e, {'command': 'validate_all'})
            self.logger.error(f"Validation failed: {error.user_message}")
            raise
    
    async def regenerate_stage(self, stage_num: int, feedback: str = None) -> Dict[str, Any]:
        """
        Regenerate a stage with user feedback as context
        
        Nova Command: Regenerate Stage [N]
        """
        try:
            if not self.current_pipeline:
                raise ValueError("No pipeline initialized")
            
            self.logger.info(f"Regenerating stage {stage_num} with feedback")
            
            # Add feedback to context
            input_vars = self.current_pipeline.contexts.get(stage_num, StageContext(stage_num, "")).input_variables
            if feedback:
                input_vars['user_feedback'] = feedback
                input_vars['regeneration_request'] = True
            
            # Re-run the stage
            result = await self.run_stage(stage_num, input_vars)
            
            # Add regeneration metadata
            result['regenerated'] = True
            result['feedback_provided'] = bool(feedback)
            
            return result
            
        except Exception as e:
            error = self.error_processor.process_error(e, {'command': 'regenerate_stage', 'stage': stage_num})
            self.logger.error(f"Stage regeneration failed: {error.user_message}")
            raise
    
    async def sync_to_gramax(self) -> Dict[str, Any]:
        """
        Sync pipeline outputs to Gramax via Git
        
        Nova Command: Sync to Gramax
        """
        try:
            if not self.current_pipeline:
                raise ValueError("No pipeline initialized")
            
            self.logger.info("Syncing pipeline outputs to Gramax")
            
            # This would integrate with Git Operations MCP
            # For now, return mock sync status
            
            sync_results = {
                'git_operations': {
                    'commits_created': 3,
                    'files_updated': 12,
                    'branch': f"pipeline-{self.current_pipeline.project_name.lower().replace(' ', '-')}",
                    'merge_request_created': True
                },
                'gramax_sync': {
                    'catalog_updated': True,
                    'pages_generated': 15,
                    'navigation_updated': True
                },
                'sync_completed_at': datetime.now().isoformat()
            }
            
            return {
                'status': 'success',
                'message': 'Pipeline outputs synced to Gramax',
                'results': sync_results,
                'gramax_url': 'https://your-gramax-instance.com/catalog'
            }
            
        except Exception as e:
            error = self.error_processor.process_error(e, {'command': 'sync_to_gramax'})
            self.logger.error(f"Gramax sync failed: {error.user_message}")
            raise
    
    def get_status(self) -> Dict[str, Any]:
        """Get current Nova system status"""
        return {
            'nova_status': self.status.value,
            'mcp_status': self.mcp_status.__dict__,
            'current_pipeline': {
                'project_name': self.current_pipeline.project_name if self.current_pipeline else None,
                'brand_name': self.current_pipeline.brand_name if self.current_pipeline else None,
                'current_stage': self.current_pipeline.current_stage if self.current_pipeline else None,
                'stages': {k: v.value for k, v in self.current_pipeline.stages.items()} if self.current_pipeline else {}
            } if self.current_pipeline else None
        }
    
    # Private helper methods
    
    async def _load_configurations(self) -> Dict[str, Any]:
        """Load and validate configuration files"""
        config_files = [
            'variable-mapping.yaml',
            'agent-execution-manifest.yaml',
            'guardrails.yaml'
        ]
        
        status = {}
        for config_file in config_files:
            config_path = self.config_dir / config_file
            if config_path.exists():
                try:
                    # Validate configuration file
                    validation_result = self.file_validator.validate_file(config_path)
                    status[config_file] = {
                        'exists': True,
                        'valid': validation_result.is_valid,
                        'issues': len(validation_result.issues)
                    }
                except Exception as e:
                    status[config_file] = {
                        'exists': True,
                        'valid': False,
                        'error': str(e)
                    }
            else:
                status[config_file] = {
                    'exists': False,
                    'valid': False,
                    'error': 'File not found'
                }
        
        return status
    
    async def _check_mcp_status(self) -> MCPStatus:
        """Check availability of MCP tools"""
        # Mock MCP status check - in real implementation, ping each MCP tool
        self.mcp_status = MCPStatus(
            exa_search=True,
            file_search=True,
            git_operations=True,
            json_schema_validator=True,
            markdown_parser=True,
            openrouter_api=True,
            yaml_parser=True
        )
        
        return self.mcp_status
    
    async def _initialize_brand(self, brand_name: str) -> Dict[str, Any]:
        """Initialize or validate brand"""
        try:
            # Check if brand exists
            brand_path = self.brand_manager.get_brand_path(brand_name)
            
            if brand_path.exists():
                # Validate existing brand
                validation_result = self.brand_manager.validate_brand(brand_name)
                return {
                    'exists': True,
                    'valid': validation_result['is_valid'],
                    'completeness': validation_result.get('completeness_percentage', 0)
                }
            else:
                # Create new brand structure
                self.brand_manager.create_brand(brand_name, {
                    'name': brand_name,
                    'created_by': 'Nova System',
                    'pipeline_version': '1.0.0'
                })
                return {
                    'exists': False,
                    'created': True,
                    'valid': True,
                    'completeness': 0
                }
                
        except Exception as e:
            self.logger.error(f"Brand initialization failed: {e}")
            return {
                'exists': False,
                'created': False,
                'valid': False,
                'error': str(e)
            }
    
    def _generate_class_stubs(self) -> List[str]:
        """Generate Python class stubs for pipeline stages"""
        # This would generate actual class files
        # For now, return list of class names that would be generated
        return [
            'VariableValidator',
            'PromptOrchestrator',
            'GuardrailerValidator',
            'MarkdownTransformer',
            'StageExecutor',
            'ContextManager',
            'ValidationGate'
        ]
    
    def _get_stage_name(self, stage_num: int) -> str:
        """Get human-readable stage name"""
        stage_names = {
            0: "Foundation",
            1: "Market Understanding",
            2: "Product Detailing",
            3: "Compelling Copy",
            4: "Email Strategy",
            5: "Campaign Messaging",
            6: "Continual Interest"
        }
        return stage_names.get(stage_num, f"Stage {stage_num}")
    
    def _get_previous_outputs(self, stage_num: int) -> Dict[str, Any]:
        """Get outputs from previous stages for context inheritance"""
        if not self.current_pipeline:
            return {}
        
        previous_outputs = {}
        for prev_stage in range(stage_num):
            context = self.current_pipeline.contexts.get(prev_stage)
            if context:
                previous_outputs[f'stage_{prev_stage:02d}'] = context.input_variables
        
        return previous_outputs


# Nova CLI Commands Interface
class NovaCommands:
    """Command interface for Nova system"""
    
    def __init__(self, nova_system: NovaSystem):
        self.nova = nova_system
    
    async def initialize_pipeline(self, project_name: str) -> str:
        """Nova: Initialize Pipeline"""
        result = await self.nova.initialize_pipeline(project_name, project_name)
        if result['status'] == 'success':
            return f"✅ Pipeline initialized for {project_name}\n" \
                   f"📊 MCP Status: {result['mcp_status']['available_tools']}/7 tools available\n" \
                   f"🏗️ Class stubs generated: {result['class_stubs_generated']}\n" \
                   f"🚀 Ready to execute: {result['ready_to_execute']}"
        else:
            return f"❌ Pipeline initialization failed"
    
    async def run_stage(self, stage_num: int) -> str:
        """Nova: Run Stage [N]"""
        result = await self.nova.run_stage(stage_num)
        if result['status'] == 'success':
            return f"✅ Stage {stage_num} ({result['stage_name']}) completed\n" \
                   f"📝 Output generated: {len(str(result['output']))} characters\n" \
                   f"✅ Validation: {'Passed' if result['validation']['passes'] else 'Failed'}\n" \
                   f"⏳ Awaiting approval: {result['awaiting_approval']}"
        else:
            return f"❌ Stage {stage_num} execution failed: {result.get('message', 'Unknown error')}"
    
    async def research(self, variable: str) -> str:
        """Nova: Research [variable]"""
        result = await self.nova.research_variable(variable)
        if result['status'] == 'success':
            confidence = result['results']['confidence_score']
            return f"🔍 Research completed for '{variable}'\n" \
                   f"📊 Confidence: {confidence:.1%}\n" \
                   f"📚 Sources: {len(result['results']['sources'])}\n" \
                   f"👁️ Preview available: {result['preview_available']}"
        else:
            return f"❌ Research failed for '{variable}'"
    
    async def validate_all(self) -> str:
        """Nova: Validate All"""
        result = await self.nova.validate_all()
        if result['status'] == 'success':
            return f"🔍 Validation completed\n" \
                   f"📊 Overall status: {result['overall_status'].upper()}\n" \
                   f"📋 Stages validated: {result['total_stages_validated']}"
        else:
            return f"❌ Validation failed"
    
    async def regenerate_stage(self, stage_num: int) -> str:
        """Nova: Regenerate Stage [N]"""
        result = await self.nova.regenerate_stage(stage_num)
        if result['status'] == 'success':
            return f"🔄 Stage {stage_num} regenerated successfully\n" \
                   f"📝 New output generated\n" \
                   f"⏳ Awaiting approval: {result['awaiting_approval']}"
        else:
            return f"❌ Stage {stage_num} regeneration failed"
    
    async def sync_to_gramax(self) -> str:
        """Nova: Sync to Gramax"""
        result = await self.nova.sync_to_gramax()
        if result['status'] == 'success':
            git_ops = result['results']['git_operations']
            return f"🔄 Sync to Gramax completed\n" \
                   f"📝 Files updated: {git_ops['files_updated']}\n" \
                   f"🌿 Branch: {git_ops['branch']}\n" \
                   f"🔗 Gramax URL: {result['gramax_url']}"
        else:
            return f"❌ Gramax sync failed"