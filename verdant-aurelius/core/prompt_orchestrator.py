"""
PromptOrchestrator - The Second Pillar of Sophrosyne Alchemy
Orchestrates sequences from agent-execution-manifest.yaml.
"""

from typing import Dict, List, Any, Optional, Union
from pathlib import Path
import yaml
from pydantic import BaseModel
from jinja2 import Environment, FileSystemLoader, Template
import json


class PromptStep(BaseModel):
    """Individual step in a prompt sequence."""
    name: str
    template: str
    variables: List[str] = []
    system_prompt: Optional[str] = None
    user_prompt: str
    expected_output: str = "json"
    validation_schema: Optional[Dict[str, Any]] = None
    retry_count: int = 3
    temperature: float = 0.7
    model: str = "claude-3-sonnet"


class TransmutationManifest(BaseModel):
    """Manifest for a complete transmutation stage."""
    stage_number: int
    stage_name: str
    description: str
    input_requirements: List[str] = []
    output_schema: Dict[str, Any] = {}
    prompt_sequence: List[PromptStep] = []
    context_inheritance: List[str] = []  # Previous stages to inherit context from
    feedback_gates: List[str] = []  # Points where user feedback is required


class OrchestrationResult(BaseModel):
    """Result of prompt orchestration."""
    success: bool
    stage_number: int
    outputs: Dict[str, Any] = {}
    errors: List[str] = []
    execution_log: List[str] = []
    tokens_used: int = 0
    execution_time: float = 0.0


