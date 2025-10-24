"""
Verdant Aurelius YAML Processing Utilities
Comprehensive YAML handling with schema validation and error recovery.
"""

import yaml
import json
from pathlib import Path
from typing import Dict, Any, List, Optional, Union, Type
from dataclasses import dataclass, field
from enum import Enum
import jsonschema
from jsonschema import validate, ValidationError as JSONValidationError
import logging
from datetime import datetime


class YAMLProcessingError(Exception):
    """Custom exception for YAML processing errors"""
    pass


class SchemaValidationError(YAMLProcessingError):
    """Schema validation specific error"""
    pass


@dataclass
class YAMLValidationResult:
    """Result of YAML validation"""
    is_valid: bool
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)
    auto_fixes: Dict[str, Any] = field(default_factory=dict)


@dataclass
class YAMLMetadata:
    """Metadata for YAML files"""
    file_path: str
    last_modified: datetime
    schema_version: Optional[str] = None
    validation_status: Optional[str] = None
    checksum: Optional[str] = None


class YAMLProcessor:
    """Comprehensive YAML processing with validation and error handling"""
    
    def __init__(self, schema_directory: Optional[Union[str, Path]] = None):
        self.schema_directory = Path(schema_directory) if schema_directory else None
        self.schemas: Dict[str, Dict[str, Any]] = {}
        self.logger = self._setup_logger()
        
        # Load schemas if directory provided
        if self.schema_directory and self.schema_directory.exists():
            self._load_schemas()
    
    def load_yaml(self, file_path: Union[str, Path], 
                  schema_name: Optional[str] = None,
                  validate_schema: bool = True) -> Dict[str, Any]:
        """Load and optionally validate YAML file"""
        file_path = Path(file_path)
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
            
            if data is None:
                data = {}
            
            # Validate against schema if requested
            if validate_schema and schema_name and schema_name in self.schemas:
                validation_result = self.validate_against_schema(data, schema_name)
                if not validation_result.is_valid:
                    raise SchemaValidationError(
                        f"Schema validation failed: {', '.join(validation_result.errors)}"
                    )
            
            self.logger.info(f"Successfully loaded YAML file: {file_path}")
            return data
            
        except yaml.YAMLError as e:
            self.logger.error(f"YAML parsing error in {file_path}: {e}")
            raise YAMLProcessingError(f"Failed to parse YAML file {file_path}: {e}")
        
        except FileNotFoundError:
            self.logger.error(f"YAML file not found: {file_path}")
            raise YAMLProcessingError(f"YAML file not found: {file_path}")
        
        except Exception as e:
            self.logger.error(f"Unexpected error loading YAML {file_path}: {e}")
            raise YAMLProcessingError(f"Unexpected error loading YAML file: {e}")
    
    def save_yaml(self, data: Dict[str, Any], 
                  file_path: Union[str, Path],
                  schema_name: Optional[str] = None,
                  validate_before_save: bool = True,
                  backup_existing: bool = True) -> bool:
        """Save data to YAML file with optional validation"""
        file_path = Path(file_path)
        
        try:
            # Validate before saving if requested
            if validate_before_save and schema_name and schema_name in self.schemas:
                validation_result = self.validate_against_schema(data, schema_name)
                if not validation_result.is_valid:
                    raise SchemaValidationError(
                        f"Cannot save invalid data: {', '.join(validation_result.errors)}"
                    )
            
            # Create backup if file exists and backup requested
            if backup_existing and file_path.exists():
                backup_path = file_path.with_suffix(f"{file_path.suffix}.backup")
                file_path.rename(backup_path)
                self.logger.info(f"Created backup: {backup_path}")
            
            # Ensure directory exists
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Save YAML file
            with open(file_path, 'w', encoding='utf-8') as f:
                yaml.dump(data, f, default_flow_style=False, sort_keys=False, indent=2)
            
            self.logger.info(f"Successfully saved YAML file: {file_path}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error saving YAML file {file_path}: {e}")
            raise YAMLProcessingError(f"Failed to save YAML file: {e}")
    
    def validate_against_schema(self, data: Dict[str, Any], 
                               schema_name: str) -> YAMLValidationResult:
        """Validate data against a JSON schema"""
        if schema_name not in self.schemas:
            return YAMLValidationResult(
                is_valid=False,
                errors=[f"Schema '{schema_name}' not found"]
            )
        
        schema = self.schemas[schema_name]
        result = YAMLValidationResult(is_valid=True)
        
        try:
            validate(instance=data, schema=schema)
            self.logger.info(f"Data validated successfully against schema '{schema_name}'")
            
        except JSONValidationError as e:
            result.is_valid = False
            result.errors.append(self._format_validation_error(e))
            
            # Generate suggestions for common errors
            suggestions = self._generate_validation_suggestions(e, data, schema)
            result.suggestions.extend(suggestions)
            
            # Generate auto-fixes where possible
            auto_fixes = self._generate_auto_fixes(e, data, schema)
            result.auto_fixes.update(auto_fixes)
            
            self.logger.warning(f"Schema validation failed for '{schema_name}': {e.message}")
        
        except Exception as e:
            result.is_valid = False
            result.errors.append(f"Validation error: {str(e)}")
            self.logger.error(f"Unexpected validation error: {e}")
        
        return result
    
    def merge_yaml_files(self, file_paths: List[Union[str, Path]], 
                        output_path: Optional[Union[str, Path]] = None,
                        merge_strategy: str = "deep") -> Dict[str, Any]:
        """Merge multiple YAML files"""
        merged_data = {}
        
        for file_path in file_paths:
            try:
                data = self.load_yaml(file_path, validate_schema=False)
                
                if merge_strategy == "deep":
                    merged_data = self._deep_merge(merged_data, data)
                elif merge_strategy == "shallow":
                    merged_data.update(data)
                else:
                    raise ValueError(f"Unknown merge strategy: {merge_strategy}")
                    
            except Exception as e:
                self.logger.warning(f"Failed to merge file {file_path}: {e}")
                continue
        
        # Save merged result if output path provided
        if output_path:
            self.save_yaml(merged_data, output_path, validate_before_save=False)
        
        return merged_data
    
    def extract_variables(self, data: Dict[str, Any], 
                         prefix: str = "") -> Dict[str, Any]:
        """Extract variables from YAML data for template rendering"""
        variables = {}
        
        for key, value in data.items():
            full_key = f"{prefix}.{key}" if prefix else key
            
            if isinstance(value, dict):
                # Recursively extract from nested dictionaries
                nested_vars = self.extract_variables(value, full_key)
                variables.update(nested_vars)
            elif isinstance(value, (str, int, float, bool)):
                # Store primitive values as variables
                variables[full_key] = value
            elif isinstance(value, list):
                # Handle lists by indexing
                for i, item in enumerate(value):
                    if isinstance(item, dict):
                        nested_vars = self.extract_variables(item, f"{full_key}[{i}]")
                        variables.update(nested_vars)
                    else:
                        variables[f"{full_key}[{i}]"] = item
        
        return variables
    
    def apply_template_variables(self, data: Dict[str, Any], 
                                variables: Dict[str, Any]) -> Dict[str, Any]:
        """Apply template variables to YAML data"""
        def replace_variables(obj):
            if isinstance(obj, str):
                # Simple variable replacement
                for var_name, var_value in variables.items():
                    placeholder = f"{{{{{var_name}}}}}"
                    if placeholder in obj:
                        obj = obj.replace(placeholder, str(var_value))
                return obj
            elif isinstance(obj, dict):
                return {k: replace_variables(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [replace_variables(item) for item in obj]
            else:
                return obj
        
        return replace_variables(data)
    
    def get_schema_info(self, schema_name: str) -> Optional[Dict[str, Any]]:
        """Get information about a schema"""
        if schema_name not in self.schemas:
            return None
        
        schema = self.schemas[schema_name]
        
        return {
            "name": schema_name,
            "title": schema.get("title", ""),
            "description": schema.get("description", ""),
            "version": schema.get("version", ""),
            "required_fields": schema.get("required", []),
            "properties": list(schema.get("properties", {}).keys())
        }
    
    def list_schemas(self) -> List[str]:
        """List available schemas"""
        return list(self.schemas.keys())
    
    def add_schema(self, name: str, schema: Dict[str, Any]):
        """Add a schema programmatically"""
        self.schemas[name] = schema
        self.logger.info(f"Added schema: {name}")
    
    def remove_schema(self, name: str) -> bool:
        """Remove a schema"""
        if name in self.schemas:
            del self.schemas[name]
            self.logger.info(f"Removed schema: {name}")
            return True
        return False
    
    def _load_schemas(self):
        """Load schemas from schema directory"""
        if not self.schema_directory.exists():
            return
        
        for schema_file in self.schema_directory.glob("*.json"):
            try:
                with open(schema_file, 'r', encoding='utf-8') as f:
                    schema = json.load(f)
                
                schema_name = schema_file.stem
                self.schemas[schema_name] = schema
                self.logger.info(f"Loaded schema: {schema_name}")
                
            except Exception as e:
                self.logger.warning(f"Failed to load schema {schema_file}: {e}")
    
    def _deep_merge(self, dict1: Dict[str, Any], dict2: Dict[str, Any]) -> Dict[str, Any]:
        """Deep merge two dictionaries"""
        result = dict1.copy()
        
        for key, value in dict2.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value
        
        return result
    
    def _format_validation_error(self, error: JSONValidationError) -> str:
        """Format validation error message"""
        path = " -> ".join(str(p) for p in error.absolute_path) if error.absolute_path else "root"
        return f"At '{path}': {error.message}"
    
    def _generate_validation_suggestions(self, error: JSONValidationError, 
                                       data: Dict[str, Any], 
                                       schema: Dict[str, Any]) -> List[str]:
        """Generate suggestions for fixing validation errors"""
        suggestions = []
        
        if "required" in error.message.lower():
            # Missing required field
            if error.validator == "required":
                missing_field = error.message.split("'")[1] if "'" in error.message else "unknown"
                suggestions.append(f"Add the required field '{missing_field}'")
        
        elif "type" in error.message.lower():
            # Wrong type
            expected_type = error.schema.get("type", "unknown")
            suggestions.append(f"Change the value to type '{expected_type}'")
        
        elif "enum" in error.message.lower():
            # Invalid enum value
            valid_values = error.schema.get("enum", [])
            suggestions.append(f"Use one of these valid values: {', '.join(map(str, valid_values))}")
        
        elif "format" in error.message.lower():
            # Format validation failed
            expected_format = error.schema.get("format", "unknown")
            suggestions.append(f"Ensure the value matches the '{expected_format}' format")
        
        return suggestions
    
    def _generate_auto_fixes(self, error: JSONValidationError, 
                           data: Dict[str, Any], 
                           schema: Dict[str, Any]) -> Dict[str, Any]:
        """Generate automatic fixes for validation errors"""
        auto_fixes = {}
        
        if error.validator == "required":
            # Add missing required fields with default values
            required_fields = error.schema.get("required", [])
            properties = error.schema.get("properties", {})
            
            for field in required_fields:
                if field not in data:
                    field_schema = properties.get(field, {})
                    default_value = self._get_default_value(field_schema)
                    auto_fixes[field] = default_value
        
        elif error.validator == "type":
            # Try to convert to correct type
            expected_type = error.schema.get("type")
            current_value = error.instance
            
            try:
                if expected_type == "string":
                    auto_fixes[str(error.absolute_path[-1])] = str(current_value)
                elif expected_type == "integer":
                    auto_fixes[str(error.absolute_path[-1])] = int(float(current_value))
                elif expected_type == "number":
                    auto_fixes[str(error.absolute_path[-1])] = float(current_value)
                elif expected_type == "boolean":
                    auto_fixes[str(error.absolute_path[-1])] = bool(current_value)
            except (ValueError, TypeError):
                pass  # Cannot auto-fix
        
        return auto_fixes
    
    def _get_default_value(self, field_schema: Dict[str, Any]) -> Any:
        """Get default value for a field based on its schema"""
        if "default" in field_schema:
            return field_schema["default"]
        
        field_type = field_schema.get("type", "string")
        
        defaults = {
            "string": "",
            "integer": 0,
            "number": 0.0,
            "boolean": False,
            "array": [],
            "object": {}
        }
        
        return defaults.get(field_type, None)
    
    def _setup_logger(self) -> logging.Logger:
        """Setup logging for YAML processor"""
        logger = logging.getLogger("verdant_aurelius.yaml_processor")
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger


# Specialized processors for specific YAML types
class BrandConfigProcessor(YAMLProcessor):
    """Specialized processor for brand configuration files"""
    
    def __init__(self, schema_directory: Optional[Union[str, Path]] = None):
        super().__init__(schema_directory)
        self.config_schema = self._get_brand_config_schema()
        self.add_schema("brand_config", self.config_schema)
    
    def load_brand_config(self, file_path: Union[str, Path]) -> Dict[str, Any]:
        """Load and validate brand configuration"""
        return self.load_yaml(file_path, schema_name="brand_config")
    
    def create_default_config(self, brand_name: str, 
                            output_path: Union[str, Path]) -> Dict[str, Any]:
        """Create default brand configuration"""
        default_config = {
            "brand": {
                "name": brand_name,
                "description": "",
                "industry": "",
                "target_audience": "",
                "created_at": datetime.now().isoformat(),
                "version": "1.0.0"
            },
            "settings": {
                "language": "en",
                "tone": "professional",
                "style": "modern"
            },
            "assets": {
                "logo": "",
                "colors": {
                    "primary": "#000000",
                    "secondary": "#666666",
                    "accent": "#0066cc"
                },
                "fonts": {
                    "primary": "Arial",
                    "secondary": "Helvetica"
                }
            },
            "guardrails": {
                "content_guidelines": [],
                "restricted_terms": [],
                "required_disclaimers": []
            }
        }
        
        self.save_yaml(default_config, output_path, schema_name="brand_config")
        return default_config
    
    def _get_brand_config_schema(self) -> Dict[str, Any]:
        """Get JSON schema for brand configuration"""
        return {
            "type": "object",
            "title": "Brand Configuration Schema",
            "description": "Schema for brand configuration files",
            "required": ["brand", "settings"],
            "properties": {
                "brand": {
                    "type": "object",
                    "required": ["name"],
                    "properties": {
                        "name": {"type": "string", "minLength": 1},
                        "description": {"type": "string"},
                        "industry": {"type": "string"},
                        "target_audience": {"type": "string"},
                        "created_at": {"type": "string", "format": "date-time"},
                        "version": {"type": "string"}
                    }
                },
                "settings": {
                    "type": "object",
                    "properties": {
                        "language": {"type": "string", "default": "en"},
                        "tone": {
                            "type": "string",
                            "enum": ["professional", "casual", "friendly", "authoritative"],
                            "default": "professional"
                        },
                        "style": {
                            "type": "string",
                            "enum": ["modern", "classic", "minimalist", "bold"],
                            "default": "modern"
                        }
                    }
                },
                "assets": {
                    "type": "object",
                    "properties": {
                        "logo": {"type": "string"},
                        "colors": {
                            "type": "object",
                            "properties": {
                                "primary": {"type": "string", "pattern": "^#[0-9A-Fa-f]{6}$"},
                                "secondary": {"type": "string", "pattern": "^#[0-9A-Fa-f]{6}$"},
                                "accent": {"type": "string", "pattern": "^#[0-9A-Fa-f]{6}$"}
                            }
                        },
                        "fonts": {
                            "type": "object",
                            "properties": {
                                "primary": {"type": "string"},
                                "secondary": {"type": "string"}
                            }
                        }
                    }
                },
                "guardrails": {
                    "type": "object",
                    "properties": {
                        "content_guidelines": {
                            "type": "array",
                            "items": {"type": "string"}
                        },
                        "restricted_terms": {
                            "type": "array",
                            "items": {"type": "string"}
                        },
                        "required_disclaimers": {
                            "type": "array",
                            "items": {"type": "string"}
                        }
                    }
                }
            }
        }


class GuardrailsProcessor(YAMLProcessor):
    """Specialized processor for guardrails configuration"""
    
    def __init__(self, schema_directory: Optional[Union[str, Path]] = None):
        super().__init__(schema_directory)
        self.guardrails_schema = self._get_guardrails_schema()
        self.add_schema("guardrails", self.guardrails_schema)
    
    def load_guardrails(self, file_path: Union[str, Path]) -> Dict[str, Any]:
        """Load and validate guardrails configuration"""
        return self.load_yaml(file_path, schema_name="guardrails")
    
    def _get_guardrails_schema(self) -> Dict[str, Any]:
        """Get JSON schema for guardrails configuration"""
        return {
            "type": "object",
            "title": "Guardrails Configuration Schema",
            "description": "Schema for content guardrails and validation rules",
            "required": ["rules"],
            "properties": {
                "rules": {
                    "type": "object",
                    "properties": {
                        "content": {
                            "type": "object",
                            "properties": {
                                "max_length": {"type": "integer", "minimum": 1},
                                "min_length": {"type": "integer", "minimum": 0},
                                "required_elements": {
                                    "type": "array",
                                    "items": {"type": "string"}
                                },
                                "forbidden_terms": {
                                    "type": "array",
                                    "items": {"type": "string"}
                                }
                            }
                        },
                        "tone": {
                            "type": "object",
                            "properties": {
                                "allowed_tones": {
                                    "type": "array",
                                    "items": {"type": "string"}
                                },
                                "forbidden_tones": {
                                    "type": "array",
                                    "items": {"type": "string"}
                                }
                            }
                        },
                        "compliance": {
                            "type": "object",
                            "properties": {
                                "required_disclaimers": {
                                    "type": "array",
                                    "items": {"type": "string"}
                                },
                                "legal_requirements": {
                                    "type": "array",
                                    "items": {"type": "string"}
                                }
                            }
                        }
                    }
                }
            }
        }


class VariableMappingProcessor(YAMLProcessor):
    """Specialized processor for variable mapping configuration"""
    
    def __init__(self, schema_directory: Optional[Union[str, Path]] = None):
        super().__init__(schema_directory)
        self.mapping_schema = self._get_variable_mapping_schema()
        self.add_schema("variable_mapping", self.mapping_schema)
    
    def load_variable_mapping(self, file_path: Union[str, Path]) -> Dict[str, Any]:
        """Load and validate variable mapping configuration"""
        return self.load_yaml(file_path, schema_name="variable_mapping")
    
    def _get_variable_mapping_schema(self) -> Dict[str, Any]:
        """Get JSON schema for variable mapping configuration"""
        return {
            "type": "object",
            "title": "Variable Mapping Schema",
            "description": "Schema for variable mapping and data flow configuration",
            "required": ["variables"],
            "properties": {
                "variables": {
                    "type": "object",
                    "patternProperties": {
                        "^[a-zA-Z_][a-zA-Z0-9_]*$": {
                            "type": "object",
                            "required": ["type", "source"],
                            "properties": {
                                "type": {
                                    "type": "string",
                                    "enum": ["string", "integer", "number", "boolean", "array", "object"]
                                },
                                "source": {
                                    "type": "string",
                                    "enum": ["user_input", "mcp_tool", "web_scraper", "default", "computed"]
                                },
                                "description": {"type": "string"},
                                "default": {},
                                "required": {"type": "boolean", "default": false},
                                "validation": {
                                    "type": "object",
                                    "properties": {
                                        "min_length": {"type": "integer"},
                                        "max_length": {"type": "integer"},
                                        "pattern": {"type": "string"},
                                        "enum": {"type": "array"}
                                    }
                                }
                            }
                        }
                    }
                },
                "stages": {
                    "type": "object",
                    "patternProperties": {
                        "^[0-9]{2}-[a-zA-Z-]+$": {
                            "type": "object",
                            "properties": {
                                "required_variables": {
                                    "type": "array",
                                    "items": {"type": "string"}
                                },
                                "output_variables": {
                                    "type": "array",
                                    "items": {"type": "string"}
                                }
                            }
                        }
                    }
                }
            }
        }