"""
YAML Parser Client for Verdant Aurelius Content Manufacturing Pipeline

This client provides comprehensive YAML parsing and validation capabilities for
configuration files including variable-mapping, agent-execution-manifest, and
guardrails configurations with schema validation and type checking.

Author: Nova (Navigates Omnidirectional Variable Architecture)
Created: 2025-01-27
"""

import os
import re
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Any, Union, Type
from pydantic import BaseModel, Field, validator
import yaml
import jsonschema
from jsonschema import validate, ValidationError as JSONSchemaValidationError

from .base_client import BaseMCPClient, MCPRequest, MCPResponse, MCPError


class ConfigType(str, Enum):
    """Types of configuration files"""
    VARIABLE_MAPPING = "variable_mapping"
    AGENT_EXECUTION_MANIFEST = "agent_execution_manifest"
    GUARDRAILS = "guardrails"
    CUSTOM = "custom"


class ValidationLevel(str, Enum):
    """Validation strictness levels"""
    STRICT = "strict"      # All validation rules enforced
    MODERATE = "moderate"  # Most validation rules enforced
    LENIENT = "lenient"    # Basic validation only
    NONE = "none"         # No validation


class YAMLFormat(str, Enum):
    """YAML formatting styles"""
    STANDARD = "standard"
    COMPACT = "compact"
    EXPANDED = "expanded"
    CUSTOM = "custom"


class ConfigSchema(BaseModel):
    """Schema definition for configuration validation"""
    schema_id: str
    name: str
    description: str
    config_type: ConfigType
    json_schema: Dict[str, Any]
    required_sections: List[str] = Field(default_factory=list)
    optional_sections: List[str] = Field(default_factory=list)
    validation_rules: List[str] = Field(default_factory=list)
    version: str = "1.0"


class ConfigValidationResult(BaseModel):
    """Result of configuration validation"""
    valid: bool
    config_type: ConfigType
    schema_version: str
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    missing_sections: List[str] = Field(default_factory=list)
    extra_sections: List[str] = Field(default_factory=list)
    validation_level: ValidationLevel
    statistics: Dict[str, Any] = Field(default_factory=dict)


class ConfigMetadata(BaseModel):
    """Metadata for configuration files"""
    file_path: str
    config_type: ConfigType
    schema_version: str
    last_modified: datetime
    file_size: int
    checksum: str
    validation_status: bool
    loaded_at: datetime = Field(default_factory=datetime.now)


class YAMLParseResult(BaseModel):
    """Result of YAML parsing operation"""
    success: bool
    data: Optional[Dict[str, Any]] = None
    metadata: Optional[ConfigMetadata] = None
    validation_result: Optional[ConfigValidationResult] = None
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


class ConfigUpdate(BaseModel):
    """Configuration update operation"""
    config_type: ConfigType
    section_path: str  # dot-notation path like "stages.01-market-understanding.prompts"
    operation: str     # set, append, remove, merge
    value: Any
    backup_created: bool = False
    timestamp: datetime = Field(default_factory=datetime.now)


