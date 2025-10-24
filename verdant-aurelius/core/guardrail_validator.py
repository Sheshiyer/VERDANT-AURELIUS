"""
GuardrailerValidator - The Third Pillar of Sophrosyne Alchemy
Enforces guardrails.yaml constraints for brand consistency and quality.
"""

from typing import Dict, List, Any, Optional, Union
from pathlib import Path
import yaml
import re
from pydantic import BaseModel
from enum import Enum


class ViolationSeverity(str, Enum):
    """Severity levels for guardrail violations."""
    HARD = "hard"  # Must be fixed before proceeding
    SOFT = "soft"  # Warning, but can proceed
    INFO = "info"  # Informational only


class GuardrailType(str, Enum):
    """Types of guardrails that can be enforced."""
    BRAND_VOICE = "brand_voice"
    CONTENT_QUALITY = "content_quality"
    TECHNICAL_CONSTRAINTS = "technical_constraints"
    PERSONA_ALIGNMENT = "persona_alignment"
    COMPETITOR_POLICY = "competitor_policy"
    GRAMAX_LIMITS = "gramax_limits"
    EMOTIONAL_DRIVERS = "emotional_drivers"


class GuardrailRule(BaseModel):
    """Individual guardrail rule definition."""
    name: str
    type: GuardrailType
    severity: ViolationSeverity
    description: str
    validation_method: str  # regex, keyword, schema, custom
    validation_params: Dict[str, Any] = {}
    applicable_stages: List[int] = []  # Empty means all stages
    error_message: str = ""


class ValidationViolation(BaseModel):
    """A single guardrail violation."""
    rule_name: str
    severity: ViolationSeverity
    message: str
    field_path: Optional[str] = None
    suggested_fix: Optional[str] = None


class GuardrailValidationResult(BaseModel):
    """Result of guardrail validation."""
    passes: bool
    violations: List[ValidationViolation] = []
    warnings: List[str] = []
    info_messages: List[str] = []
    overall_severity: ViolationSeverity = ViolationSeverity.INFO


