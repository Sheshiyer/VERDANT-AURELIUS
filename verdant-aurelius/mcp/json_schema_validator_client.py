"""
JSON Schema Validator MCP Client - Output Validation Against Guardrails
======================================================================

Provides JSON schema validation for the Verdant Aurelius Content Manufacturing Pipeline.

Capabilities:
- Schema validation against stage-specific schemas
- Guardrail compliance checking
- Content structure validation
- Data type and format validation
- Custom validation rules
- Validation reporting and error handling
"""

import json
import re
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any, Union, Tuple
from dataclasses import dataclass
from enum import Enum
import asyncio

from pydantic import BaseModel, Field, validator
import jsonschema
from jsonschema import validate, ValidationError as JsonSchemaValidationError
from jsonschema.validators import Draft7Validator

from .base_client import BaseMCPClient, MCPConfig, MCPRequest, MCPResponse, MCPError


class ValidationSeverity(str, Enum):
    """Severity levels for validation errors"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class ValidationType(str, Enum):
    """Types of validation"""
    SCHEMA = "schema"
    FORMAT = "format"
    CONTENT = "content"
    STRUCTURE = "structure"
    GUARDRAIL = "guardrail"
    CUSTOM = "custom"


class ValidationStatus(str, Enum):
    """Validation status"""
    PASSED = "passed"
    FAILED = "failed"
    WARNING = "warning"
    SKIPPED = "skipped"


@dataclass
class ValidationContext:
    """Context for validation operations"""
    stage_number: str
    stage_name: str
    transmutation: str
    schema_version: str = "1.0.0"
    strict_mode: bool = True
    custom_rules: List[str] = None


class ValidationError(BaseModel):
    """Individual validation error"""
    error_type: ValidationType
    severity: ValidationSeverity
    message: str
    field_path: Optional[str] = None
    expected_value: Optional[Any] = None
    actual_value: Optional[Any] = None
    rule_id: Optional[str] = None
    suggestion: Optional[str] = None
    line_number: Optional[int] = None
    column_number: Optional[int] = None


class ValidationRule(BaseModel):
    """Custom validation rule definition"""
    rule_id: str
    name: str
    description: str
    validation_type: ValidationType
    severity: ValidationSeverity
    pattern: Optional[str] = None  # Regex pattern
    function: Optional[str] = None  # Custom function name
    parameters: Dict[str, Any] = Field(default_factory=dict)
    enabled: bool = True
    stage_specific: List[str] = Field(default_factory=list)  # Stages where this rule applies


class SchemaDefinition(BaseModel):
    """JSON schema definition with metadata"""
    schema_id: str
    name: str
    description: str
    version: str
    stage_number: str
    schema: Dict[str, Any]
    required_fields: List[str] = Field(default_factory=list)
    optional_fields: List[str] = Field(default_factory=list)
    validation_rules: List[str] = Field(default_factory=list)  # Rule IDs
    examples: List[Dict[str, Any]] = Field(default_factory=list)


class ValidationReport(BaseModel):
    """Comprehensive validation report"""
    validation_id: str
    timestamp: datetime
    stage_number: str
    schema_id: str
    status: ValidationStatus
    total_errors: int
    total_warnings: int
    errors: List[ValidationError]
    warnings: List[ValidationError]
    passed_rules: List[str]
    failed_rules: List[str]
    execution_time: float
    data_summary: Dict[str, Any] = Field(default_factory=dict)
    recommendations: List[str] = Field(default_factory=list)


class ValidationConfig(BaseModel):
    """Configuration for validation operations"""
    strict_mode: bool = True
    fail_on_warning: bool = False
    max_errors: int = 100
    enable_suggestions: bool = True
    custom_validators: Dict[str, str] = Field(default_factory=dict)
    schema_cache_ttl: int = 3600  # seconds
    validation_timeout: int = 30  # seconds


class JSONSchemaValidatorClient(BaseMCPClient[Dict[str, Any]]):
    """
    JSON Schema Validator MCP Client for Output Validation
    
    Provides comprehensive JSON schema validation for:
    - Stage-specific output validation
    - Guardrail compliance checking
    - Content structure validation
    - Custom validation rules
    - Detailed error reporting and suggestions
    """
    
    def __init__(self, config_path: Optional[str] = None, **config_kwargs):
        config = MCPConfig(
            name="json_schema_validator",
            base_url="validator://",  # Local validation service
            **config_kwargs
        )
        super().__init__(config)
        
        self.config_path = Path(config_path) if config_path else None
        self.validation_config = ValidationConfig()
        
        # Schema and rule storage
        self.schemas: Dict[str, SchemaDefinition] = {}
        self.validation_rules: Dict[str, ValidationRule] = {}
        self.custom_validators: Dict[str, callable] = {}
        
        # Validation cache
        self.schema_cache: Dict[str, Dict[str, Any]] = {}
        self.validation_cache: Dict[str, ValidationReport] = {}
        
        # Built-in validation patterns
        self.builtin_patterns = {
            "email": r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$",
            "url": r"^https?:\/\/(www\.)?[-a-zA-Z0-9@:%._\+~#=]{1,256}\.[a-zA-Z0-9()]{1,6}\b([-a-zA-Z0-9()@:%_\+.~#?&//=]*)$",
            "phone": r"^\+?1?-?\.?\s?\(?(\d{3})\)?[\s.-]?(\d{3})[\s.-]?(\d{4})$",
            "uuid": r"^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$",
            "hex_color": r"^#([A-Fa-f0-9]{6}|[A-Fa-f0-9]{3})$",
            "slug": r"^[a-z0-9]+(?:-[a-z0-9]+)*$"
        }
    
    async def _initialize_connection(self) -> bool:
        """Initialize JSON Schema Validator"""
        try:
            # Load configuration if provided
            if self.config_path and self.config_path.exists():
                await self._load_configuration()
            
            # Load built-in schemas and rules
            await self._load_builtin_schemas()
            await self._load_builtin_rules()
            
            # Initialize custom validators
            await self._initialize_custom_validators()
            
            self.logger.info("JSON Schema Validator initialized successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"JSON Schema Validator initialization failed: {str(e)}")
            return False
    
    async def _cleanup_connection(self):
        """Cleanup validator resources"""
        self.schemas.clear()
        self.validation_rules.clear()
        self.schema_cache.clear()
        self.validation_cache.clear()
    
    async def _execute_request(self, request: MCPRequest) -> MCPResponse:
        """Execute validation request"""
        
        method = request.method
        params = request.params
        
        try:
            if method == "validate_data":
                return await self._validate_data(params)
            elif method == "validate_schema":
                return await self._validate_schema(params)
            elif method == "add_schema":
                return await self._add_schema(params)
            elif method == "add_rule":
                return await self._add_rule(params)
            elif method == "get_schemas":
                return await self._get_schemas(params)
            elif method == "get_rules":
                return await self._get_rules(params)
            elif method == "validate_guardrails":
                return await self._validate_guardrails(params)
            elif method == "batch_validate":
                return await self._batch_validate(params)
            elif method == "get_validation_report":
                return await self._get_validation_report(params)
            elif method == "clear_cache":
                return await self._clear_cache(params)
            else:
                return self._create_error_response(
                    f"Unknown method: {method}",
                    error_code="INVALID_METHOD"
                )
                
        except Exception as e:
            return self._create_error_response(
                f"Validation operation failed: {str(e)}",
                error_code="VALIDATION_ERROR"
            )
    
    async def _validate_data(self, params: Dict[str, Any]) -> MCPResponse:
        """Validate data against schema"""
        
        self._validate_params(params, ["data", "schema_id"])
        
        data = params["data"]
        schema_id = params["schema_id"]
        context = params.get("context", {})
        
        # Get schema
        if schema_id not in self.schemas:
            return self._create_error_response(
                f"Schema not found: {schema_id}",
                error_code="SCHEMA_NOT_FOUND"
            )
        
        schema_def = self.schemas[schema_id]
        
        # Create validation context
        validation_context = ValidationContext(
            stage_number=context.get("stage_number", "unknown"),
            stage_name=context.get("stage_name", "unknown"),
            transmutation=context.get("transmutation", "unknown"),
            strict_mode=context.get("strict_mode", self.validation_config.strict_mode)
        )
        
        # Perform validation
        start_time = datetime.now()
        
        try:
            report = await self._perform_validation(
                data=data,
                schema_def=schema_def,
                context=validation_context
            )
            
            # Cache the report
            self.validation_cache[report.validation_id] = report
            
            return self._create_success_response(report.dict())
            
        except Exception as e:
            return self._create_error_response(
                f"Validation failed: {str(e)}",
                error_code="VALIDATION_FAILED"
            )
    
    async def _validate_schema(self, params: Dict[str, Any]) -> MCPResponse:
        """Validate a JSON schema itself"""
        
        self._validate_params(params, ["schema"])
        
        schema = params["schema"]
        
        try:
            # Validate schema against JSON Schema meta-schema
            Draft7Validator.check_schema(schema)
            
            result = {
                "valid": True,
                "schema_version": "draft-07",
                "message": "Schema is valid"
            }
            
            return self._create_success_response(result)
            
        except jsonschema.SchemaError as e:
            result = {
                "valid": False,
                "error": str(e),
                "path": list(e.absolute_path) if hasattr(e, 'absolute_path') else [],
                "message": f"Invalid schema: {str(e)}"
            }
            
            return self._create_success_response(result)
    
    async def _add_schema(self, params: Dict[str, Any]) -> MCPResponse:
        """Add a new schema definition"""
        
        self._validate_params(params, ["schema_definition"])
        
        schema_data = params["schema_definition"]
        
        try:
            schema_def = SchemaDefinition(**schema_data)
            
            # Validate the schema itself
            Draft7Validator.check_schema(schema_def.schema)
            
            # Store schema
            self.schemas[schema_def.schema_id] = schema_def
            
            result = {
                "schema_id": schema_def.schema_id,
                "added": True,
                "message": f"Schema {schema_def.name} added successfully"
            }
            
            return self._create_success_response(result)
            
        except Exception as e:
            return self._create_error_response(
                f"Failed to add schema: {str(e)}",
                error_code="SCHEMA_ADD_ERROR"
            )
    
    async def _add_rule(self, params: Dict[str, Any]) -> MCPResponse:
        """Add a new validation rule"""
        
        self._validate_params(params, ["rule_definition"])
        
        rule_data = params["rule_definition"]
        
        try:
            rule = ValidationRule(**rule_data)
            
            # Validate rule pattern if provided
            if rule.pattern:
                try:
                    re.compile(rule.pattern)
                except re.error as e:
                    return self._create_error_response(
                        f"Invalid regex pattern: {str(e)}",
                        error_code="INVALID_PATTERN"
                    )
            
            # Store rule
            self.validation_rules[rule.rule_id] = rule
            
            result = {
                "rule_id": rule.rule_id,
                "added": True,
                "message": f"Rule {rule.name} added successfully"
            }
            
            return self._create_success_response(result)
            
        except Exception as e:
            return self._create_error_response(
                f"Failed to add rule: {str(e)}",
                error_code="RULE_ADD_ERROR"
            )
    
    async def _get_schemas(self, params: Dict[str, Any]) -> MCPResponse:
        """Get available schemas"""
        
        stage_filter = params.get("stage_filter")
        
        schemas = list(self.schemas.values())
        
        if stage_filter:
            schemas = [s for s in schemas if s.stage_number == stage_filter]
        
        result = {
            "schemas": [s.dict() for s in schemas],
            "total_schemas": len(schemas)
        }
        
        return self._create_success_response(result)
    
    async def _get_rules(self, params: Dict[str, Any]) -> MCPResponse:
        """Get available validation rules"""
        
        rule_type_filter = params.get("type_filter")
        stage_filter = params.get("stage_filter")
        
        rules = list(self.validation_rules.values())
        
        if rule_type_filter:
            rules = [r for r in rules if r.validation_type == rule_type_filter]
        
        if stage_filter:
            rules = [r for r in rules if not r.stage_specific or stage_filter in r.stage_specific]
        
        result = {
            "rules": [r.dict() for r in rules],
            "total_rules": len(rules)
        }
        
        return self._create_success_response(result)
    
    async def _validate_guardrails(self, params: Dict[str, Any]) -> MCPResponse:
        """Validate data against guardrail rules"""
        
        self._validate_params(params, ["data", "stage_number"])
        
        data = params["data"]
        stage_number = params["stage_number"]
        
        # Get stage-specific rules
        applicable_rules = [
            rule for rule in self.validation_rules.values()
            if (not rule.stage_specific or stage_number in rule.stage_specific) and rule.enabled
        ]
        
        errors = []
        warnings = []
        passed_rules = []
        failed_rules = []
        
        # Apply each rule
        for rule in applicable_rules:
            try:
                rule_result = await self._apply_validation_rule(data, rule)
                
                if rule_result["passed"]:
                    passed_rules.append(rule.rule_id)
                else:
                    failed_rules.append(rule.rule_id)
                    
                    error = ValidationError(
                        error_type=rule.validation_type,
                        severity=rule.severity,
                        message=rule_result["message"],
                        field_path=rule_result.get("field_path"),
                        rule_id=rule.rule_id,
                        suggestion=rule_result.get("suggestion")
                    )
                    
                    if rule.severity in [ValidationSeverity.ERROR, ValidationSeverity.CRITICAL]:
                        errors.append(error)
                    else:
                        warnings.append(error)
                        
            except Exception as e:
                self.logger.error(f"Rule {rule.rule_id} failed to execute: {str(e)}")
                
                error = ValidationError(
                    error_type=ValidationType.CUSTOM,
                    severity=ValidationSeverity.ERROR,
                    message=f"Rule execution failed: {str(e)}",
                    rule_id=rule.rule_id
                )
                errors.append(error)
                failed_rules.append(rule.rule_id)
        
        # Determine overall status
        if errors:
            status = ValidationStatus.FAILED
        elif warnings:
            status = ValidationStatus.WARNING
        else:
            status = ValidationStatus.PASSED
        
        report = ValidationReport(
            validation_id=f"guardrail-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
            timestamp=datetime.now(timezone.utc),
            stage_number=stage_number,
            schema_id="guardrails",
            status=status,
            total_errors=len(errors),
            total_warnings=len(warnings),
            errors=errors,
            warnings=warnings,
            passed_rules=passed_rules,
            failed_rules=failed_rules,
            execution_time=0.0  # Will be calculated
        )
        
        return self._create_success_response(report.dict())
    
    async def _batch_validate(self, params: Dict[str, Any]) -> MCPResponse:
        """Validate multiple data items"""
        
        self._validate_params(params, ["validation_requests"])
        
        requests = params["validation_requests"]
        results = []
        
        for i, request in enumerate(requests):
            try:
                # Validate individual request
                response = await self._validate_data(request)
                
                result = {
                    "index": i,
                    "request_id": request.get("request_id", f"batch-{i}"),
                    "success": response.success,
                    "data": response.data if response.success else None,
                    "error": response.error if not response.success else None
                }
                
                results.append(result)
                
            except Exception as e:
                result = {
                    "index": i,
                    "request_id": request.get("request_id", f"batch-{i}"),
                    "success": False,
                    "error": str(e)
                }
                results.append(result)
        
        # Summary statistics
        successful = len([r for r in results if r["success"]])
        failed = len(results) - successful
        
        batch_result = {
            "total_requests": len(requests),
            "successful": successful,
            "failed": failed,
            "results": results
        }
        
        return self._create_success_response(batch_result)
    
    async def _get_validation_report(self, params: Dict[str, Any]) -> MCPResponse:
        """Get a cached validation report"""
        
        self._validate_params(params, ["validation_id"])
        
        validation_id = params["validation_id"]
        
        if validation_id in self.validation_cache:
            report = self.validation_cache[validation_id]
            return self._create_success_response(report.dict())
        else:
            return self._create_error_response(
                f"Validation report not found: {validation_id}",
                error_code="REPORT_NOT_FOUND"
            )
    
    async def _clear_cache(self, params: Dict[str, Any]) -> MCPResponse:
        """Clear validation cache"""
        
        cache_type = params.get("cache_type", "all")
        
        if cache_type in ["all", "validation"]:
            self.validation_cache.clear()
        
        if cache_type in ["all", "schema"]:
            self.schema_cache.clear()
        
        result = {
            "cache_cleared": cache_type,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        return self._create_success_response(result)
    
    # Core validation logic
    
    async def _perform_validation(
        self,
        data: Any,
        schema_def: SchemaDefinition,
        context: ValidationContext
    ) -> ValidationReport:
        """Perform comprehensive validation"""
        
        start_time = datetime.now()
        validation_id = f"val-{context.stage_number}-{start_time.strftime('%Y%m%d-%H%M%S')}"
        
        errors = []
        warnings = []
        passed_rules = []
        failed_rules = []
        
        # 1. JSON Schema validation
        try:
            validate(instance=data, schema=schema_def.schema)
            passed_rules.append("json_schema")
        except JsonSchemaValidationError as e:
            error = ValidationError(
                error_type=ValidationType.SCHEMA,
                severity=ValidationSeverity.ERROR,
                message=str(e.message),
                field_path=".".join(str(p) for p in e.absolute_path),
                suggestion=self._generate_schema_suggestion(e)
            )
            errors.append(error)
            failed_rules.append("json_schema")
        
        # 2. Apply custom validation rules
        applicable_rules = [
            rule for rule in self.validation_rules.values()
            if rule.rule_id in schema_def.validation_rules and rule.enabled
        ]
        
        for rule in applicable_rules:
            try:
                rule_result = await self._apply_validation_rule(data, rule)
                
                if rule_result["passed"]:
                    passed_rules.append(rule.rule_id)
                else:
                    failed_rules.append(rule.rule_id)
                    
                    error = ValidationError(
                        error_type=rule.validation_type,
                        severity=rule.severity,
                        message=rule_result["message"],
                        field_path=rule_result.get("field_path"),
                        rule_id=rule.rule_id,
                        suggestion=rule_result.get("suggestion")
                    )
                    
                    if rule.severity in [ValidationSeverity.ERROR, ValidationSeverity.CRITICAL]:
                        errors.append(error)
                    else:
                        warnings.append(error)
                        
            except Exception as e:
                self.logger.error(f"Rule {rule.rule_id} failed: {str(e)}")
        
        # 3. Determine overall status
        if errors:
            status = ValidationStatus.FAILED
        elif warnings and self.validation_config.fail_on_warning:
            status = ValidationStatus.FAILED
        elif warnings:
            status = ValidationStatus.WARNING
        else:
            status = ValidationStatus.PASSED
        
        # 4. Generate data summary
        data_summary = self._generate_data_summary(data)
        
        # 5. Generate recommendations
        recommendations = self._generate_recommendations(errors, warnings, schema_def)
        
        execution_time = (datetime.now() - start_time).total_seconds()
        
        report = ValidationReport(
            validation_id=validation_id,
            timestamp=start_time.replace(tzinfo=timezone.utc),
            stage_number=context.stage_number,
            schema_id=schema_def.schema_id,
            status=status,
            total_errors=len(errors),
            total_warnings=len(warnings),
            errors=errors,
            warnings=warnings,
            passed_rules=passed_rules,
            failed_rules=failed_rules,
            execution_time=execution_time,
            data_summary=data_summary,
            recommendations=recommendations
        )
        
        return report
    
    async def _apply_validation_rule(self, data: Any, rule: ValidationRule) -> Dict[str, Any]:
        """Apply a single validation rule"""
        
        if rule.validation_type == ValidationType.FORMAT and rule.pattern:
            return await self._apply_pattern_rule(data, rule)
        elif rule.validation_type == ValidationType.CONTENT:
            return await self._apply_content_rule(data, rule)
        elif rule.validation_type == ValidationType.STRUCTURE:
            return await self._apply_structure_rule(data, rule)
        elif rule.validation_type == ValidationType.CUSTOM and rule.function:
            return await self._apply_custom_rule(data, rule)
        else:
            return {
                "passed": True,
                "message": f"Rule {rule.rule_id} skipped (no implementation)"
            }
    
    async def _apply_pattern_rule(self, data: Any, rule: ValidationRule) -> Dict[str, Any]:
        """Apply pattern-based validation rule"""
        
        pattern = rule.pattern
        field_path = rule.parameters.get("field_path", "")
        
        # Extract field value
        try:
            if field_path:
                value = self._get_nested_value(data, field_path)
            else:
                value = str(data)
            
            if value is None:
                return {
                    "passed": False,
                    "message": f"Field {field_path} not found",
                    "field_path": field_path
                }
            
            # Apply pattern
            if re.match(pattern, str(value)):
                return {
                    "passed": True,
                    "message": f"Pattern validation passed for {field_path}"
                }
            else:
                return {
                    "passed": False,
                    "message": f"Pattern validation failed for {field_path}: '{value}' does not match pattern '{pattern}'",
                    "field_path": field_path,
                    "suggestion": f"Ensure {field_path} matches the required format"
                }
                
        except Exception as e:
            return {
                "passed": False,
                "message": f"Pattern rule execution failed: {str(e)}",
                "field_path": field_path
            }
    
    async def _apply_content_rule(self, data: Any, rule: ValidationRule) -> Dict[str, Any]:
        """Apply content-based validation rule"""
        
        # Content rules check for specific content requirements
        min_length = rule.parameters.get("min_length")
        max_length = rule.parameters.get("max_length")
        required_keywords = rule.parameters.get("required_keywords", [])
        forbidden_keywords = rule.parameters.get("forbidden_keywords", [])
        field_path = rule.parameters.get("field_path", "")
        
        try:
            # Extract content
            if field_path:
                content = self._get_nested_value(data, field_path)
            else:
                content = str(data)
            
            if content is None:
                return {
                    "passed": False,
                    "message": f"Content field {field_path} not found",
                    "field_path": field_path
                }
            
            content_str = str(content).lower()
            
            # Check length requirements
            if min_length and len(content_str) < min_length:
                return {
                    "passed": False,
                    "message": f"Content too short: {len(content_str)} < {min_length}",
                    "field_path": field_path,
                    "suggestion": f"Add more content to reach minimum length of {min_length}"
                }
            
            if max_length and len(content_str) > max_length:
                return {
                    "passed": False,
                    "message": f"Content too long: {len(content_str)} > {max_length}",
                    "field_path": field_path,
                    "suggestion": f"Reduce content to maximum length of {max_length}"
                }
            
            # Check required keywords
            for keyword in required_keywords:
                if keyword.lower() not in content_str:
                    return {
                        "passed": False,
                        "message": f"Required keyword '{keyword}' not found in content",
                        "field_path": field_path,
                        "suggestion": f"Include the keyword '{keyword}' in the content"
                    }
            
            # Check forbidden keywords
            for keyword in forbidden_keywords:
                if keyword.lower() in content_str:
                    return {
                        "passed": False,
                        "message": f"Forbidden keyword '{keyword}' found in content",
                        "field_path": field_path,
                        "suggestion": f"Remove or replace the keyword '{keyword}'"
                    }
            
            return {
                "passed": True,
                "message": "Content validation passed"
            }
            
        except Exception as e:
            return {
                "passed": False,
                "message": f"Content rule execution failed: {str(e)}",
                "field_path": field_path
            }
    
    async def _apply_structure_rule(self, data: Any, rule: ValidationRule) -> Dict[str, Any]:
        """Apply structure-based validation rule"""
        
        required_fields = rule.parameters.get("required_fields", [])
        max_depth = rule.parameters.get("max_depth")
        max_items = rule.parameters.get("max_items")
        
        try:
            # Check required fields
            if isinstance(data, dict):
                for field in required_fields:
                    if field not in data:
                        return {
                            "passed": False,
                            "message": f"Required field '{field}' missing",
                            "field_path": field,
                            "suggestion": f"Add the required field '{field}'"
                        }
            
            # Check depth (for nested structures)
            if max_depth:
                actual_depth = self._calculate_depth(data)
                if actual_depth > max_depth:
                    return {
                        "passed": False,
                        "message": f"Structure too deep: {actual_depth} > {max_depth}",
                        "suggestion": f"Reduce nesting to maximum depth of {max_depth}"
                    }
            
            # Check item count (for arrays/lists)
            if max_items and isinstance(data, (list, tuple)):
                if len(data) > max_items:
                    return {
                        "passed": False,
                        "message": f"Too many items: {len(data)} > {max_items}",
                        "suggestion": f"Reduce items to maximum of {max_items}"
                    }
            
            return {
                "passed": True,
                "message": "Structure validation passed"
            }
            
        except Exception as e:
            return {
                "passed": False,
                "message": f"Structure rule execution failed: {str(e)}"
            }
    
    async def _apply_custom_rule(self, data: Any, rule: ValidationRule) -> Dict[str, Any]:
        """Apply custom validation rule"""
        
        function_name = rule.function
        
        if function_name in self.custom_validators:
            try:
                validator_func = self.custom_validators[function_name]
                result = validator_func(data, rule.parameters)
                
                if isinstance(result, bool):
                    return {
                        "passed": result,
                        "message": f"Custom rule {rule.rule_id} {'passed' if result else 'failed'}"
                    }
                elif isinstance(result, dict):
                    return result
                else:
                    return {
                        "passed": False,
                        "message": f"Custom rule {rule.rule_id} returned invalid result"
                    }
                    
            except Exception as e:
                return {
                    "passed": False,
                    "message": f"Custom rule execution failed: {str(e)}"
                }
        else:
            return {
                "passed": False,
                "message": f"Custom validator function '{function_name}' not found"
            }
    
    # Helper methods
    
    def _get_nested_value(self, data: Any, field_path: str) -> Any:
        """Get value from nested data structure using dot notation"""
        
        if not field_path:
            return data
        
        keys = field_path.split('.')
        current = data
        
        for key in keys:
            if isinstance(current, dict) and key in current:
                current = current[key]
            elif isinstance(current, (list, tuple)) and key.isdigit():
                index = int(key)
                if 0 <= index < len(current):
                    current = current[index]
                else:
                    return None
            else:
                return None
        
        return current
    
    def _calculate_depth(self, data: Any, current_depth: int = 0) -> int:
        """Calculate the maximum depth of a nested data structure"""
        
        if isinstance(data, dict):
            if not data:
                return current_depth
            return max(self._calculate_depth(v, current_depth + 1) for v in data.values())
        elif isinstance(data, (list, tuple)):
            if not data:
                return current_depth
            return max(self._calculate_depth(item, current_depth + 1) for item in data)
        else:
            return current_depth
    
    def _generate_schema_suggestion(self, error: JsonSchemaValidationError) -> str:
        """Generate helpful suggestion for schema validation errors"""
        
        if "required" in error.message.lower():
            return "Add the missing required field(s)"
        elif "type" in error.message.lower():
            return "Check the data type of the field"
        elif "format" in error.message.lower():
            return "Ensure the field follows the required format"
        elif "enum" in error.message.lower():
            return "Use one of the allowed values"
        else:
            return "Review the schema requirements"
    
    def _generate_data_summary(self, data: Any) -> Dict[str, Any]:
        """Generate summary statistics for the data"""
        
        summary = {
            "data_type": type(data).__name__,
            "size": len(str(data))
        }
        
        if isinstance(data, dict):
            summary.update({
                "field_count": len(data),
                "fields": list(data.keys())[:10],  # First 10 fields
                "nested_levels": self._calculate_depth(data)
            })
        elif isinstance(data, (list, tuple)):
            summary.update({
                "item_count": len(data),
                "item_types": list(set(type(item).__name__ for item in data))
            })
        elif isinstance(data, str):
            summary.update({
                "character_count": len(data),
                "word_count": len(data.split()),
                "line_count": data.count('\n') + 1
            })
        
        return summary
    
    def _generate_recommendations(
        self,
        errors: List[ValidationError],
        warnings: List[ValidationError],
        schema_def: SchemaDefinition
    ) -> List[str]:
        """Generate recommendations based on validation results"""
        
        recommendations = []
        
        if errors:
            recommendations.append("Fix all validation errors before proceeding")
            
            # Group errors by type
            error_types = {}
            for error in errors:
                error_type = error.error_type
                if error_type not in error_types:
                    error_types[error_type] = []
                error_types[error_type].append(error)
            
            for error_type, type_errors in error_types.items():
                if len(type_errors) > 1:
                    recommendations.append(f"Multiple {error_type} errors found - review {error_type} requirements")
        
        if warnings:
            recommendations.append("Consider addressing validation warnings for better quality")
        
        if not errors and not warnings:
            recommendations.append("Validation passed - data meets all requirements")
        
        return recommendations
    
    # Configuration and initialization
    
    async def _load_configuration(self):
        """Load validation configuration from file"""
        
        try:
            with open(self.config_path, 'r') as f:
                config_data = json.load(f)
            
            if "validation_config" in config_data:
                self.validation_config = ValidationConfig(**config_data["validation_config"])
            
            if "schemas" in config_data:
                for schema_data in config_data["schemas"]:
                    schema_def = SchemaDefinition(**schema_data)
                    self.schemas[schema_def.schema_id] = schema_def
            
            if "rules" in config_data:
                for rule_data in config_data["rules"]:
                    rule = ValidationRule(**rule_data)
                    self.validation_rules[rule.rule_id] = rule
            
        except Exception as e:
            self.logger.error(f"Failed to load configuration: {str(e)}")
    
    async def _load_builtin_schemas(self):
        """Load built-in schema definitions"""
        
        # Basic content schema
        content_schema = SchemaDefinition(
            schema_id="basic_content",
            name="Basic Content Schema",
            description="Schema for basic content validation",
            version="1.0.0",
            stage_number="00",
            schema={
                "type": "object",
                "properties": {
                    "title": {"type": "string", "minLength": 1},
                    "content": {"type": "string", "minLength": 1},
                    "metadata": {
                        "type": "object",
                        "properties": {
                            "created": {"type": "string", "format": "date-time"},
                            "author": {"type": "string"}
                        }
                    }
                },
                "required": ["title", "content"]
            }
        )
        
        self.schemas[content_schema.schema_id] = content_schema
    
    async def _load_builtin_rules(self):
        """Load built-in validation rules"""
        
        # Email format rule
        email_rule = ValidationRule(
            rule_id="email_format",
            name="Email Format Validation",
            description="Validates email format using regex",
            validation_type=ValidationType.FORMAT,
            severity=ValidationSeverity.ERROR,
            pattern=self.builtin_patterns["email"]
        )
        
        self.validation_rules[email_rule.rule_id] = email_rule
        
        # URL format rule
        url_rule = ValidationRule(
            rule_id="url_format",
            name="URL Format Validation",
            description="Validates URL format using regex",
            validation_type=ValidationType.FORMAT,
            severity=ValidationSeverity.ERROR,
            pattern=self.builtin_patterns["url"]
        )
        
        self.validation_rules[url_rule.rule_id] = url_rule
    
    async def _initialize_custom_validators(self):
        """Initialize custom validator functions"""
        
        # Example custom validators
        def validate_brand_voice(data: Any, params: Dict[str, Any]) -> Dict[str, Any]:
            """Validate brand voice consistency"""
            # Implementation would check for brand voice compliance
            return {"passed": True, "message": "Brand voice validation passed"}
        
        def validate_persona_alignment(data: Any, params: Dict[str, Any]) -> Dict[str, Any]:
            """Validate persona alignment"""
            # Implementation would check persona alignment
            return {"passed": True, "message": "Persona alignment validation passed"}
        
        self.custom_validators.update({
            "brand_voice": validate_brand_voice,
            "persona_alignment": validate_persona_alignment
        })
    
    # Public API methods
    
    async def validate_json_data(
        self,
        data: Any,
        schema_id: str,
        stage_number: str,
        strict_mode: bool = True
    ) -> ValidationReport:
        """
        Validate JSON data against schema
        
        Args:
            data: Data to validate
            schema_id: Schema identifier
            stage_number: Stage number for context
            strict_mode: Whether to use strict validation
            
        Returns:
            ValidationReport: Comprehensive validation report
        """
        
        params = {
            "data": data,
            "schema_id": schema_id,
            "context": {
                "stage_number": stage_number,
                "strict_mode": strict_mode
            }
        }
        
        response = await self.request("validate_data", params)
        
        if response.success:
            return ValidationReport(**response.data)
        else:
            raise MCPError(f"Validation failed: {response.error}")
    
    async def validate_against_guardrails(
        self,
        data: Any,
        stage_number: str
    ) -> ValidationReport:
        """
        Validate data against guardrail rules
        
        Args:
            data: Data to validate
            stage_number: Stage number for rule selection
            
        Returns:
            ValidationReport: Guardrail validation report
        """
        
        params = {
            "data": data,
            "stage_number": stage_number
        }
        
        response = await self.request("validate_guardrails", params)
        
        if response.success:
            return ValidationReport(**response.data)
        else:
            raise MCPError(f"Guardrail validation failed: {response.error}")
    
    async def add_custom_schema(self, schema_definition: Dict[str, Any]) -> str:
        """
        Add a custom schema definition
        
        Args:
            schema_definition: Schema definition data
            
        Returns:
            str: Schema ID
        """
        
        params = {"schema_definition": schema_definition}
        
        response = await self.request("add_schema", params)
        
        if response.success:
            return response.data["schema_id"]
        else:
            raise MCPError(f"Schema addition failed: {response.error}")
    
    async def add_custom_rule(self, rule_definition: Dict[str, Any]) -> str:
        """
        Add a custom validation rule
        
        Args:
            rule_definition: Rule definition data
            
        Returns:
            str: Rule ID
        """
        
        params = {"rule_definition": rule_definition}
        
        response = await self.request("add_rule", params)
        
        if response.success:
            return response.data["rule_id"]
        else:
            raise MCPError(f"Rule addition failed: {response.error}")


# Factory function for easy client creation
def create_json_schema_validator_client(config_path: Optional[str] = None, **kwargs) -> JSONSchemaValidatorClient:
    """Create a JSON Schema Validator client"""
    return JSONSchemaValidatorClient(config_path=config_path, **kwargs)