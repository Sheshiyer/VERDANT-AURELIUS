"""
Template Manager for Verdant Aurelius Jinja2 Templates

This module provides centralized management for all Jinja2 templates used in the
Seven Transmutations pipeline, with variable injection and validation.
"""

import os
import json
from pathlib import Path
from typing import Dict, Any, List, Optional, Union
from datetime import datetime
from enum import Enum
from jinja2 import Environment, FileSystemLoader, Template, TemplateError
from pydantic import BaseModel, Field, validator
import yaml


class TemplateType(str, Enum):
    """Template types for the Seven Transmutations"""
    SYSTEM = "system"
    SEQUENCE = "sequence"
    VALIDATION = "validation"
    OUTPUT = "output"


class StageTemplate(BaseModel):
    """Template configuration for a specific stage"""
    stage_number: int = Field(..., ge=0, le=6)
    stage_name: str
    system_template: str
    sequence_template: str
    required_variables: List[str]
    optional_variables: List[str] = []
    dependencies: List[str] = []
    validation_rules: Dict[str, Any] = {}


class TemplateContext(BaseModel):
    """Context data for template rendering"""
    stage_number: int
    user_inputs: Dict[str, Any]
    foundation_data: Optional[Dict[str, Any]] = None
    market_data: Optional[Dict[str, Any]] = None
    product_data: Optional[Dict[str, Any]] = None
    copy_data: Optional[Dict[str, Any]] = None
    email_data: Optional[Dict[str, Any]] = None
    campaign_data: Optional[Dict[str, Any]] = None
    metadata: Dict[str, Any] = {}


class TemplateValidationResult(BaseModel):
    """Result of template validation"""
    is_valid: bool
    missing_variables: List[str] = []
    invalid_variables: List[str] = []
    errors: List[str] = []
    warnings: List[str] = []


class RenderedTemplate(BaseModel):
    """Rendered template with metadata"""
    template_type: TemplateType
    stage_number: int
    content: str
    variables_used: List[str]
    render_timestamp: str
    context_hash: str


