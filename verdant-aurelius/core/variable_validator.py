"""
VariableValidator - The First Pillar of Sophrosyne Alchemy
Validates inputs against variable-mapping.yaml configuration.
"""

from typing import Dict, List, Tuple, Any, Optional
from pathlib import Path
import yaml
from pydantic import BaseModel, ValidationError
from enum import Enum


class VariableType(str, Enum):
    """Supported variable types in the pipeline."""
    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    LIST = "list"
    DICT = "dict"
    EMAIL = "email"
    URL = "url"


class ValidationResult(BaseModel):
    """Result of variable validation."""
    valid: bool
    missing: List[str] = []
    errors: List[str] = []
    warnings: List[str] = []
    confidence_score: Optional[float] = None


class VariableDefinition(BaseModel):
    """Definition of a variable from variable-mapping.yaml."""
    name: str
    type: VariableType
    required: bool = True
    description: str = ""
    constraints: Dict[str, Any] = {}
    source: str = "user"  # user, system, previous_stage
    stage_dependencies: List[int] = []
    confidence_threshold: Optional[float] = None
    default_value: Optional[Any] = None


class VariableValidator:
    """
    Validates inputs against variable-mapping.yaml configuration.
    
    The First Pillar of Sophrosyne Alchemy ensures that all variables
    meet the requirements before proceeding with content generation.
    """
    
    def __init__(self, config_path: Optional[Path] = None):
        """
        Initialize the VariableValidator.
        
        Args:
            config_path: Path to variable-mapping.yaml file
        """
        self.config_path = config_path or Path("config/variable-mapping.yaml")
        self.variable_definitions: Dict[str, VariableDefinition] = {}
        self.stage_variables: Dict[int, List[str]] = {}
        self._load_configuration()
    
    def _load_configuration(self) -> None:
        """Load variable definitions from YAML configuration."""
        try:
            if not self.config_path.exists():
                raise FileNotFoundError(f"Variable mapping config not found: {self.config_path}")
            
            with open(self.config_path, 'r') as f:
                config = yaml.safe_load(f)
            
            # Parse variable definitions
            for var_name, var_config in config.get('variables', {}).items():
                self.variable_definitions[var_name] = VariableDefinition(
                    name=var_name,
                    **var_config
                )
            
            # Build stage-to-variables mapping
            for var_name, var_def in self.variable_definitions.items():
                for stage in var_def.stage_dependencies:
                    if stage not in self.stage_variables:
                        self.stage_variables[stage] = []
                    self.stage_variables[stage].append(var_name)
                    
        except Exception as e:
            raise RuntimeError(f"Failed to load variable configuration: {e}")
    
    def validate_stage(self, stage_num: int, vars_dict: Dict[str, Any]) -> ValidationResult:
        """
        Validate variables for a specific stage.
        
        Args:
            stage_num: The transmutation stage number (0-6)
            vars_dict: Dictionary of variable values to validate
            
        Returns:
            ValidationResult with validation status and details
        """
        result = ValidationResult(valid=True)
        
        # Get required variables for this stage
        required_vars = self.stage_variables.get(stage_num, [])
        
        # Check for missing required variables
        for var_name in required_vars:
            var_def = self.variable_definitions[var_name]
            
            if var_def.required and var_name not in vars_dict:
                if var_def.default_value is not None:
                    vars_dict[var_name] = var_def.default_value
                    result.warnings.append(f"Using default value for {var_name}")
                else:
                    result.missing.append(var_name)
                    result.valid = False
        
        # Validate each provided variable
        for var_name, value in vars_dict.items():
            if var_name in self.variable_definitions:
                validation_error = self._validate_variable(var_name, value)
                if validation_error:
                    result.errors.append(validation_error)
                    result.valid = False
        
        # Check stage dependencies
        dependency_errors = self._check_stage_dependencies(stage_num, vars_dict)
        result.errors.extend(dependency_errors)
        if dependency_errors:
            result.valid = False
        
        return result
    
    def _validate_variable(self, var_name: str, value: Any) -> Optional[str]:
        """
        Validate a single variable against its definition.
        
        Args:
            var_name: Name of the variable
            value: Value to validate
            
        Returns:
            Error message if validation fails, None if valid
        """
        var_def = self.variable_definitions[var_name]
        
        # Type validation
        type_error = self._validate_type(var_name, value, var_def.type)
        if type_error:
            return type_error
        
        # Constraint validation
        constraint_error = self._validate_constraints(var_name, value, var_def.constraints)
        if constraint_error:
            return constraint_error
        
        return None
    
    def _validate_type(self, var_name: str, value: Any, expected_type: VariableType) -> Optional[str]:
        """Validate variable type."""
        if expected_type == VariableType.STRING and not isinstance(value, str):
            return f"{var_name} must be a string, got {type(value).__name__}"
        elif expected_type == VariableType.INTEGER and not isinstance(value, int):
            return f"{var_name} must be an integer, got {type(value).__name__}"
        elif expected_type == VariableType.FLOAT and not isinstance(value, (int, float)):
            return f"{var_name} must be a number, got {type(value).__name__}"
        elif expected_type == VariableType.BOOLEAN and not isinstance(value, bool):
            return f"{var_name} must be a boolean, got {type(value).__name__}"
        elif expected_type == VariableType.LIST and not isinstance(value, list):
            return f"{var_name} must be a list, got {type(value).__name__}"
        elif expected_type == VariableType.DICT and not isinstance(value, dict):
            return f"{var_name} must be a dictionary, got {type(value).__name__}"
        elif expected_type == VariableType.EMAIL:
            if not isinstance(value, str) or '@' not in value:
                return f"{var_name} must be a valid email address"
        elif expected_type == VariableType.URL:
            if not isinstance(value, str) or not value.startswith(('http://', 'https://')):
                return f"{var_name} must be a valid URL"
        
        return None
    
    def _validate_constraints(self, var_name: str, value: Any, constraints: Dict[str, Any]) -> Optional[str]:
        """Validate variable constraints."""
        for constraint, constraint_value in constraints.items():
            if constraint == "min_length" and len(str(value)) < constraint_value:
                return f"{var_name} must be at least {constraint_value} characters long"
            elif constraint == "max_length" and len(str(value)) > constraint_value:
                return f"{var_name} must be no more than {constraint_value} characters long"
            elif constraint == "min_value" and value < constraint_value:
                return f"{var_name} must be at least {constraint_value}"
            elif constraint == "max_value" and value > constraint_value:
                return f"{var_name} must be no more than {constraint_value}"
            elif constraint == "allowed_values" and value not in constraint_value:
                return f"{var_name} must be one of: {', '.join(map(str, constraint_value))}"
            elif constraint == "pattern":
                import re
                if not re.match(constraint_value, str(value)):
                    return f"{var_name} does not match required pattern: {constraint_value}"
        
        return None
    
    def _check_stage_dependencies(self, stage_num: int, vars_dict: Dict[str, Any]) -> List[str]:
        """Check if stage dependencies are satisfied."""
        errors = []
        
        # For stages > 0, check if previous stage outputs are available
        if stage_num > 0:
            # This would typically check for previous stage output files
            # For now, we'll implement a basic check
            pass
        
        return errors
    
    def get_required_variables(self, stage_num: int) -> List[VariableDefinition]:
        """
        Get all required variables for a specific stage.
        
        Args:
            stage_num: The transmutation stage number
            
        Returns:
            List of required variable definitions
        """
        required_vars = []
        stage_vars = self.stage_variables.get(stage_num, [])
        
        for var_name in stage_vars:
            var_def = self.variable_definitions[var_name]
            if var_def.required:
                required_vars.append(var_def)
        
        return required_vars
    
    def get_variable_definition(self, var_name: str) -> Optional[VariableDefinition]:
        """Get definition for a specific variable."""
        return self.variable_definitions.get(var_name)
    
    def list_all_variables(self) -> Dict[str, VariableDefinition]:
        """Get all variable definitions."""
        return self.variable_definitions.copy()