class YAMLParserClient(BaseMCPClient):
    """YAML Parser client for configuration management"""
    
    def __init__(
        self,
        config_directory: str,
        validation_level: ValidationLevel = ValidationLevel.MODERATE,
        auto_backup: bool = True,
        cache_ttl: int = 3600
    ):
        super().__init__(
            name="yaml_parser",
            config_path=None,
            rate_limit=100,  # Higher rate limit for file operations
            cache_ttl=cache_ttl
        )
        
        self.config_directory = Path(config_directory)
        self.validation_level = validation_level
        self.auto_backup = auto_backup
        
        # Configuration schemas
        self.schemas: Dict[ConfigType, ConfigSchema] = {}
        
        # Loaded configurations
        self.configurations: Dict[str, Dict[str, Any]] = {}
        self.metadata: Dict[str, ConfigMetadata] = {}
        
        # File watchers for auto-reload
        self.watched_files: Dict[str, datetime] = {}
        
        # Backup directory
        self.backup_directory = self.config_directory / "backups"
        
        # YAML formatting options
        self.yaml_options = {
            "default_flow_style": False,
            "indent": 2,
            "width": 120,
            "allow_unicode": True
        }
    
    async def _initialize_connection(self):
        """Initialize YAML parser client"""
        
        # Ensure directories exist
        self.config_directory.mkdir(parents=True, exist_ok=True)
        if self.auto_backup:
            self.backup_directory.mkdir(parents=True, exist_ok=True)
        
        # Load configuration schemas
        await self._load_schemas()
        
        # Load existing configurations
        await self._load_configurations()
        
        self.logger.info("YAML Parser client initialized")
    
    async def _cleanup_connection(self):
        """Cleanup YAML parser client"""
        # Save any pending changes
        pass
    
    async def _execute_request(self, request: MCPRequest) -> MCPResponse:
        """Execute YAML parser request"""
        
        try:
            if request.method == "load_config":
                return await self._handle_load_config(request)
            elif request.method == "save_config":
                return await self._handle_save_config(request)
            elif request.method == "validate_config":
                return await self._handle_validate_config(request)
            elif request.method == "get_config_value":
                return await self._handle_get_config_value(request)
            elif request.method == "set_config_value":
                return await self._handle_set_config_value(request)
            elif request.method == "merge_config":
                return await self._handle_merge_config(request)
            elif request.method == "list_configs":
                return await self._handle_list_configs(request)
            elif request.method == "backup_config":
                return await self._handle_backup_config(request)
            elif request.method == "restore_config":
                return await self._handle_restore_config(request)
            elif request.method == "format_yaml":
                return await self._handle_format_yaml(request)
            elif request.method == "get_schema":
                return await self._handle_get_schema(request)
            else:
                raise ValueError(f"Unknown method: {request.method}")
                
        except Exception as e:
            self.logger.error(f"Request execution failed: {str(e)}")
            raise MCPError(f"YAML parser request failed: {str(e)}")
    
    # Main API Methods
    
    async def load_config(
        self,
        config_type: ConfigType,
        file_path: Optional[str] = None,
        validate: bool = True
    ) -> YAMLParseResult:
        """Load configuration from YAML file"""
        
        request = MCPRequest(
            method="load_config",
            params={
                "config_type": config_type,
                "file_path": file_path,
                "validate": validate
            }
        )
        
        response = await self._execute_request(request)
        return YAMLParseResult(**response.result)
    
    async def save_config(
        self,
        config_type: ConfigType,
        data: Dict[str, Any],
        file_path: Optional[str] = None,
        format_style: YAMLFormat = YAMLFormat.STANDARD,
        create_backup: bool = True
    ) -> bool:
        """Save configuration to YAML file"""
        
        request = MCPRequest(
            method="save_config",
            params={
                "config_type": config_type,
                "data": data,
                "file_path": file_path,
                "format_style": format_style,
                "create_backup": create_backup
            }
        )
        
        response = await self._execute_request(request)
        return response.result["success"]
    
    async def validate_config(
        self,
        config_type: ConfigType,
        data: Optional[Dict[str, Any]] = None,
        file_path: Optional[str] = None
    ) -> ConfigValidationResult:
        """Validate configuration against schema"""
        
        request = MCPRequest(
            method="validate_config",
            params={
                "config_type": config_type,
                "data": data,
                "file_path": file_path
            }
        )
        
        response = await self._execute_request(request)
        return ConfigValidationResult(**response.result)
    
    async def get_config_value(
        self,
        config_type: ConfigType,
        path: str,
        default: Any = None
    ) -> Any:
        """Get value from configuration using dot notation path"""
        
        request = MCPRequest(
            method="get_config_value",
            params={
                "config_type": config_type,
                "path": path,
                "default": default
            }
        )
        
        response = await self._execute_request(request)
        return response.result["value"]
    
    async def set_config_value(
        self,
        config_type: ConfigType,
        path: str,
        value: Any,
        create_backup: bool = True
    ) -> bool:
        """Set value in configuration using dot notation path"""
        
        request = MCPRequest(
            method="set_config_value",
            params={
                "config_type": config_type,
                "path": path,
                "value": value,
                "create_backup": create_backup
            }
        )
        
        response = await self._execute_request(request)
        return response.result["success"]
    
    async def merge_config(
        self,
        config_type: ConfigType,
        updates: Dict[str, Any],
        create_backup: bool = True
    ) -> bool:
        """Merge updates into existing configuration"""
        
        request = MCPRequest(
            method="merge_config",
            params={
                "config_type": config_type,
                "updates": updates,
                "create_backup": create_backup
            }
        )
        
        response = await self._execute_request(request)
        return response.result["success"]
    
    async def list_configs(self) -> Dict[str, ConfigMetadata]:
        """List all loaded configurations"""
        
        request = MCPRequest(
            method="list_configs",
            params={}
        )
        
        response = await self._execute_request(request)
        return {k: ConfigMetadata(**v) for k, v in response.result["configs"].items()}
    
    async def backup_config(
        self,
        config_type: ConfigType,
        backup_name: Optional[str] = None
    ) -> str:
        """Create backup of configuration"""
        
        request = MCPRequest(
            method="backup_config",
            params={
                "config_type": config_type,
                "backup_name": backup_name
            }
        )
        
        response = await self._execute_request(request)
        return response.result["backup_path"]
    
    async def restore_config(
        self,
        config_type: ConfigType,
        backup_path: str
    ) -> bool:
        """Restore configuration from backup"""
        
        request = MCPRequest(
            method="restore_config",
            params={
                "config_type": config_type,
                "backup_path": backup_path
            }
        )
        
        response = await self._execute_request(request)
        return response.result["success"]
    
    async def format_yaml(
        self,
        data: Dict[str, Any],
        format_style: YAMLFormat = YAMLFormat.STANDARD
    ) -> str:
        """Format data as YAML string"""
        
        request = MCPRequest(
            method="format_yaml",
            params={
                "data": data,
                "format_style": format_style
            }
        )
        
        response = await self._execute_request(request)
        return response.result["yaml_content"]
    
    async def get_schema(self, config_type: ConfigType) -> ConfigSchema:
        """Get schema for configuration type"""
        
        request = MCPRequest(
            method="get_schema",
            params={"config_type": config_type}
        )
        
        response = await self._execute_request(request)
        return ConfigSchema(**response.result)
    
    # Request Handlers
    
    async def _handle_load_config(self, request: MCPRequest) -> MCPResponse:
        """Handle load configuration request"""
        
        params = request.params
        config_type = ConfigType(params["config_type"])
        file_path = params.get("file_path")
        validate = params.get("validate", True)
        
        # Determine file path
        if not file_path:
            file_path = self._get_default_config_path(config_type)
        
        file_path = Path(file_path)
        
        # Check if file exists
        if not file_path.exists():
            return MCPResponse(
                success=False,
                result=YAMLParseResult(
                    success=False,
                    errors=[f"Configuration file not found: {file_path}"]
                ).dict()
            )
        
        try:
            # Read file
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Parse YAML
            data = yaml.safe_load(content)
            
            # Create metadata
            stat = file_path.stat()
            metadata = ConfigMetadata(
                file_path=str(file_path),
                config_type=config_type,
                schema_version="1.0",  # TODO: Extract from data
                last_modified=datetime.fromtimestamp(stat.st_mtime),
                file_size=stat.st_size,
                checksum=self._calculate_checksum(content),
                validation_status=False
            )
            
            # Validate if requested
            validation_result = None
            if validate and self.validation_level != ValidationLevel.NONE:
                validation_result = await self._validate_configuration(config_type, data)
                metadata.validation_status = validation_result.valid
            
            # Store configuration
            config_key = f"{config_type.value}:{file_path}"
            self.configurations[config_key] = data
            self.metadata[config_key] = metadata
            
            # Update file watcher
            self.watched_files[str(file_path)] = metadata.last_modified
            
            result = YAMLParseResult(
                success=True,
                data=data,
                metadata=metadata,
                validation_result=validation_result
            )
            
        except yaml.YAMLError as e:
            result = YAMLParseResult(
                success=False,
                errors=[f"YAML parsing error: {str(e)}"]
            )
        except Exception as e:
            result = YAMLParseResult(
                success=False,
                errors=[f"Failed to load configuration: {str(e)}"]
            )
        
        return MCPResponse(
            success=result.success,
            result=result.dict()
        )
    
    async def _handle_save_config(self, request: MCPRequest) -> MCPResponse:
        """Handle save configuration request"""
        
        params = request.params
        config_type = ConfigType(params["config_type"])
        data = params["data"]
        file_path = params.get("file_path")
        format_style = YAMLFormat(params.get("format_style", YAMLFormat.STANDARD))
        create_backup = params.get("create_backup", True)
        
        # Determine file path
        if not file_path:
            file_path = self._get_default_config_path(config_type)
        
        file_path = Path(file_path)
        
        try:
            # Create backup if requested and file exists
            if create_backup and file_path.exists():
                await self._create_backup(config_type, file_path)
            
            # Validate before saving
            if self.validation_level != ValidationLevel.NONE:
                validation_result = await self._validate_configuration(config_type, data)
                if not validation_result.valid and self.validation_level == ValidationLevel.STRICT:
                    return MCPResponse(
                        success=False,
                        result={
                            "success": False,
                            "errors": validation_result.errors
                        }
                    )
            
            # Format YAML content
            yaml_content = await self._format_yaml_content(data, format_style)
            
            # Ensure directory exists
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write file
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(yaml_content)
            
            # Update metadata
            stat = file_path.stat()
            metadata = ConfigMetadata(
                file_path=str(file_path),
                config_type=config_type,
                schema_version="1.0",
                last_modified=datetime.fromtimestamp(stat.st_mtime),
                file_size=stat.st_size,
                checksum=self._calculate_checksum(yaml_content),
                validation_status=True
            )
            
            # Store configuration
            config_key = f"{config_type.value}:{file_path}"
            self.configurations[config_key] = data
            self.metadata[config_key] = metadata
            
            # Update file watcher
            self.watched_files[str(file_path)] = metadata.last_modified
            
            return MCPResponse(
                success=True,
                result={"success": True, "file_path": str(file_path)}
            )
            
        except Exception as e:
            return MCPResponse(
                success=False,
                result={
                    "success": False,
                    "errors": [f"Failed to save configuration: {str(e)}"]
                }
            )
    
    async def _handle_validate_config(self, request: MCPRequest) -> MCPResponse:
        """Handle validate configuration request"""
        
        params = request.params
        config_type = ConfigType(params["config_type"])
        data = params.get("data")
        file_path = params.get("file_path")
        
        # Load data if not provided
        if data is None:
            if file_path:
                load_result = await self.load_config(config_type, file_path, validate=False)
                if not load_result.success:
                    return MCPResponse(
                        success=False,
                        result=ConfigValidationResult(
                            valid=False,
                            config_type=config_type,
                            schema_version="unknown",
                            errors=load_result.errors,
                            validation_level=self.validation_level
                        ).dict()
                    )
                data = load_result.data
            else:
                # Try to find loaded configuration
                config_key = f"{config_type.value}:"
                matching_configs = [k for k in self.configurations.keys() if k.startswith(config_key)]
                if not matching_configs:
                    return MCPResponse(
                        success=False,
                        result=ConfigValidationResult(
                            valid=False,
                            config_type=config_type,
                            schema_version="unknown",
                            errors=["No configuration data provided or found"],
                            validation_level=self.validation_level
                        ).dict()
                    )
                data = self.configurations[matching_configs[0]]
        
        # Validate configuration
        validation_result = await self._validate_configuration(config_type, data)
        
        return MCPResponse(
            success=True,
            result=validation_result.dict()
        )
    
    async def _handle_get_config_value(self, request: MCPRequest) -> MCPResponse:
        """Handle get configuration value request"""
        
        params = request.params
        config_type = ConfigType(params["config_type"])
        path = params["path"]
        default = params.get("default")
        
        # Find configuration
        config_key = f"{config_type.value}:"
        matching_configs = [k for k in self.configurations.keys() if k.startswith(config_key)]
        
        if not matching_configs:
            return MCPResponse(
                success=True,
                result={"value": default}
            )
        
        data = self.configurations[matching_configs[0]]
        
        # Navigate path
        value = self._get_nested_value(data, path, default)
        
        return MCPResponse(
            success=True,
            result={"value": value}
        )
    
    async def _handle_set_config_value(self, request: MCPRequest) -> MCPResponse:
        """Handle set configuration value request"""
        
        params = request.params
        config_type = ConfigType(params["config_type"])
        path = params["path"]
        value = params["value"]
        create_backup = params.get("create_backup", True)
        
        # Find configuration
        config_key = f"{config_type.value}:"
        matching_configs = [k for k in self.configurations.keys() if k.startswith(config_key)]
        
        if not matching_configs:
            return MCPResponse(
                success=False,
                result={
                    "success": False,
                    "errors": [f"No configuration found for type: {config_type}"]
                }
            )
        
        config_key = matching_configs[0]
        data = self.configurations[config_key]
        
        # Create backup if requested
        if create_backup:
            file_path = Path(self.metadata[config_key].file_path)
            await self._create_backup(config_type, file_path)
        
        # Set nested value
        self._set_nested_value(data, path, value)
        
        # Save configuration
        file_path = self.metadata[config_key].file_path
        save_result = await self.save_config(config_type, data, file_path, create_backup=False)
        
        return MCPResponse(
            success=save_result,
            result={"success": save_result}
        )
    
    async def _handle_merge_config(self, request: MCPRequest) -> MCPResponse:
        """Handle merge configuration request"""
        
        params = request.params
        config_type = ConfigType(params["config_type"])
        updates = params["updates"]
        create_backup = params.get("create_backup", True)
        
        # Find configuration
        config_key = f"{config_type.value}:"
        matching_configs = [k for k in self.configurations.keys() if k.startswith(config_key)]
        
        if not matching_configs:
            return MCPResponse(
                success=False,
                result={
                    "success": False,
                    "errors": [f"No configuration found for type: {config_type}"]
                }
            )
        
        config_key = matching_configs[0]
        data = self.configurations[config_key]
        
        # Create backup if requested
        if create_backup:
            file_path = Path(self.metadata[config_key].file_path)
            await self._create_backup(config_type, file_path)
        
        # Merge updates
        self._deep_merge(data, updates)
        
        # Save configuration
        file_path = self.metadata[config_key].file_path
        save_result = await self.save_config(config_type, data, file_path, create_backup=False)
        
        return MCPResponse(
            success=save_result,
            result={"success": save_result}
        )
    
    async def _handle_list_configs(self, request: MCPRequest) -> MCPResponse:
        """Handle list configurations request"""
        
        configs = {}
        for key, metadata in self.metadata.items():
            configs[key] = metadata.dict()
        
        return MCPResponse(
            success=True,
            result={"configs": configs}
        )
    
    async def _handle_backup_config(self, request: MCPRequest) -> MCPResponse:
        """Handle backup configuration request"""
        
        params = request.params
        config_type = ConfigType(params["config_type"])
        backup_name = params.get("backup_name")
        
        # Find configuration
        config_key = f"{config_type.value}:"
        matching_configs = [k for k in self.configurations.keys() if k.startswith(config_key)]
        
        if not matching_configs:
            return MCPResponse(
                success=False,
                result={
                    "success": False,
                    "errors": [f"No configuration found for type: {config_type}"]
                }
            )
        
        config_key = matching_configs[0]
        file_path = Path(self.metadata[config_key].file_path)
        
        # Create backup
        backup_path = await self._create_backup(config_type, file_path, backup_name)
        
        return MCPResponse(
            success=True,
            result={"backup_path": str(backup_path)}
        )
    
    async def _handle_restore_config(self, request: MCPRequest) -> MCPResponse:
        """Handle restore configuration request"""
        
        params = request.params
        config_type = ConfigType(params["config_type"])
        backup_path = Path(params["backup_path"])
        
        if not backup_path.exists():
            return MCPResponse(
                success=False,
                result={
                    "success": False,
                    "errors": [f"Backup file not found: {backup_path}"]
                }
            )
        
        try:
            # Load backup
            with open(backup_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
            
            # Save as current configuration
            save_result = await self.save_config(config_type, data, create_backup=True)
            
            return MCPResponse(
                success=save_result,
                result={"success": save_result}
            )
            
        except Exception as e:
            return MCPResponse(
                success=False,
                result={
                    "success": False,
                    "errors": [f"Failed to restore configuration: {str(e)}"]
                }
            )
    
    async def _handle_format_yaml(self, request: MCPRequest) -> MCPResponse:
        """Handle format YAML request"""
        
        params = request.params
        data = params["data"]
        format_style = YAMLFormat(params.get("format_style", YAMLFormat.STANDARD))
        
        yaml_content = await self._format_yaml_content(data, format_style)
        
        return MCPResponse(
            success=True,
            result={"yaml_content": yaml_content}
        )
    
    async def _handle_get_schema(self, request: MCPRequest) -> MCPResponse:
        """Handle get schema request"""
        
        params = request.params
        config_type = ConfigType(params["config_type"])
        
        if config_type not in self.schemas:
            return MCPResponse(
                success=False,
                result={
                    "errors": [f"Schema not found for config type: {config_type}"]
                }
            )
        
        schema = self.schemas[config_type]
        
        return MCPResponse(
            success=True,
            result=schema.dict()
        )
    
    # Helper Methods
    
    def _get_default_config_path(self, config_type: ConfigType) -> Path:
        """Get default file path for configuration type"""
        
        filename_map = {
            ConfigType.VARIABLE_MAPPING: "variable-mapping.yaml",
            ConfigType.AGENT_EXECUTION_MANIFEST: "agent-execution-manifest.yaml",
            ConfigType.GUARDRAILS: "guardrails.yaml"
        }
        
        filename = filename_map.get(config_type, f"{config_type.value}.yaml")
        return self.config_directory / filename
    
    async def _validate_configuration(
        self,
        config_type: ConfigType,
        data: Dict[str, Any]
    ) -> ConfigValidationResult:
        """Validate configuration against schema"""
        
        result = ConfigValidationResult(
            valid=True,
            config_type=config_type,
            schema_version="1.0",
            validation_level=self.validation_level
        )
        
        # Get schema
        if config_type not in self.schemas:
            result.warnings.append(f"No schema available for {config_type}")
            return result
        
        schema = self.schemas[config_type]
        
        try:
            # JSON Schema validation
            validate(data, schema.json_schema)
            
            # Check required sections
            for section in schema.required_sections:
                if section not in data:
                    result.missing_sections.append(section)
                    result.errors.append(f"Missing required section: {section}")
            
            # Check for extra sections (warnings only)
            expected_sections = set(schema.required_sections + schema.optional_sections)
            actual_sections = set(data.keys())
            extra_sections = actual_sections - expected_sections
            
            for section in extra_sections:
                result.extra_sections.append(section)
                result.warnings.append(f"Unexpected section: {section}")
            
            # Custom validation rules
            for rule in schema.validation_rules:
                await self._apply_validation_rule(rule, data, result)
            
            # Set validity
            result.valid = len(result.errors) == 0
            
            # Calculate statistics
            result.statistics = {
                "total_sections": len(data),
                "required_sections_present": len(schema.required_sections) - len(result.missing_sections),
                "optional_sections_present": len([s for s in schema.optional_sections if s in data]),
                "extra_sections": len(result.extra_sections),
                "validation_rules_applied": len(schema.validation_rules)
            }
            
        except JSONSchemaValidationError as e:
            result.valid = False
            result.errors.append(f"Schema validation error: {e.message}")
        except Exception as e:
            result.valid = False
            result.errors.append(f"Validation error: {str(e)}")
        
        return result
    
    async def _apply_validation_rule(
        self,
        rule: str,
        data: Dict[str, Any],
        result: ConfigValidationResult
    ):
        """Apply custom validation rule"""
        
        # Custom validation rules for Verdant Aurelius configurations
        if rule == "stage_dependencies":
            await self._validate_stage_dependencies(data, result)
        elif rule == "variable_types":
            await self._validate_variable_types(data, result)
        elif rule == "guardrail_consistency":
            await self._validate_guardrail_consistency(data, result)
        elif rule == "prompt_templates":
            await self._validate_prompt_templates(data, result)
    
    async def _validate_stage_dependencies(
        self,
        data: Dict[str, Any],
        result: ConfigValidationResult
    ):
        """Validate stage dependencies"""
        
        if "stage_dependencies" not in data:
            return
        
        dependencies = data["stage_dependencies"]
        
        # Check for circular dependencies
        for stage, deps in dependencies.items():
            if "requires" in deps:
                if stage in deps["requires"]:
                    result.errors.append(f"Circular dependency detected in stage {stage}")
    
    async def _validate_variable_types(
        self,
        data: Dict[str, Any],
        result: ConfigValidationResult
    ):
        """Validate variable type definitions"""
        
        if "variables" not in data:
            return
        
        variables = data["variables"]
        
        for var_name, var_def in variables.items():
            if "type" not in var_def:
                result.errors.append(f"Variable {var_name} missing type definition")
            
            if "source" not in var_def:
                result.warnings.append(f"Variable {var_name} missing source definition")
    
    async def _validate_guardrail_consistency(
        self,
        data: Dict[str, Any],
        result: ConfigValidationResult
    ):
        """Validate guardrail consistency"""
        
        if "guardrails" not in data:
            return
        
        guardrails = data["guardrails"]
        
        # Check for conflicting rules
        brand_rules = guardrails.get("brand_consistency", {})
        content_rules = guardrails.get("content_quality", {})
        
        # Example: Check tone consistency
        if "tone" in brand_rules and "tone_requirements" in content_rules:
            brand_tone = brand_rules["tone"]
            content_tone = content_rules["tone_requirements"]
            
            if brand_tone != content_tone:
                result.warnings.append("Tone requirements inconsistent between brand and content rules")
    
    async def _validate_prompt_templates(
        self,
        data: Dict[str, Any],
        result: ConfigValidationResult
    ):
        """Validate prompt templates"""
        
        if "transmutations" not in data:
            return
        
        transmutations = data["transmutations"]
        
        for stage_name, stage_data in transmutations.items():
            if "prompts" not in stage_data:
                continue
            
            prompts = stage_data["prompts"]
            
            for prompt_name, prompt_data in prompts.items():
                if "template" not in prompt_data:
                    result.errors.append(f"Prompt {prompt_name} in {stage_name} missing template")
                
                if "variables" in prompt_data:
                    # Check if all variables are defined
                    template = prompt_data.get("template", "")
                    variables = prompt_data["variables"]
                    
                    # Simple check for template variables
                    for var in variables:
                        if f"{{{{{var}}}}}" not in template and f"{{{{ {var} }}}}" not in template:
                            result.warnings.append(f"Variable {var} not used in template for {prompt_name}")
    
    def _get_nested_value(self, data: Dict[str, Any], path: str, default: Any = None) -> Any:
        """Get nested value using dot notation path"""
        
        keys = path.split('.')
        current = data
        
        try:
            for key in keys:
                if isinstance(current, dict) and key in current:
                    current = current[key]
                elif isinstance(current, list) and key.isdigit():
                    current = current[int(key)]
                else:
                    return default
            
            return current
        except (KeyError, IndexError, TypeError):
            return default
    
    def _set_nested_value(self, data: Dict[str, Any], path: str, value: Any):
        """Set nested value using dot notation path"""
        
        keys = path.split('.')
        current = data
        
        for key in keys[:-1]:
            if key not in current:
                current[key] = {}
            current = current[key]
        
        current[keys[-1]] = value
    
    def _deep_merge(self, target: Dict[str, Any], source: Dict[str, Any]):
        """Deep merge source into target"""
        
        for key, value in source.items():
            if key in target and isinstance(target[key], dict) and isinstance(value, dict):
                self._deep_merge(target[key], value)
            else:
                target[key] = value
    
    async def _format_yaml_content(self, data: Dict[str, Any], format_style: YAMLFormat) -> str:
        """Format data as YAML content"""
        
        options = self.yaml_options.copy()
        
        if format_style == YAMLFormat.COMPACT:
            options.update({
                "default_flow_style": True,
                "width": 80
            })
        elif format_style == YAMLFormat.EXPANDED:
            options.update({
                "indent": 4,
                "width": 160
            })
        
        return yaml.dump(data, **options)
    
    def _calculate_checksum(self, content: str) -> str:
        """Calculate checksum for content"""
        import hashlib
        return hashlib.md5(content.encode('utf-8')).hexdigest()
    
    async def _create_backup(
        self,
        config_type: ConfigType,
        file_path: Path,
        backup_name: Optional[str] = None
    ) -> Path:
        """Create backup of configuration file"""
        
        if not self.auto_backup:
            return file_path
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        if backup_name:
            backup_filename = f"{config_type.value}_{backup_name}.yaml"
        else:
            backup_filename = f"{config_type.value}_{timestamp}.yaml"
        
        backup_path = self.backup_directory / backup_filename
        
        # Copy file
        import shutil
        shutil.copy2(file_path, backup_path)
        
        self.logger.info(f"Created backup: {backup_path}")
        
        return backup_path
    
    async def _load_schemas(self):
        """Load configuration schemas"""
        
        # Variable Mapping Schema
        variable_mapping_schema = ConfigSchema(
            schema_id="variable_mapping_v1",
            name="Variable Mapping Configuration",
            description="Schema for variable-mapping.yaml",
            config_type=ConfigType.VARIABLE_MAPPING,
            json_schema={
                "type": "object",
                "required": ["global_config", "variable_categories", "stage_dependencies", "variables"],
                "properties": {
                    "global_config": {"type": "object"},
                    "variable_categories": {"type": "object"},
                    "stage_dependencies": {"type": "object"},
                    "variables": {"type": "object"}
                }
            },
            required_sections=["global_config", "variable_categories", "stage_dependencies", "variables"],
            optional_sections=["validation_rules", "data_types", "error_messages"],
            validation_rules=["stage_dependencies", "variable_types"]
        )
        
        self.schemas[ConfigType.VARIABLE_MAPPING] = variable_mapping_schema
        
        # Agent Execution Manifest Schema
        manifest_schema = ConfigSchema(
            schema_id="agent_execution_manifest_v1",
            name="Agent Execution Manifest Configuration",
            description="Schema for agent-execution-manifest.yaml",
            config_type=ConfigType.AGENT_EXECUTION_MANIFEST,
            json_schema={
                "type": "object",
                "required": ["global_config", "model_configs", "transmutations"],
                "properties": {
                    "global_config": {"type": "object"},
                    "model_configs": {"type": "object"},
                    "transmutations": {"type": "object"}
                }
            },
            required_sections=["global_config", "model_configs", "transmutations"],
            optional_sections=["context_inheritance", "validation_gates"],
            validation_rules=["prompt_templates"]
        )
        
        self.schemas[ConfigType.AGENT_EXECUTION_MANIFEST] = manifest_schema
        
        # Guardrails Schema
        guardrails_schema = ConfigSchema(
            schema_id="guardrails_v1",
            name="Guardrails Configuration",
            description="Schema for guardrails.yaml",
            config_type=ConfigType.GUARDRAILS,
            json_schema={
                "type": "object",
                "required": ["global_config", "brand_consistency", "content_quality"],
                "properties": {
                    "global_config": {"type": "object"},
                    "brand_consistency": {"type": "object"},
                    "content_quality": {"type": "object"}
                }
            },
            required_sections=["global_config", "brand_consistency", "content_quality"],
            optional_sections=["platform_specific", "gramax_constraints", "stage_specific"],
            validation_rules=["guardrail_consistency"]
        )
        
        self.schemas[ConfigType.GUARDRAILS] = guardrails_schema
        
        self.logger.info(f"Loaded {len(self.schemas)} configuration schemas")
    
    async def _load_configurations(self):
        """Load existing configurations from directory"""
        
        for config_type in ConfigType:
            if config_type == ConfigType.CUSTOM:
                continue
            
            config_path = self._get_default_config_path(config_type)
            
            if config_path.exists():
                try:
                    result = await self.load_config(config_type, str(config_path))
                    if result.success:
                        self.logger.info(f"Loaded {config_type.value} configuration")
                    else:
                        self.logger.warning(f"Failed to load {config_type.value}: {result.errors}")
                except Exception as e:
                    self.logger.warning(f"Error loading {config_type.value}: {str(e)}")


# Enable forward references for Pydantic models
ConfigValidationResult.model_rebuild()
YAMLParseResult.model_rebuild()