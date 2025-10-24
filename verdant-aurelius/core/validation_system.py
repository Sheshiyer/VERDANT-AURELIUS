"""
Real-time Validation System for Verdant Aurelius
Provides field-level, form-level, and stage-level validation with real-time feedback.
"""

import re
import json
import asyncio
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable, Union, Set, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import logging
from abc import ABC, abstractmethod

class ValidationLevel(Enum):
    """Validation levels"""
    FIELD = "field"
    FORM = "form"
    STAGE = "stage"
    PIPELINE = "pipeline"

class ValidationSeverity(Enum):
    """Validation severity levels"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"

class ValidationState(Enum):
    """Validation states"""
    PENDING = "pending"
    VALIDATING = "validating"
    VALID = "valid"
    INVALID = "invalid"
    PARTIAL = "partial"
    UNKNOWN = "unknown"

class FieldType(Enum):
    """Field types for validation"""
    TEXT = "text"
    EMAIL = "email"
    URL = "url"
    NUMBER = "number"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    DATE = "date"
    DATETIME = "datetime"
    JSON = "json"
    YAML = "yaml"
    FILE_PATH = "file_path"
    ENUM = "enum"
    LIST = "list"
    DICT = "dict"

@dataclass
class ValidationRule:
    """Individual validation rule"""
    name: str
    description: str
    validator: Callable[[Any], bool]
    error_message: str
    severity: ValidationSeverity = ValidationSeverity.ERROR
    async_validator: Optional[Callable] = None
    dependencies: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class ValidationResult:
    """Result of a validation check"""
    field_name: str
    rule_name: str
    is_valid: bool
    message: str
    severity: ValidationSeverity
    timestamp: datetime
    value: Any = None
    suggestions: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class FieldValidationState:
    """State of field validation"""
    field_name: str
    field_type: FieldType
    current_value: Any
    state: ValidationState
    results: List[ValidationResult] = field(default_factory=list)
    last_validated: Optional[datetime] = None
    is_required: bool = False
    dependencies_met: bool = True
    validation_in_progress: bool = False

@dataclass
class FormValidationState:
    """State of form validation"""
    form_name: str
    fields: Dict[str, FieldValidationState] = field(default_factory=dict)
    state: ValidationState = ValidationState.PENDING
    cross_field_results: List[ValidationResult] = field(default_factory=list)
    completion_percentage: float = 0.0
    last_validated: Optional[datetime] = None

@dataclass
class StageValidationState:
    """State of stage validation"""
    stage_name: str
    forms: Dict[str, FormValidationState] = field(default_factory=dict)
    state: ValidationState = ValidationState.PENDING
    stage_results: List[ValidationResult] = field(default_factory=list)
    completion_percentage: float = 0.0
    prerequisites_met: bool = False
    can_proceed: bool = False
    last_validated: Optional[datetime] = None

class BaseValidator(ABC):
    """Base class for validators"""
    
    @abstractmethod
    def validate(self, value: Any, context: Dict[str, Any] = None) -> ValidationResult:
        """Validate a value"""
        pass
    
    @abstractmethod
    async def async_validate(self, value: Any, context: Dict[str, Any] = None) -> ValidationResult:
        """Async validation"""
        pass

class FieldValidator(BaseValidator):
    """Field-level validator"""
    
    def __init__(self, field_name: str, field_type: FieldType, rules: List[ValidationRule]):
        self.field_name = field_name
        self.field_type = field_type
        self.rules = rules
        self.logger = logging.getLogger(__name__)
    
    def validate(self, value: Any, context: Dict[str, Any] = None) -> List[ValidationResult]:
        """Validate field value against all rules"""
        results = []
        
        for rule in self.rules:
            try:
                is_valid = rule.validator(value)
                result = ValidationResult(
                    field_name=self.field_name,
                    rule_name=rule.name,
                    is_valid=is_valid,
                    message=rule.error_message if not is_valid else f"{rule.name} passed",
                    severity=rule.severity,
                    timestamp=datetime.now(),
                    value=value,
                    metadata=rule.metadata.copy()
                )
                
                if not is_valid and rule.name in self._get_suggestions():
                    result.suggestions = self._get_suggestions()[rule.name]
                
                results.append(result)
                
            except Exception as e:
                self.logger.error(f"Validation rule {rule.name} failed: {e}")
                results.append(ValidationResult(
                    field_name=self.field_name,
                    rule_name=rule.name,
                    is_valid=False,
                    message=f"Validation error: {str(e)}",
                    severity=ValidationSeverity.ERROR,
                    timestamp=datetime.now(),
                    value=value
                ))
        
        return results
    
    async def async_validate(self, value: Any, context: Dict[str, Any] = None) -> List[ValidationResult]:
        """Async validation for complex rules"""
        results = []
        
        # Run sync validations first
        sync_results = self.validate(value, context)
        results.extend(sync_results)
        
        # Run async validations
        for rule in self.rules:
            if rule.async_validator:
                try:
                    is_valid = await rule.async_validator(value, context)
                    result = ValidationResult(
                        field_name=self.field_name,
                        rule_name=f"{rule.name}_async",
                        is_valid=is_valid,
                        message=rule.error_message if not is_valid else f"{rule.name} async passed",
                        severity=rule.severity,
                        timestamp=datetime.now(),
                        value=value,
                        metadata=rule.metadata.copy()
                    )
                    results.append(result)
                    
                except Exception as e:
                    self.logger.error(f"Async validation rule {rule.name} failed: {e}")
                    results.append(ValidationResult(
                        field_name=self.field_name,
                        rule_name=f"{rule.name}_async",
                        is_valid=False,
                        message=f"Async validation error: {str(e)}",
                        severity=ValidationSeverity.ERROR,
                        timestamp=datetime.now(),
                        value=value
                    ))
        
        return results
    
    def _get_suggestions(self) -> Dict[str, List[str]]:
        """Get validation suggestions"""
        return {
            "required": ["This field is required", "Please provide a value"],
            "email": ["Please enter a valid email address", "Format: user@domain.com"],
            "url": ["Please enter a valid URL", "Format: https://example.com"],
            "min_length": ["Value is too short", "Please add more characters"],
            "max_length": ["Value is too long", "Please reduce the length"],
            "pattern": ["Value doesn't match required pattern", "Please check the format"],
            "numeric": ["Please enter a valid number", "Only numeric values allowed"],
            "positive": ["Please enter a positive number", "Value must be greater than 0"]
        }

class FormValidator:
    """Form-level validator with cross-field validation"""
    
    def __init__(self, form_name: str):
        self.form_name = form_name
        self.field_validators: Dict[str, FieldValidator] = {}
        self.cross_field_rules: List[ValidationRule] = []
        self.dependencies: Dict[str, List[str]] = {}
        self.logger = logging.getLogger(__name__)
    
    def add_field_validator(self, field_name: str, validator: FieldValidator):
        """Add field validator"""
        self.field_validators[field_name] = validator
    
    def add_cross_field_rule(self, rule: ValidationRule):
        """Add cross-field validation rule"""
        self.cross_field_rules.append(rule)
    
    def set_field_dependencies(self, field_name: str, dependencies: List[str]):
        """Set field dependencies"""
        self.dependencies[field_name] = dependencies
    
    def validate_form(self, form_data: Dict[str, Any]) -> FormValidationState:
        """Validate entire form"""
        form_state = FormValidationState(form_name=self.form_name)
        
        # Validate individual fields
        for field_name, validator in self.field_validators.items():
            value = form_data.get(field_name)
            
            # Check dependencies
            dependencies_met = self._check_dependencies(field_name, form_data)
            
            # Create field state
            field_state = FieldValidationState(
                field_name=field_name,
                field_type=validator.field_type,
                current_value=value,
                state=ValidationState.VALIDATING,
                dependencies_met=dependencies_met
            )
            
            if dependencies_met:
                # Run validation
                results = validator.validate(value, {"form_data": form_data})
                field_state.results = results
                field_state.state = ValidationState.VALID if all(r.is_valid for r in results) else ValidationState.INVALID
            else:
                field_state.state = ValidationState.PENDING
            
            field_state.last_validated = datetime.now()
            form_state.fields[field_name] = field_state
        
        # Run cross-field validation
        form_state.cross_field_results = self._validate_cross_field(form_data)
        
        # Determine overall form state
        form_state.state = self._determine_form_state(form_state)
        form_state.completion_percentage = self._calculate_completion(form_state)
        form_state.last_validated = datetime.now()
        
        return form_state
    
    async def async_validate_form(self, form_data: Dict[str, Any]) -> FormValidationState:
        """Async form validation"""
        form_state = FormValidationState(form_name=self.form_name)
        
        # Validate fields concurrently
        field_tasks = []
        for field_name, validator in self.field_validators.items():
            value = form_data.get(field_name)
            dependencies_met = self._check_dependencies(field_name, form_data)
            
            if dependencies_met:
                task = self._async_validate_field(field_name, validator, value, form_data)
                field_tasks.append(task)
        
        # Wait for all field validations
        field_results = await asyncio.gather(*field_tasks, return_exceptions=True)
        
        # Process results
        for result in field_results:
            if isinstance(result, Exception):
                self.logger.error(f"Field validation failed: {result}")
                continue
            
            field_name, field_state = result
            form_state.fields[field_name] = field_state
        
        # Run cross-field validation
        form_state.cross_field_results = self._validate_cross_field(form_data)
        
        # Determine overall state
        form_state.state = self._determine_form_state(form_state)
        form_state.completion_percentage = self._calculate_completion(form_state)
        form_state.last_validated = datetime.now()
        
        return form_state
    
    async def _async_validate_field(
        self, 
        field_name: str, 
        validator: FieldValidator, 
        value: Any, 
        form_data: Dict[str, Any]
    ) -> Tuple[str, FieldValidationState]:
        """Async validate single field"""
        field_state = FieldValidationState(
            field_name=field_name,
            field_type=validator.field_type,
            current_value=value,
            state=ValidationState.VALIDATING,
            validation_in_progress=True
        )
        
        try:
            results = await validator.async_validate(value, {"form_data": form_data})
            field_state.results = results
            field_state.state = ValidationState.VALID if all(r.is_valid for r in results) else ValidationState.INVALID
        except Exception as e:
            self.logger.error(f"Async field validation failed for {field_name}: {e}")
            field_state.state = ValidationState.INVALID
            field_state.results = [ValidationResult(
                field_name=field_name,
                rule_name="async_error",
                is_valid=False,
                message=f"Validation failed: {str(e)}",
                severity=ValidationSeverity.ERROR,
                timestamp=datetime.now(),
                value=value
            )]
        
        field_state.validation_in_progress = False
        field_state.last_validated = datetime.now()
        
        return field_name, field_state
    
    def _check_dependencies(self, field_name: str, form_data: Dict[str, Any]) -> bool:
        """Check if field dependencies are met"""
        if field_name not in self.dependencies:
            return True
        
        for dep_field in self.dependencies[field_name]:
            if dep_field not in form_data or not form_data[dep_field]:
                return False
        
        return True
    
    def _validate_cross_field(self, form_data: Dict[str, Any]) -> List[ValidationResult]:
        """Validate cross-field rules"""
        results = []
        
        for rule in self.cross_field_rules:
            try:
                is_valid = rule.validator(form_data)
                result = ValidationResult(
                    field_name="__cross_field__",
                    rule_name=rule.name,
                    is_valid=is_valid,
                    message=rule.error_message if not is_valid else f"{rule.name} passed",
                    severity=rule.severity,
                    timestamp=datetime.now(),
                    value=form_data,
                    metadata=rule.metadata.copy()
                )
                results.append(result)
                
            except Exception as e:
                self.logger.error(f"Cross-field validation {rule.name} failed: {e}")
                results.append(ValidationResult(
                    field_name="__cross_field__",
                    rule_name=rule.name,
                    is_valid=False,
                    message=f"Cross-field validation error: {str(e)}",
                    severity=ValidationSeverity.ERROR,
                    timestamp=datetime.now(),
                    value=form_data
                ))
        
        return results
    
    def _determine_form_state(self, form_state: FormValidationState) -> ValidationState:
        """Determine overall form validation state"""
        field_states = [field.state for field in form_state.fields.values()]
        cross_field_valid = all(r.is_valid for r in form_state.cross_field_results)
        
        if ValidationState.VALIDATING in field_states:
            return ValidationState.VALIDATING
        
        if ValidationState.INVALID in field_states or not cross_field_valid:
            return ValidationState.INVALID
        
        if ValidationState.PENDING in field_states:
            return ValidationState.PARTIAL
        
        if all(state == ValidationState.VALID for state in field_states) and cross_field_valid:
            return ValidationState.VALID
        
        return ValidationState.UNKNOWN
    
    def _calculate_completion(self, form_state: FormValidationState) -> float:
        """Calculate form completion percentage"""
        if not form_state.fields:
            return 0.0
        
        completed_fields = sum(
            1 for field in form_state.fields.values()
            if field.state in [ValidationState.VALID, ValidationState.INVALID]
        )
        
        return (completed_fields / len(form_state.fields)) * 100.0

class StageValidator:
    """Stage-level validator"""
    
    def __init__(self, stage_name: str):
        self.stage_name = stage_name
        self.form_validators: Dict[str, FormValidator] = {}
        self.stage_rules: List[ValidationRule] = []
        self.prerequisites: List[str] = []
        self.logger = logging.getLogger(__name__)
    
    def add_form_validator(self, form_name: str, validator: FormValidator):
        """Add form validator to stage"""
        self.form_validators[form_name] = validator
    
    def add_stage_rule(self, rule: ValidationRule):
        """Add stage-level validation rule"""
        self.stage_rules.append(rule)
    
    def set_prerequisites(self, prerequisites: List[str]):
        """Set stage prerequisites"""
        self.prerequisites = prerequisites
    
    def validate_stage(self, stage_data: Dict[str, Any], context: Dict[str, Any] = None) -> StageValidationState:
        """Validate entire stage"""
        stage_state = StageValidationState(stage_name=self.stage_name)
        
        # Check prerequisites
        stage_state.prerequisites_met = self._check_prerequisites(context or {})
        
        if not stage_state.prerequisites_met:
            stage_state.state = ValidationState.PENDING
            return stage_state
        
        # Validate forms
        for form_name, validator in self.form_validators.items():
            form_data = stage_data.get(form_name, {})
            form_state = validator.validate_form(form_data)
            stage_state.forms[form_name] = form_state
        
        # Run stage-level validation
        stage_state.stage_results = self._validate_stage_rules(stage_data, context)
        
        # Determine overall stage state
        stage_state.state = self._determine_stage_state(stage_state)
        stage_state.completion_percentage = self._calculate_stage_completion(stage_state)
        stage_state.can_proceed = self._can_proceed_to_next_stage(stage_state)
        stage_state.last_validated = datetime.now()
        
        return stage_state
    
    async def async_validate_stage(self, stage_data: Dict[str, Any], context: Dict[str, Any] = None) -> StageValidationState:
        """Async stage validation"""
        stage_state = StageValidationState(stage_name=self.stage_name)
        
        # Check prerequisites
        stage_state.prerequisites_met = self._check_prerequisites(context or {})
        
        if not stage_state.prerequisites_met:
            stage_state.state = ValidationState.PENDING
            return stage_state
        
        # Validate forms concurrently
        form_tasks = []
        for form_name, validator in self.form_validators.items():
            form_data = stage_data.get(form_name, {})
            task = validator.async_validate_form(form_data)
            form_tasks.append((form_name, task))
        
        # Wait for form validations
        for form_name, task in form_tasks:
            try:
                form_state = await task
                stage_state.forms[form_name] = form_state
            except Exception as e:
                self.logger.error(f"Form validation failed for {form_name}: {e}")
        
        # Run stage-level validation
        stage_state.stage_results = self._validate_stage_rules(stage_data, context)
        
        # Determine overall state
        stage_state.state = self._determine_stage_state(stage_state)
        stage_state.completion_percentage = self._calculate_stage_completion(stage_state)
        stage_state.can_proceed = self._can_proceed_to_next_stage(stage_state)
        stage_state.last_validated = datetime.now()
        
        return stage_state
    
    def _check_prerequisites(self, context: Dict[str, Any]) -> bool:
        """Check if stage prerequisites are met"""
        for prerequisite in self.prerequisites:
            if prerequisite not in context or not context[prerequisite]:
                return False
        return True
    
    def _validate_stage_rules(self, stage_data: Dict[str, Any], context: Dict[str, Any]) -> List[ValidationResult]:
        """Validate stage-level rules"""
        results = []
        
        for rule in self.stage_rules:
            try:
                validation_context = {
                    "stage_data": stage_data,
                    "context": context or {}
                }
                is_valid = rule.validator(validation_context)
                
                result = ValidationResult(
                    field_name="__stage__",
                    rule_name=rule.name,
                    is_valid=is_valid,
                    message=rule.error_message if not is_valid else f"{rule.name} passed",
                    severity=rule.severity,
                    timestamp=datetime.now(),
                    value=stage_data,
                    metadata=rule.metadata.copy()
                )
                results.append(result)
                
            except Exception as e:
                self.logger.error(f"Stage validation {rule.name} failed: {e}")
                results.append(ValidationResult(
                    field_name="__stage__",
                    rule_name=rule.name,
                    is_valid=False,
                    message=f"Stage validation error: {str(e)}",
                    severity=ValidationSeverity.ERROR,
                    timestamp=datetime.now(),
                    value=stage_data
                ))
        
        return results
    
    def _determine_stage_state(self, stage_state: StageValidationState) -> ValidationState:
        """Determine overall stage validation state"""
        form_states = [form.state for form in stage_state.forms.values()]
        stage_rules_valid = all(r.is_valid for r in stage_state.stage_results)
        
        if not stage_state.prerequisites_met:
            return ValidationState.PENDING
        
        if ValidationState.VALIDATING in form_states:
            return ValidationState.VALIDATING
        
        if ValidationState.INVALID in form_states or not stage_rules_valid:
            return ValidationState.INVALID
        
        if ValidationState.PARTIAL in form_states:
            return ValidationState.PARTIAL
        
        if all(state == ValidationState.VALID for state in form_states) and stage_rules_valid:
            return ValidationState.VALID
        
        return ValidationState.UNKNOWN
    
    def _calculate_stage_completion(self, stage_state: StageValidationState) -> float:
        """Calculate stage completion percentage"""
        if not stage_state.forms:
            return 0.0
        
        total_completion = sum(form.completion_percentage for form in stage_state.forms.values())
        return total_completion / len(stage_state.forms)
    
    def _can_proceed_to_next_stage(self, stage_state: StageValidationState) -> bool:
        """Determine if can proceed to next stage"""
        return (
            stage_state.prerequisites_met and
            stage_state.state == ValidationState.VALID and
            stage_state.completion_percentage >= 80.0  # Configurable threshold
        )

class RealTimeValidationSystem:
    """Main real-time validation system"""
    
    def __init__(self):
        self.stage_validators: Dict[str, StageValidator] = {}
        self.validation_cache: Dict[str, Any] = {}
        self.observers: List[Callable] = []
        self.logger = logging.getLogger(__name__)
        
        # Real-time settings
        self.debounce_delay = 0.5  # seconds
        self.batch_size = 10
        self.max_concurrent_validations = 5
        
        # Built-in validators
        self._setup_builtin_validators()
    
    def register_stage_validator(self, stage_name: str, validator: StageValidator):
        """Register stage validator"""
        self.stage_validators[stage_name] = validator
        self.logger.info(f"Registered validator for stage: {stage_name}")
    
    def add_observer(self, callback: Callable):
        """Add validation state observer"""
        self.observers.append(callback)
    
    async def validate_field_realtime(
        self, 
        stage_name: str, 
        form_name: str, 
        field_name: str, 
        value: Any,
        context: Dict[str, Any] = None
    ) -> FieldValidationState:
        """Real-time field validation"""
        
        # Debounce rapid changes
        await asyncio.sleep(self.debounce_delay)
        
        if stage_name not in self.stage_validators:
            raise ValueError(f"No validator registered for stage: {stage_name}")
        
        stage_validator = self.stage_validators[stage_name]
        
        if form_name not in stage_validator.form_validators:
            raise ValueError(f"No validator registered for form: {form_name}")
        
        form_validator = stage_validator.form_validators[form_name]
        
        if field_name not in form_validator.field_validators:
            raise ValueError(f"No validator registered for field: {field_name}")
        
        field_validator = form_validator.field_validators[field_name]
        
        # Create field state
        field_state = FieldValidationState(
            field_name=field_name,
            field_type=field_validator.field_type,
            current_value=value,
            state=ValidationState.VALIDATING,
            validation_in_progress=True
        )
        
        # Notify observers
        self._notify_observers("field_validation_started", {
            "stage": stage_name,
            "form": form_name,
            "field": field_name,
            "state": field_state
        })
        
        try:
            # Run validation
            results = await field_validator.async_validate(value, context)
            field_state.results = results
            field_state.state = ValidationState.VALID if all(r.is_valid for r in results) else ValidationState.INVALID
            
        except Exception as e:
            self.logger.error(f"Real-time field validation failed: {e}")
            field_state.state = ValidationState.INVALID
            field_state.results = [ValidationResult(
                field_name=field_name,
                rule_name="validation_error",
                is_valid=False,
                message=f"Validation failed: {str(e)}",
                severity=ValidationSeverity.ERROR,
                timestamp=datetime.now(),
                value=value
            )]
        
        field_state.validation_in_progress = False
        field_state.last_validated = datetime.now()
        
        # Cache result
        cache_key = f"{stage_name}:{form_name}:{field_name}"
        self.validation_cache[cache_key] = field_state
        
        # Notify observers
        self._notify_observers("field_validation_completed", {
            "stage": stage_name,
            "form": form_name,
            "field": field_name,
            "state": field_state
        })
        
        return field_state
    
    async def validate_form_realtime(
        self, 
        stage_name: str, 
        form_name: str, 
        form_data: Dict[str, Any],
        context: Dict[str, Any] = None
    ) -> FormValidationState:
        """Real-time form validation"""
        
        if stage_name not in self.stage_validators:
            raise ValueError(f"No validator registered for stage: {stage_name}")
        
        stage_validator = self.stage_validators[stage_name]
        
        if form_name not in stage_validator.form_validators:
            raise ValueError(f"No validator registered for form: {form_name}")
        
        form_validator = stage_validator.form_validators[form_name]
        
        # Notify observers
        self._notify_observers("form_validation_started", {
            "stage": stage_name,
            "form": form_name,
            "data": form_data
        })
        
        try:
            form_state = await form_validator.async_validate_form(form_data)
            
            # Cache result
            cache_key = f"{stage_name}:{form_name}"
            self.validation_cache[cache_key] = form_state
            
            # Notify observers
            self._notify_observers("form_validation_completed", {
                "stage": stage_name,
                "form": form_name,
                "state": form_state
            })
            
            return form_state
            
        except Exception as e:
            self.logger.error(f"Real-time form validation failed: {e}")
            raise
    
    async def validate_stage_realtime(
        self, 
        stage_name: str, 
        stage_data: Dict[str, Any],
        context: Dict[str, Any] = None
    ) -> StageValidationState:
        """Real-time stage validation"""
        
        if stage_name not in self.stage_validators:
            raise ValueError(f"No validator registered for stage: {stage_name}")
        
        stage_validator = self.stage_validators[stage_name]
        
        # Notify observers
        self._notify_observers("stage_validation_started", {
            "stage": stage_name,
            "data": stage_data
        })
        
        try:
            stage_state = await stage_validator.async_validate_stage(stage_data, context)
            
            # Cache result
            cache_key = f"stage:{stage_name}"
            self.validation_cache[cache_key] = stage_state
            
            # Notify observers
            self._notify_observers("stage_validation_completed", {
                "stage": stage_name,
                "state": stage_state
            })
            
            return stage_state
            
        except Exception as e:
            self.logger.error(f"Real-time stage validation failed: {e}")
            raise
    
    def get_validation_summary(self) -> Dict[str, Any]:
        """Get overall validation summary"""
        summary = {
            "registered_stages": list(self.stage_validators.keys()),
            "cache_size": len(self.validation_cache),
            "observers_count": len(self.observers),
            "stage_summaries": {}
        }
        
        for stage_name in self.stage_validators:
            cache_key = f"stage:{stage_name}"
            if cache_key in self.validation_cache:
                stage_state = self.validation_cache[cache_key]
                summary["stage_summaries"][stage_name] = {
                    "state": stage_state.state.value,
                    "completion": stage_state.completion_percentage,
                    "can_proceed": stage_state.can_proceed,
                    "forms_count": len(stage_state.forms),
                    "last_validated": stage_state.last_validated.isoformat() if stage_state.last_validated else None
                }
        
        return summary
    
    def clear_cache(self, pattern: Optional[str] = None):
        """Clear validation cache"""
        if pattern:
            keys_to_remove = [k for k in self.validation_cache.keys() if pattern in k]
            for key in keys_to_remove:
                del self.validation_cache[key]
        else:
            self.validation_cache.clear()
        
        self.logger.info(f"Cleared validation cache (pattern: {pattern})")
    
    def _notify_observers(self, event_type: str, data: Dict[str, Any]):
        """Notify validation observers"""
        for observer in self.observers:
            try:
                observer(event_type, data)
            except Exception as e:
                self.logger.error(f"Observer notification failed: {e}")
    
    def _setup_builtin_validators(self):
        """Setup built-in validation rules"""
        
        # Common validation functions
        def is_required(value):
            return value is not None and str(value).strip() != ""
        
        def is_email(value):
            if not value:
                return True  # Let required rule handle empty values
            pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
            return re.match(pattern, str(value)) is not None
        
        def is_url(value):
            if not value:
                return True
            pattern = r'^https?://(?:[-\w.])+(?:\:[0-9]+)?(?:/(?:[\w/_.])*(?:\?(?:[\w&=%.])*)?(?:\#(?:[\w.])*)?)?$'
            return re.match(pattern, str(value)) is not None
        
        def min_length(min_len):
            return lambda value: len(str(value)) >= min_len if value else True
        
        def max_length(max_len):
            return lambda value: len(str(value)) <= max_len if value else True
        
        def is_numeric(value):
            if not value:
                return True
            try:
                float(str(value))
                return True
            except ValueError:
                return False
        
        # Store built-in validators
        self.builtin_validators = {
            "required": is_required,
            "email": is_email,
            "url": is_url,
            "min_length": min_length,
            "max_length": max_length,
            "numeric": is_numeric
        }
    
    def create_validation_rule(
        self, 
        name: str, 
        validator_func: Callable, 
        error_message: str,
        severity: ValidationSeverity = ValidationSeverity.ERROR,
        **kwargs
    ) -> ValidationRule:
        """Helper to create validation rules"""
        return ValidationRule(
            name=name,
            description=kwargs.get("description", f"Validation rule: {name}"),
            validator=validator_func,
            error_message=error_message,
            severity=severity,
            async_validator=kwargs.get("async_validator"),
            dependencies=kwargs.get("dependencies", []),
            metadata=kwargs.get("metadata", {})
        )