class PromptOrchestrator:
    """
    Orchestrates sequences from agent-execution-manifest.yaml.
    
    The Second Pillar of Sophrosyne Alchemy manages the flow of prompts,
    context inheritance, and output generation across the Seven Transmutations.
    """
    
    def __init__(self, config_path: Optional[Path] = None, templates_path: Optional[Path] = None):
        """
        Initialize the PromptOrchestrator.
        
        Args:
            config_path: Path to agent-execution-manifest.yaml
            templates_path: Path to Jinja2 templates directory
        """
        self.config_path = config_path or Path("config/agent-execution-manifest.yaml")
        self.templates_path = templates_path or Path("templates")
        self.transmutation_manifests: Dict[int, TransmutationManifest] = {}
        self.jinja_env = Environment(
            loader=FileSystemLoader(str(self.templates_path)),
            trim_blocks=True,
            lstrip_blocks=True
        )
        self._load_configuration()
    
    def _load_configuration(self) -> None:
        """Load transmutation manifests from YAML configuration."""
        try:
            if not self.config_path.exists():
                raise FileNotFoundError(f"Agent execution manifest not found: {self.config_path}")
            
            with open(self.config_path, 'r') as f:
                config = yaml.safe_load(f)
            
            # Parse transmutation manifests
            for stage_config in config.get('transmutations', []):
                manifest = TransmutationManifest(**stage_config)
                self.transmutation_manifests[manifest.stage_number] = manifest
                
        except Exception as e:
            raise RuntimeError(f"Failed to load agent execution manifest: {e}")
    
    def execute_stage(self, stage_num: int, context: Dict[str, Any]) -> OrchestrationResult:
        """
        Execute a complete transmutation stage.
        
        Args:
            stage_num: The transmutation stage number (0-6)
            context: Context variables and previous stage outputs
            
        Returns:
            OrchestrationResult with execution details and outputs
        """
        import time
        start_time = time.time()
        
        result = OrchestrationResult(
            success=True,
            stage_number=stage_num,
            execution_log=[f"Starting transmutation stage {stage_num}"]
        )
        
        if stage_num not in self.transmutation_manifests:
            result.success = False
            result.errors.append(f"No manifest found for stage {stage_num}")
            return result
        
        manifest = self.transmutation_manifests[stage_num]
        
        try:
            # Inherit context from previous stages
            enriched_context = self._inherit_context(manifest, context)
            result.execution_log.append(f"Context inherited from stages: {manifest.context_inheritance}")
            
            # Execute prompt sequence
            for step_idx, step in enumerate(manifest.prompt_sequence):
                step_result = self._execute_prompt_step(step, enriched_context)
                
                if not step_result['success']:
                    result.success = False
                    result.errors.extend(step_result['errors'])
                    result.execution_log.append(f"Step {step_idx + 1} ({step.name}) failed")
                    break
                
                # Add step output to context for next steps
                enriched_context[f"step_{step_idx + 1}_output"] = step_result['output']
                result.outputs[step.name] = step_result['output']
                result.tokens_used += step_result.get('tokens_used', 0)
                result.execution_log.append(f"Step {step_idx + 1} ({step.name}) completed")
            
            # Validate final output against schema
            if result.success and manifest.output_schema:
                validation_result = self._validate_output_schema(result.outputs, manifest.output_schema)
                if not validation_result['valid']:
                    result.success = False
                    result.errors.extend(validation_result['errors'])
                    result.execution_log.append("Output schema validation failed")
            
        except Exception as e:
            result.success = False
            result.errors.append(f"Execution error: {str(e)}")
            result.execution_log.append(f"Fatal error during execution: {str(e)}")
        
        result.execution_time = time.time() - start_time
        result.execution_log.append(f"Stage {stage_num} completed in {result.execution_time:.2f}s")
        
        return result
    
    def _inherit_context(self, manifest: TransmutationManifest, base_context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Inherit context from previous transmutation stages.
        
        Args:
            manifest: Current stage manifest
            base_context: Base context variables
            
        Returns:
            Enriched context with inherited data
        """
        enriched_context = base_context.copy()
        
        # Load outputs from previous stages
        for prev_stage in manifest.context_inheritance:
            try:
                # This would typically load from output files
                # For now, we'll implement a placeholder
                prev_stage_num = int(prev_stage.split('-')[0])
                output_file = Path(f"output/json/stage_{prev_stage_num:02d}_output.json")
                
                if output_file.exists():
                    with open(output_file, 'r') as f:
                        prev_output = json.load(f)
                    enriched_context[f"stage_{prev_stage_num}_output"] = prev_output
                    
            except Exception as e:
                # Log warning but continue
                print(f"Warning: Could not load context from {prev_stage}: {e}")
        
        return enriched_context
    
    def _execute_prompt_step(self, step: PromptStep, context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute a single prompt step.
        
        Args:
            step: PromptStep configuration
            context: Context variables for template rendering
            
        Returns:
            Dictionary with execution result
        """
        try:
            # Render prompt templates
            system_prompt = self._render_template(step.system_prompt, context) if step.system_prompt else None
            user_prompt = self._render_template(step.user_prompt, context)
            
            # Prepare API call (this would integrate with OpenRouter MCP)
            api_request = {
                'model': step.model,
                'temperature': step.temperature,
                'messages': []
            }
            
            if system_prompt:
                api_request['messages'].append({
                    'role': 'system',
                    'content': system_prompt
                })
            
            api_request['messages'].append({
                'role': 'user', 
                'content': user_prompt
            })
            
            # Execute API call (placeholder - would use OpenRouter MCP)
            response = self._call_llm_api(api_request, step.retry_count)
            
            # Parse response based on expected output format
            if step.expected_output == "json":
                try:
                    output = json.loads(response['content'])
                except json.JSONDecodeError:
                    # Try to extract JSON from response
                    output = self._extract_json_from_response(response['content'])
            else:
                output = response['content']
            
            # Validate against schema if provided
            if step.validation_schema:
                validation_result = self._validate_step_output(output, step.validation_schema)
                if not validation_result['valid']:
                    return {
                        'success': False,
                        'errors': validation_result['errors'],
                        'output': None
                    }
            
            return {
                'success': True,
                'output': output,
                'tokens_used': response.get('tokens_used', 0),
                'errors': []
            }
            
        except Exception as e:
            return {
                'success': False,
                'errors': [f"Step execution failed: {str(e)}"],
                'output': None
            }
    
    def _render_template(self, template_content: str, context: Dict[str, Any]) -> str:
        """
        Render a Jinja2 template with context variables.
        
        Args:
            template_content: Template string or file reference
            context: Variables for template rendering
            
        Returns:
            Rendered template string
        """
        try:
            # Check if it's a file reference or inline template
            if template_content.endswith('.j2') or template_content.endswith('.jinja2'):
                template = self.jinja_env.get_template(template_content)
            else:
                template = Template(template_content)
            
            return template.render(**context)
            
        except Exception as e:
            raise RuntimeError(f"Template rendering failed: {e}")
    
    def _call_llm_api(self, request: Dict[str, Any], retry_count: int) -> Dict[str, Any]:
        """
        Call LLM API with retry logic.
        
        Args:
            request: API request parameters
            retry_count: Number of retries on failure
            
        Returns:
            API response
        """
        # Placeholder implementation - would integrate with OpenRouter MCP
        # For now, return a mock response
        return {
            'content': '{"status": "mock_response", "message": "This would be the actual LLM response"}',
            'tokens_used': 100
        }
    
    def _extract_json_from_response(self, response: str) -> Dict[str, Any]:
        """Extract JSON from LLM response that may contain additional text."""
        import re
        
        # Try to find JSON blocks in the response
        json_pattern = r'```json\s*(.*?)\s*```'
        matches = re.findall(json_pattern, response, re.DOTALL)
        
        if matches:
            try:
                return json.loads(matches[0])
            except json.JSONDecodeError:
                pass
        
        # Try to find JSON objects directly
        json_pattern = r'\{.*\}'
        matches = re.findall(json_pattern, response, re.DOTALL)
        
        for match in matches:
            try:
                return json.loads(match)
            except json.JSONDecodeError:
                continue
        
        # If no JSON found, return the response as-is
        return {"raw_response": response}
    
    def _validate_step_output(self, output: Any, schema: Dict[str, Any]) -> Dict[str, Any]:
        """Validate step output against JSON schema."""
        try:
            from jsonschema import validate, ValidationError
            validate(instance=output, schema=schema)
            return {'valid': True, 'errors': []}
        except ValidationError as e:
            return {'valid': False, 'errors': [str(e)]}
        except Exception as e:
            return {'valid': False, 'errors': [f"Schema validation error: {str(e)}"]}
    
    def _validate_output_schema(self, outputs: Dict[str, Any], schema: Dict[str, Any]) -> Dict[str, Any]:
        """Validate final stage output against schema."""
        return self._validate_step_output(outputs, schema)
    
    def get_stage_manifest(self, stage_num: int) -> Optional[TransmutationManifest]:
        """Get manifest for a specific stage."""
        return self.transmutation_manifests.get(stage_num)
    
    def list_available_stages(self) -> List[int]:
        """Get list of available transmutation stages."""
        return sorted(self.transmutation_manifests.keys())
    
    def get_stage_requirements(self, stage_num: int) -> List[str]:
        """Get input requirements for a specific stage."""
        manifest = self.transmutation_manifests.get(stage_num)
        return manifest.input_requirements if manifest else []