class GuardrailerValidator:
    """
    Enforces guardrails.yaml constraints for brand consistency and quality.
    
    The Third Pillar of Sophrosyne Alchemy ensures all content meets
    brand standards, persona alignment, and technical constraints.
    """
    
    def __init__(self, config_path: Optional[Path] = None):
        """
        Initialize the GuardrailerValidator.
        
        Args:
            config_path: Path to guardrails.yaml file
        """
        self.config_path = config_path or Path("config/guardrails.yaml")
        self.guardrail_rules: Dict[str, GuardrailRule] = {}
        self.brand_voice_keywords: Dict[str, List[str]] = {}
        self.forbidden_patterns: List[str] = []
        self.gramax_constraints: Dict[str, Any] = {}
        self._load_configuration()
    
    def _load_configuration(self) -> None:
        """Load guardrail rules from YAML configuration."""
        try:
            if not self.config_path.exists():
                raise FileNotFoundError(f"Guardrails config not found: {self.config_path}")
            
            with open(self.config_path, 'r') as f:
                config = yaml.safe_load(f)
            
            # Parse guardrail rules
            for rule_name, rule_config in config.get('rules', {}).items():
                self.guardrail_rules[rule_name] = GuardrailRule(
                    name=rule_name,
                    **rule_config
                )
            
            # Load brand voice keywords
            self.brand_voice_keywords = config.get('brand_voice_keywords', {})
            
            # Load forbidden patterns
            self.forbidden_patterns = config.get('forbidden_patterns', [])
            
            # Load Gramax constraints
            self.gramax_constraints = config.get('gramax_constraints', {})
                    
        except Exception as e:
            raise RuntimeError(f"Failed to load guardrails configuration: {e}")
    
    def validate_output(self, stage_num: int, output_json: Dict[str, Any]) -> GuardrailValidationResult:
        """
        Validate output against all applicable guardrails.
        
        Args:
            stage_num: The transmutation stage number
            output_json: JSON output to validate
            
        Returns:
            GuardrailValidationResult with validation details
        """
        result = GuardrailValidationResult(passes=True)
        
        # Apply all applicable rules
        for rule_name, rule in self.guardrail_rules.items():
            if not rule.applicable_stages or stage_num in rule.applicable_stages:
                violations = self._apply_rule(rule, output_json, stage_num)
                result.violations.extend(violations)
        
        # Determine overall result
        hard_violations = [v for v in result.violations if v.severity == ViolationSeverity.HARD]
        soft_violations = [v for v in result.violations if v.severity == ViolationSeverity.SOFT]
        
        if hard_violations:
            result.passes = False
            result.overall_severity = ViolationSeverity.HARD
        elif soft_violations:
            result.overall_severity = ViolationSeverity.SOFT
            # Soft violations don't fail validation but generate warnings
            result.warnings = [v.message for v in soft_violations]
        
        # Add info messages
        info_violations = [v for v in result.violations if v.severity == ViolationSeverity.INFO]
        result.info_messages = [v.message for v in info_violations]
        
        return result
    
    def _apply_rule(self, rule: GuardrailRule, output: Dict[str, Any], stage_num: int) -> List[ValidationViolation]:
        """
        Apply a single guardrail rule to the output.
        
        Args:
            rule: GuardrailRule to apply
            output: Output data to validate
            stage_num: Current stage number
            
        Returns:
            List of violations found
        """
        violations = []
        
        try:
            if rule.validation_method == "regex":
                violations.extend(self._validate_regex(rule, output))
            elif rule.validation_method == "keyword":
                violations.extend(self._validate_keywords(rule, output))
            elif rule.validation_method == "schema":
                violations.extend(self._validate_schema(rule, output))
            elif rule.validation_method == "brand_voice":
                violations.extend(self._validate_brand_voice(rule, output))
            elif rule.validation_method == "persona_alignment":
                violations.extend(self._validate_persona_alignment(rule, output, stage_num))
            elif rule.validation_method == "gramax_limits":
                violations.extend(self._validate_gramax_limits(rule, output))
            elif rule.validation_method == "emotional_drivers":
                violations.extend(self._validate_emotional_drivers(rule, output))
            elif rule.validation_method == "competitor_policy":
                violations.extend(self._validate_competitor_policy(rule, output))
            elif rule.validation_method == "custom":
                violations.extend(self._validate_custom(rule, output))
                
        except Exception as e:
            violations.append(ValidationViolation(
                rule_name=rule.name,
                severity=ViolationSeverity.HARD,
                message=f"Rule validation error: {str(e)}"
            ))
        
        return violations
    
    def _validate_regex(self, rule: GuardrailRule, output: Dict[str, Any]) -> List[ValidationViolation]:
        """Validate using regex patterns."""
        violations = []
        pattern = rule.validation_params.get('pattern', '')
        fields = rule.validation_params.get('fields', [])
        
        if not pattern:
            return violations
        
        compiled_pattern = re.compile(pattern, re.IGNORECASE)
        
        for field in fields:
            content = self._extract_field_content(output, field)
            if content and not compiled_pattern.search(str(content)):
                violations.append(ValidationViolation(
                    rule_name=rule.name,
                    severity=rule.severity,
                    message=rule.error_message or f"Field '{field}' does not match required pattern",
                    field_path=field
                ))
        
        return violations
    
    def _validate_keywords(self, rule: GuardrailRule, output: Dict[str, Any]) -> List[ValidationViolation]:
        """Validate presence/absence of keywords."""
        violations = []
        required_keywords = rule.validation_params.get('required', [])
        forbidden_keywords = rule.validation_params.get('forbidden', [])
        fields = rule.validation_params.get('fields', [])
        
        for field in fields:
            content = str(self._extract_field_content(output, field) or '').lower()
            
            # Check required keywords
            for keyword in required_keywords:
                if keyword.lower() not in content:
                    violations.append(ValidationViolation(
                        rule_name=rule.name,
                        severity=rule.severity,
                        message=f"Required keyword '{keyword}' missing from {field}",
                        field_path=field,
                        suggested_fix=f"Include '{keyword}' in the content"
                    ))
            
            # Check forbidden keywords
            for keyword in forbidden_keywords:
                if keyword.lower() in content:
                    violations.append(ValidationViolation(
                        rule_name=rule.name,
                        severity=rule.severity,
                        message=f"Forbidden keyword '{keyword}' found in {field}",
                        field_path=field,
                        suggested_fix=f"Remove or replace '{keyword}'"
                    ))
        
        return violations
    
    def _validate_brand_voice(self, rule: GuardrailRule, output: Dict[str, Any]) -> List[ValidationViolation]:
        """Validate brand voice consistency."""
        violations = []
        voice_type = rule.validation_params.get('voice_type', 'default')
        fields = rule.validation_params.get('fields', [])
        
        required_keywords = self.brand_voice_keywords.get(voice_type, [])
        
        for field in fields:
            content = str(self._extract_field_content(output, field) or '').lower()
            
            # Check if at least one brand voice keyword is present
            if required_keywords and not any(keyword.lower() in content for keyword in required_keywords):
                violations.append(ValidationViolation(
                    rule_name=rule.name,
                    severity=rule.severity,
                    message=f"Content in '{field}' doesn't match {voice_type} brand voice",
                    field_path=field,
                    suggested_fix=f"Include words that convey {voice_type} tone: {', '.join(required_keywords[:3])}"
                ))
        
        return violations
    
    def _validate_persona_alignment(self, rule: GuardrailRule, output: Dict[str, Any], stage_num: int) -> List[ValidationViolation]:
        """Validate alignment with target personas."""
        violations = []
        
        # This would typically check against persona data from stage 01
        # For now, implement basic checks
        required_pain_points = rule.validation_params.get('required_pain_points', [])
        fields = rule.validation_params.get('fields', [])
        
        for field in fields:
            content = str(self._extract_field_content(output, field) or '').lower()
            
            # Check if content addresses persona pain points
            pain_points_addressed = sum(1 for pain_point in required_pain_points 
                                     if pain_point.lower() in content)
            
            min_pain_points = rule.validation_params.get('min_pain_points', 1)
            if pain_points_addressed < min_pain_points:
                violations.append(ValidationViolation(
                    rule_name=rule.name,
                    severity=rule.severity,
                    message=f"Content doesn't address enough persona pain points ({pain_points_addressed}/{min_pain_points})",
                    field_path=field,
                    suggested_fix=f"Address these pain points: {', '.join(required_pain_points[:3])}"
                ))
        
        return violations
    
    def _validate_gramax_limits(self, rule: GuardrailRule, output: Dict[str, Any]) -> List[ValidationViolation]:
        """Validate Gramax UI constraints."""
        violations = []
        
        max_sidebar_depth = self.gramax_constraints.get('max_sidebar_depth', 4)
        supported_callouts = self.gramax_constraints.get('supported_callouts', [])
        max_content_length = self.gramax_constraints.get('max_content_length', 10000)
        
        # Check content structure depth
        if 'structure' in output:
            depth = self._calculate_structure_depth(output['structure'])
            if depth > max_sidebar_depth:
                violations.append(ValidationViolation(
                    rule_name=rule.name,
                    severity=rule.severity,
                    message=f"Content structure too deep ({depth} > {max_sidebar_depth})",
                    suggested_fix="Flatten the content hierarchy"
                ))
        
        # Check content length
        total_content = self._extract_all_text_content(output)
        if len(total_content) > max_content_length:
            violations.append(ValidationViolation(
                rule_name=rule.name,
                severity=rule.severity,
                message=f"Content too long ({len(total_content)} > {max_content_length} chars)",
                suggested_fix="Break content into smaller sections"
            ))
        
        return violations
    
    def _validate_emotional_drivers(self, rule: GuardrailRule, output: Dict[str, Any]) -> List[ValidationViolation]:
        """Validate emotional driver presence."""
        violations = []
        
        required_drivers = rule.validation_params.get('required_drivers', [])
        fields = rule.validation_params.get('fields', [])
        min_drivers_per_field = rule.validation_params.get('min_drivers_per_field', 1)
        
        for field in fields:
            content = str(self._extract_field_content(output, field) or '').lower()
            
            drivers_found = sum(1 for driver in required_drivers 
                              if driver.lower() in content)
            
            if drivers_found < min_drivers_per_field:
                violations.append(ValidationViolation(
                    rule_name=rule.name,
                    severity=rule.severity,
                    message=f"Insufficient emotional drivers in '{field}' ({drivers_found}/{min_drivers_per_field})",
                    field_path=field,
                    suggested_fix=f"Include emotional drivers: {', '.join(required_drivers[:3])}"
                ))
        
        return violations
    
    def _validate_competitor_policy(self, rule: GuardrailRule, output: Dict[str, Any]) -> List[ValidationViolation]:
        """Validate competitor mention policy."""
        violations = []
        
        forbidden_competitors = rule.validation_params.get('forbidden_competitors', [])
        fields = rule.validation_params.get('fields', [])
        
        for field in fields:
            content = str(self._extract_field_content(output, field) or '').lower()
            
            for competitor in forbidden_competitors:
                if competitor.lower() in content:
                    violations.append(ValidationViolation(
                        rule_name=rule.name,
                        severity=rule.severity,
                        message=f"Competitor '{competitor}' mentioned in '{field}'",
                        field_path=field,
                        suggested_fix="Focus on your product's benefits instead of competitor comparisons"
                    ))
        
        return violations
    
    def _validate_schema(self, rule: GuardrailRule, output: Dict[str, Any]) -> List[ValidationViolation]:
        """Validate against JSON schema."""
        violations = []
        
        try:
            from jsonschema import validate, ValidationError
            schema = rule.validation_params.get('schema', {})
            validate(instance=output, schema=schema)
        except ValidationError as e:
            violations.append(ValidationViolation(
                rule_name=rule.name,
                severity=rule.severity,
                message=f"Schema validation failed: {e.message}",
                field_path=e.absolute_path[0] if e.absolute_path else None
            ))
        except Exception as e:
            violations.append(ValidationViolation(
                rule_name=rule.name,
                severity=rule.severity,
                message=f"Schema validation error: {str(e)}"
            ))
        
        return violations
    
    def _validate_custom(self, rule: GuardrailRule, output: Dict[str, Any]) -> List[ValidationViolation]:
        """Apply custom validation logic."""
        violations = []
        
        # Custom validation would be implemented based on specific needs
        # This is a placeholder for extensibility
        custom_function = rule.validation_params.get('function')
        if custom_function:
            # Would dynamically import and execute custom validation function
            pass
        
        return violations
    
    def _extract_field_content(self, data: Dict[str, Any], field_path: str) -> Any:
        """Extract content from nested field path (e.g., 'persona.challenges')."""
        try:
            keys = field_path.split('.')
            current = data
            
            for key in keys:
                if isinstance(current, dict) and key in current:
                    current = current[key]
                elif isinstance(current, list) and key.isdigit():
                    current = current[int(key)]
                else:
                    return None
            
            return current
        except (KeyError, IndexError, ValueError):
            return None
    
    def _calculate_structure_depth(self, structure: Any, current_depth: int = 0) -> int:
        """Calculate maximum depth of nested structure."""
        if not isinstance(structure, (dict, list)):
            return current_depth
        
        max_depth = current_depth
        
        if isinstance(structure, dict):
            for value in structure.values():
                depth = self._calculate_structure_depth(value, current_depth + 1)
                max_depth = max(max_depth, depth)
        elif isinstance(structure, list):
            for item in structure:
                depth = self._calculate_structure_depth(item, current_depth + 1)
                max_depth = max(max_depth, depth)
        
        return max_depth
    
    def _extract_all_text_content(self, data: Any) -> str:
        """Extract all text content from nested data structure."""
        if isinstance(data, str):
            return data
        elif isinstance(data, dict):
            return ' '.join(self._extract_all_text_content(v) for v in data.values())
        elif isinstance(data, list):
            return ' '.join(self._extract_all_text_content(item) for item in data)
        else:
            return str(data) if data is not None else ''
    
    def get_applicable_rules(self, stage_num: int) -> List[GuardrailRule]:
        """Get all rules applicable to a specific stage."""
        applicable_rules = []
        
        for rule in self.guardrail_rules.values():
            if not rule.applicable_stages or stage_num in rule.applicable_stages:
                applicable_rules.append(rule)
        
        return applicable_rules
    
    def get_rule(self, rule_name: str) -> Optional[GuardrailRule]:
        """Get a specific guardrail rule."""
        return self.guardrail_rules.get(rule_name)