class TemplateManager:
    """
    Manages Jinja2 templates for the Seven Transmutations pipeline
    
    Provides template loading, variable injection, validation, and rendering
    for all stages of the content manufacturing process.
    """
    
    def __init__(self, templates_dir: Optional[Path] = None):
        """Initialize template manager"""
        if templates_dir is None:
            templates_dir = Path(__file__).parent
        
        self.templates_dir = Path(templates_dir)
        self.jinja2_dir = self.templates_dir / "jinja2"
        
        # Initialize Jinja2 environment
        self.env = Environment(
            loader=FileSystemLoader(str(self.jinja2_dir)),
            trim_blocks=True,
            lstrip_blocks=True,
            keep_trailing_newline=True
        )
        
        # Add custom filters
        self.env.filters['tojson'] = json.dumps
        self.env.filters['toyaml'] = yaml.dump
        
        # Load stage configurations
        self.stage_configs = self._load_stage_configurations()
    
    def _load_stage_configurations(self) -> Dict[int, StageTemplate]:
        """Load stage template configurations"""
        configs = {}
        
        # Define the Seven Transmutations stages
        stage_definitions = [
            {
                "stage_number": 0,
                "stage_name": "foundation",
                "system_template": "00_foundation_system.xml",
                "sequence_template": "00_foundation_sequence.xml",
                "required_variables": [
                    "product_name", "product_category", "product_description",
                    "target_demographic", "main_challenge", "funding_goal",
                    "campaign_duration", "launch_timeline", "team_size",
                    "manufacturing_status"
                ],
                "optional_variables": [
                    "previous_campaigns", "special_requirements", "min_budget",
                    "max_budget", "brand_voice"
                ]
            },
            {
                "stage_number": 1,
                "stage_name": "market_understanding",
                "system_template": "01_market_understanding_system.xml",
                "sequence_template": "01_market_understanding_sequence.xml",
                "required_variables": [
                    "product_name", "target_demographic", "main_challenge"
                ],
                "dependencies": ["foundation_data"]
            },
            {
                "stage_number": 2,
                "stage_name": "product_detailing",
                "system_template": "02_product_detailing_system.xml",
                "sequence_template": "02_product_detailing_sequence.xml",
                "required_variables": ["product_name"],
                "dependencies": ["foundation_data", "market_data"]
            },
            {
                "stage_number": 3,
                "stage_name": "compelling_copy",
                "system_template": "03_compelling_copy_system.xml",
                "sequence_template": "03_compelling_copy_sequence.xml",
                "required_variables": ["product_name"],
                "dependencies": ["foundation_data", "market_data", "product_data"]
            },
            {
                "stage_number": 4,
                "stage_name": "email_strategy",
                "system_template": "04_email_strategy_system.xml",
                "sequence_template": "04_email_strategy_sequence.xml",
                "required_variables": ["product_name"],
                "dependencies": ["foundation_data", "market_data", "product_data", "copy_data"]
            },
            {
                "stage_number": 5,
                "stage_name": "campaign_messaging",
                "system_template": "05_campaign_messaging_system.xml",
                "sequence_template": "05_campaign_messaging_sequence.xml",
                "required_variables": ["product_name"],
                "dependencies": ["foundation_data", "market_data", "product_data", "copy_data", "email_data"]
            },
            {
                "stage_number": 6,
                "stage_name": "continual_interest",
                "system_template": "06_continual_interest_system.xml",
                "sequence_template": "06_continual_interest_sequence.xml",
                "required_variables": ["product_name"],
                "dependencies": ["foundation_data", "market_data", "product_data", "copy_data", "email_data", "campaign_data"]
            }
        ]
        
        for stage_def in stage_definitions:
            configs[stage_def["stage_number"]] = StageTemplate(**stage_def)
        
        return configs
    
    def validate_template_context(self, stage_number: int, context: TemplateContext) -> TemplateValidationResult:
        """Validate template context for a specific stage"""
        if stage_number not in self.stage_configs:
            return TemplateValidationResult(
                is_valid=False,
                errors=[f"Invalid stage number: {stage_number}"]
            )
        
        stage_config = self.stage_configs[stage_number]
        missing_variables = []
        invalid_variables = []
        errors = []
        warnings = []
        
        # Check required variables
        for var in stage_config.required_variables:
            if var not in context.user_inputs:
                missing_variables.append(var)
        
        # Check dependencies
        for dep in stage_config.dependencies:
            if not hasattr(context, dep) or getattr(context, dep) is None:
                missing_variables.append(dep)
        
        # Validate variable types and constraints
        for var, value in context.user_inputs.items():
            if var in stage_config.validation_rules:
                rule = stage_config.validation_rules[var]
                if not self._validate_variable(var, value, rule):
                    invalid_variables.append(var)
        
        is_valid = len(missing_variables) == 0 and len(invalid_variables) == 0 and len(errors) == 0
        
        return TemplateValidationResult(
            is_valid=is_valid,
            missing_variables=missing_variables,
            invalid_variables=invalid_variables,
            errors=errors,
            warnings=warnings
        )
    
    def render_system_prompt(self, stage_number: int, context: TemplateContext) -> RenderedTemplate:
        """Render system prompt template for a stage"""
        return self._render_template(stage_number, TemplateType.SYSTEM, context)
    
    def render_sequence_prompts(self, stage_number: int, context: TemplateContext) -> RenderedTemplate:
        """Render sequence prompt template for a stage"""
        return self._render_template(stage_number, TemplateType.SEQUENCE, context)
    
    def _render_template(self, stage_number: int, template_type: TemplateType, context: TemplateContext) -> RenderedTemplate:
        """Internal method to render templates"""
        if stage_number not in self.stage_configs:
            raise ValueError(f"Invalid stage number: {stage_number}")
        
        stage_config = self.stage_configs[stage_number]
        
        # Get template filename
        if template_type == TemplateType.SYSTEM:
            template_file = stage_config.system_template
        elif template_type == TemplateType.SEQUENCE:
            template_file = stage_config.sequence_template
        else:
            raise ValueError(f"Unsupported template type: {template_type}")
        
        try:
            # Load and render template
            template = self.env.get_template(template_file)
            
            # Prepare template variables
            template_vars = self._prepare_template_variables(context)
            
            # Render template
            rendered_content = template.render(**template_vars)
            
            # Track variables used
            variables_used = list(template_vars.keys())
            
            # Generate context hash for caching
            context_hash = self._generate_context_hash(template_vars)
            
            return RenderedTemplate(
                template_type=template_type,
                stage_number=stage_number,
                content=rendered_content,
                variables_used=variables_used,
                render_timestamp=datetime.utcnow().isoformat(),
                context_hash=context_hash
            )
            
        except TemplateError as e:
            raise ValueError(f"Template rendering error: {str(e)}")
    
    def _prepare_template_variables(self, context: TemplateContext) -> Dict[str, Any]:
        """Prepare variables for template rendering"""
        template_vars = {}
        
        # Add user inputs
        template_vars.update(context.user_inputs)
        
        # Add stage data
        if context.foundation_data:
            template_vars['foundation_data'] = context.foundation_data
        if context.market_data:
            template_vars['market_data'] = context.market_data
        if context.product_data:
            template_vars['product_data'] = context.product_data
        if context.copy_data:
            template_vars['copy_data'] = context.copy_data
        if context.email_data:
            template_vars['email_data'] = context.email_data
        if context.campaign_data:
            template_vars['campaign_data'] = context.campaign_data
        
        # Add metadata
        template_vars['metadata'] = context.metadata
        template_vars['stage_number'] = context.stage_number
        
        return template_vars
    
    def _validate_variable(self, var_name: str, value: Any, rule: Dict[str, Any]) -> bool:
        """Validate a variable against its rule"""
        # Basic type checking
        if 'type' in rule:
            expected_type = rule['type']
            if expected_type == 'string' and not isinstance(value, str):
                return False
            elif expected_type == 'number' and not isinstance(value, (int, float)):
                return False
            elif expected_type == 'boolean' and not isinstance(value, bool):
                return False
        
        # Length constraints
        if 'min_length' in rule and len(str(value)) < rule['min_length']:
            return False
        if 'max_length' in rule and len(str(value)) > rule['max_length']:
            return False
        
        # Value constraints
        if 'min_value' in rule and isinstance(value, (int, float)) and value < rule['min_value']:
            return False
        if 'max_value' in rule and isinstance(value, (int, float)) and value > rule['max_value']:
            return False
        
        # Pattern matching
        if 'pattern' in rule:
            import re
            if not re.match(rule['pattern'], str(value)):
                return False
        
        return True
    
    def _generate_context_hash(self, template_vars: Dict[str, Any]) -> str:
        """Generate hash for template context (for caching)"""
        import hashlib
        context_str = json.dumps(template_vars, sort_keys=True, default=str)
        return hashlib.md5(context_str.encode()).hexdigest()
    
    def get_stage_config(self, stage_number: int) -> Optional[StageTemplate]:
        """Get configuration for a specific stage"""
        return self.stage_configs.get(stage_number)
    
    def list_available_templates(self) -> List[Dict[str, Any]]:
        """List all available templates"""
        templates = []
        for stage_num, config in self.stage_configs.items():
            templates.append({
                "stage_number": stage_num,
                "stage_name": config.stage_name,
                "system_template": config.system_template,
                "sequence_template": config.sequence_template,
                "required_variables": config.required_variables,
                "optional_variables": config.optional_variables,
                "dependencies": config.dependencies
            })
        return templates
    
    def get_required_variables(self, stage_number: int) -> List[str]:
        """Get required variables for a stage"""
        if stage_number not in self.stage_configs:
            return []
        return self.stage_configs[stage_number].required_variables
    
    def get_stage_dependencies(self, stage_number: int) -> List[str]:
        """Get dependencies for a stage"""
        if stage_number not in self.stage_configs:
            return []
        return self.stage_configs[stage_number].dependencies


# Template manager singleton
template_manager = TemplateManager()


def render_stage_templates(stage_number: int, context: TemplateContext) -> Dict[str, RenderedTemplate]:
    """Convenience function to render both system and sequence templates for a stage"""
    system_template = template_manager.render_system_prompt(stage_number, context)
    sequence_template = template_manager.render_sequence_prompts(stage_number, context)
    
    return {
        "system": system_template,
        "sequence": sequence_template
    }


def validate_stage_context(stage_number: int, context: TemplateContext) -> TemplateValidationResult:
    """Convenience function to validate context for a stage"""
    return template_manager.validate_template_context(stage_number, context)