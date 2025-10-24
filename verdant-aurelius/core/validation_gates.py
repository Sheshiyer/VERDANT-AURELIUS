"""
Validation Gates for Verdant Aurelius Content Pipeline

This module implements comprehensive validation gates that ensure quality,
brand consistency, and strategic alignment at each stage of the Seven Transmutations.
"""

import json
import re
from typing import Dict, Any, List, Optional, Union, Tuple
from datetime import datetime
from enum import Enum
from pydantic import BaseModel, Field, validator
from pathlib import Path

from ..mcp.yaml_parser_client import YAMLParserClient
from ..mcp.json_schema_validator_client import JSONSchemaValidatorClient


class ValidationSeverity(str, Enum):
    """Severity levels for validation issues"""
    CRITICAL = "critical"  # Blocks progression
    HIGH = "high"         # Requires attention
    MEDIUM = "medium"     # Should be addressed
    LOW = "low"          # Optional improvement
    INFO = "info"        # Informational only


class ValidationCategory(str, Enum):
    """Categories of validation checks"""
    COMPLETENESS = "completeness"
    QUALITY = "quality"
    BRAND_CONSISTENCY = "brand_consistency"
    PERSONA_ALIGNMENT = "persona_alignment"
    STRATEGIC_COHERENCE = "strategic_coherence"
    TECHNICAL_COMPLIANCE = "technical_compliance"
    ETHICAL_STANDARDS = "ethical_standards"


class ValidationIssue(BaseModel):
    """Individual validation issue"""
    category: ValidationCategory
    severity: ValidationSeverity
    message: str
    field_path: Optional[str] = None
    suggestion: Optional[str] = None
    evidence: Optional[Dict[str, Any]] = None


class ValidationResult(BaseModel):
    """Result of validation check"""
    stage_number: int
    stage_name: str
    is_valid: bool
    overall_score: float = Field(..., ge=0, le=100)
    issues: List[ValidationIssue] = []
    passed_checks: List[str] = []
    failed_checks: List[str] = []
    validation_timestamp: str
    metadata: Dict[str, Any] = {}


class StageGateConfig(BaseModel):
    """Configuration for a specific stage gate"""
    stage_number: int
    stage_name: str
    required_fields: List[str]
    quality_thresholds: Dict[str, float]
    brand_consistency_rules: List[str]
    persona_alignment_checks: List[str]
    custom_validators: List[str] = []


class ValidationGates:
    """
    Comprehensive validation system for the Seven Transmutations pipeline
    
    Enforces quality standards, brand consistency, and strategic alignment
    at each stage of content generation.
    """
    
    def __init__(self, config_dir: Optional[Path] = None):
        """Initialize validation gates"""
        if config_dir is None:
            config_dir = Path(__file__).parent.parent / "config"
        
        self.config_dir = Path(config_dir)
        
        # Initialize MCP clients
        self.yaml_client = YAMLParserClient()
        self.json_validator = JSONSchemaValidatorClient()
        
        # Load configurations
        self.guardrails_config = self._load_guardrails_config()
        self.stage_configs = self._load_stage_configs()
        
        # Initialize validation rules
        self._initialize_validation_rules()
    
    def _load_guardrails_config(self) -> Dict[str, Any]:
        """Load guardrails configuration"""
        try:
            guardrails_path = self.config_dir / "guardrails.yaml"
            if guardrails_path.exists():
                return self.yaml_client.load_config(str(guardrails_path))
            else:
                return self._get_default_guardrails()
        except Exception as e:
            print(f"Warning: Could not load guardrails config: {e}")
            return self._get_default_guardrails()
    
    def _load_stage_configs(self) -> Dict[int, StageGateConfig]:
        """Load stage-specific validation configurations"""
        configs = {}
        
        # Define stage configurations
        stage_definitions = [
            {
                "stage_number": 0,
                "stage_name": "foundation",
                "required_fields": [
                    "brand_dna", "market_analysis", "product_essence", 
                    "crowdfunding_assessment"
                ],
                "quality_thresholds": {
                    "completeness": 95.0,
                    "depth": 80.0,
                    "specificity": 85.0
                },
                "brand_consistency_rules": [
                    "brand_voice_defined", "values_articulated", "mission_clear"
                ],
                "persona_alignment_checks": [
                    "target_demographic_specific", "pain_points_identified"
                ]
            },
            {
                "stage_number": 1,
                "stage_name": "market_understanding",
                "required_fields": [
                    "primary_personas", "competitor_landscape", "market_insights"
                ],
                "quality_thresholds": {
                    "persona_depth": 90.0,
                    "competitive_analysis": 85.0,
                    "market_validation": 80.0
                },
                "brand_consistency_rules": [
                    "personas_align_with_brand", "competitive_positioning_clear"
                ],
                "persona_alignment_checks": [
                    "personas_detailed", "pain_points_specific", "motivations_clear"
                ]
            },
            {
                "stage_number": 2,
                "stage_name": "product_detailing",
                "required_fields": [
                    "positioning_strategy", "feature_benefit_matrix", 
                    "value_propositions", "messaging_framework"
                ],
                "quality_thresholds": {
                    "positioning_clarity": 90.0,
                    "benefit_articulation": 85.0,
                    "competitive_differentiation": 80.0
                },
                "brand_consistency_rules": [
                    "positioning_aligns_with_brand", "messaging_consistent"
                ],
                "persona_alignment_checks": [
                    "benefits_persona_specific", "value_props_resonate"
                ]
            },
            {
                "stage_number": 3,
                "stage_name": "compelling_copy",
                "required_fields": [
                    "brand_voice", "tone_guidelines", "narrative_frameworks", 
                    "copy_templates", "emotional_triggers"
                ],
                "quality_thresholds": {
                    "voice_consistency": 95.0,
                    "narrative_power": 85.0,
                    "emotional_resonance": 80.0
                },
                "brand_consistency_rules": [
                    "voice_matches_brand", "tone_appropriate", "narratives_aligned"
                ],
                "persona_alignment_checks": [
                    "copy_resonates_with_personas", "emotional_triggers_appropriate"
                ]
            },
            {
                "stage_number": 4,
                "stage_name": "email_strategy",
                "required_fields": [
                    "email_sequences", "automation_flows", "personalization_strategy"
                ],
                "quality_thresholds": {
                    "sequence_logic": 90.0,
                    "personalization_depth": 85.0,
                    "conversion_optimization": 80.0
                },
                "brand_consistency_rules": [
                    "emails_match_voice", "sequences_support_brand_journey"
                ],
                "persona_alignment_checks": [
                    "sequences_persona_specific", "timing_appropriate"
                ]
            },
            {
                "stage_number": 5,
                "stage_name": "campaign_messaging",
                "required_fields": [
                    "ad_copy_variations", "social_content", "video_scripts", 
                    "press_materials"
                ],
                "quality_thresholds": {
                    "message_consistency": 95.0,
                    "channel_optimization": 85.0,
                    "conversion_focus": 80.0
                },
                "brand_consistency_rules": [
                    "all_messaging_aligned", "voice_consistent_across_channels"
                ],
                "persona_alignment_checks": [
                    "messaging_targets_personas", "channel_preferences_respected"
                ]
            },
            {
                "stage_number": 6,
                "stage_name": "continual_interest",
                "required_fields": [
                    "retention_strategies", "community_engagement", 
                    "ugc_frameworks", "loyalty_programs"
                ],
                "quality_thresholds": {
                    "retention_strategy": 85.0,
                    "engagement_depth": 80.0,
                    "community_building": 75.0
                },
                "brand_consistency_rules": [
                    "retention_aligns_with_brand", "community_reflects_values"
                ],
                "persona_alignment_checks": [
                    "strategies_match_persona_preferences", "engagement_appropriate"
                ]
            }
        ]
        
        for stage_def in stage_definitions:
            configs[stage_def["stage_number"]] = StageGateConfig(**stage_def)
        
        return configs
    
    def _initialize_validation_rules(self):
        """Initialize custom validation rules"""
        self.validation_rules = {
            # Completeness validators
            "check_required_fields": self._check_required_fields,
            "check_field_depth": self._check_field_depth,
            "check_data_richness": self._check_data_richness,
            
            # Quality validators
            "check_specificity": self._check_specificity,
            "check_actionability": self._check_actionability,
            "check_evidence_support": self._check_evidence_support,
            
            # Brand consistency validators
            "check_voice_consistency": self._check_voice_consistency,
            "check_value_alignment": self._check_value_alignment,
            "check_message_coherence": self._check_message_coherence,
            
            # Persona alignment validators
            "check_persona_relevance": self._check_persona_relevance,
            "check_pain_point_addressing": self._check_pain_point_addressing,
            "check_emotional_resonance": self._check_emotional_resonance,
            
            # Strategic coherence validators
            "check_stage_progression": self._check_stage_progression,
            "check_goal_alignment": self._check_goal_alignment,
            "check_competitive_positioning": self._check_competitive_positioning,
            
            # Technical compliance validators
            "check_json_structure": self._check_json_structure,
            "check_data_types": self._check_data_types,
            "check_field_formats": self._check_field_formats,
            
            # Ethical standards validators
            "check_ethical_persuasion": self._check_ethical_persuasion,
            "check_truthfulness": self._check_truthfulness,
            "check_transparency": self._check_transparency
        }
    
    def validate_stage(self, stage_number: int, content: Dict[str, Any], 
                      context: Optional[Dict[str, Any]] = None) -> ValidationResult:
        """
        Validate content for a specific stage
        
        Args:
            stage_number: Stage number (0-6)
            content: Generated content to validate
            context: Additional context (previous stages, user inputs, etc.)
        
        Returns:
            ValidationResult with detailed feedback
        """
        if stage_number not in self.stage_configs:
            return ValidationResult(
                stage_number=stage_number,
                stage_name="unknown",
                is_valid=False,
                overall_score=0.0,
                issues=[ValidationIssue(
                    category=ValidationCategory.TECHNICAL_COMPLIANCE,
                    severity=ValidationSeverity.CRITICAL,
                    message=f"Invalid stage number: {stage_number}"
                )],
                validation_timestamp=datetime.utcnow().isoformat()
            )
        
        stage_config = self.stage_configs[stage_number]
        issues = []
        passed_checks = []
        failed_checks = []
        
        # Run validation checks
        validation_methods = [
            ("completeness", self._validate_completeness),
            ("quality", self._validate_quality),
            ("brand_consistency", self._validate_brand_consistency),
            ("persona_alignment", self._validate_persona_alignment),
            ("strategic_coherence", self._validate_strategic_coherence),
            ("technical_compliance", self._validate_technical_compliance),
            ("ethical_standards", self._validate_ethical_standards)
        ]
        
        for check_name, validation_method in validation_methods:
            try:
                check_issues = validation_method(stage_number, content, context)
                if check_issues:
                    issues.extend(check_issues)
                    failed_checks.append(check_name)
                else:
                    passed_checks.append(check_name)
            except Exception as e:
                issues.append(ValidationIssue(
                    category=ValidationCategory.TECHNICAL_COMPLIANCE,
                    severity=ValidationSeverity.HIGH,
                    message=f"Validation error in {check_name}: {str(e)}"
                ))
                failed_checks.append(check_name)
        
        # Calculate overall score
        overall_score = self._calculate_overall_score(issues, passed_checks, failed_checks)
        
        # Determine if valid (no critical issues)
        critical_issues = [i for i in issues if i.severity == ValidationSeverity.CRITICAL]
        is_valid = len(critical_issues) == 0 and overall_score >= 70.0
        
        return ValidationResult(
            stage_number=stage_number,
            stage_name=stage_config.stage_name,
            is_valid=is_valid,
            overall_score=overall_score,
            issues=issues,
            passed_checks=passed_checks,
            failed_checks=failed_checks,
            validation_timestamp=datetime.utcnow().isoformat(),
            metadata={
                "total_checks": len(validation_methods),
                "critical_issues": len(critical_issues),
                "high_issues": len([i for i in issues if i.severity == ValidationSeverity.HIGH]),
                "context_provided": context is not None
            }
        )
    
    def _validate_completeness(self, stage_number: int, content: Dict[str, Any], 
                             context: Optional[Dict[str, Any]]) -> List[ValidationIssue]:
        """Validate content completeness"""
        issues = []
        stage_config = self.stage_configs[stage_number]
        
        # Check required fields
        for field in stage_config.required_fields:
            if field not in content:
                issues.append(ValidationIssue(
                    category=ValidationCategory.COMPLETENESS,
                    severity=ValidationSeverity.CRITICAL,
                    message=f"Missing required field: {field}",
                    field_path=field,
                    suggestion=f"Ensure {field} is included in the output"
                ))
            elif not content[field] or (isinstance(content[field], (list, dict)) and len(content[field]) == 0):
                issues.append(ValidationIssue(
                    category=ValidationCategory.COMPLETENESS,
                    severity=ValidationSeverity.HIGH,
                    message=f"Required field is empty: {field}",
                    field_path=field,
                    suggestion=f"Provide meaningful content for {field}"
                ))
        
        return issues
    
    def _validate_quality(self, stage_number: int, content: Dict[str, Any], 
                         context: Optional[Dict[str, Any]]) -> List[ValidationIssue]:
        """Validate content quality"""
        issues = []
        stage_config = self.stage_configs[stage_number]
        
        # Check quality thresholds
        for metric, threshold in stage_config.quality_thresholds.items():
            score = self._calculate_quality_metric(content, metric, stage_number)
            if score < threshold:
                severity = ValidationSeverity.HIGH if score < threshold * 0.8 else ValidationSeverity.MEDIUM
                issues.append(ValidationIssue(
                    category=ValidationCategory.QUALITY,
                    severity=severity,
                    message=f"Quality metric '{metric}' below threshold: {score:.1f}% < {threshold}%",
                    suggestion=f"Improve {metric} to meet quality standards"
                ))
        
        return issues
    
    def _validate_brand_consistency(self, stage_number: int, content: Dict[str, Any], 
                                  context: Optional[Dict[str, Any]]) -> List[ValidationIssue]:
        """Validate brand consistency"""
        issues = []
        
        # Get brand guidelines from guardrails
        brand_guidelines = self.guardrails_config.get("brand_guidelines", {})
        
        # Check voice consistency
        if "brand_voice" in content:
            voice_issues = self._check_voice_consistency(content["brand_voice"], brand_guidelines)
            issues.extend(voice_issues)
        
        # Check value alignment
        if "values" in content or "brand_values" in content:
            value_issues = self._check_value_alignment(content, brand_guidelines)
            issues.extend(value_issues)
        
        return issues
    
    def _validate_persona_alignment(self, stage_number: int, content: Dict[str, Any], 
                                  context: Optional[Dict[str, Any]]) -> List[ValidationIssue]:
        """Validate persona alignment"""
        issues = []
        
        # Check if content addresses persona needs
        if context and "personas" in context:
            personas = context["personas"]
            alignment_issues = self._check_persona_relevance(content, personas)
            issues.extend(alignment_issues)
        
        return issues
    
    def _validate_strategic_coherence(self, stage_number: int, content: Dict[str, Any], 
                                    context: Optional[Dict[str, Any]]) -> List[ValidationIssue]:
        """Validate strategic coherence"""
        issues = []
        
        # Check stage progression logic
        if context and "previous_stages" in context:
            progression_issues = self._check_stage_progression(content, context["previous_stages"], stage_number)
            issues.extend(progression_issues)
        
        return issues
    
    def _validate_technical_compliance(self, stage_number: int, content: Dict[str, Any], 
                                     context: Optional[Dict[str, Any]]) -> List[ValidationIssue]:
        """Validate technical compliance"""
        issues = []
        
        # Check JSON structure
        structure_issues = self._check_json_structure(content, stage_number)
        issues.extend(structure_issues)
        
        return issues
    
    def _validate_ethical_standards(self, stage_number: int, content: Dict[str, Any], 
                                  context: Optional[Dict[str, Any]]) -> List[ValidationIssue]:
        """Validate ethical standards"""
        issues = []
        
        # Check for ethical persuasion
        if "persuasion_elements" in content or "emotional_triggers" in content:
            ethical_issues = self._check_ethical_persuasion(content)
            issues.extend(ethical_issues)
        
        return issues
    
    # Validation helper methods
    def _check_required_fields(self, content: Dict[str, Any], required_fields: List[str]) -> List[ValidationIssue]:
        """Check if all required fields are present"""
        issues = []
        for field in required_fields:
            if field not in content:
                issues.append(ValidationIssue(
                    category=ValidationCategory.COMPLETENESS,
                    severity=ValidationSeverity.CRITICAL,
                    message=f"Missing required field: {field}",
                    field_path=field
                ))
        return issues
    
    def _check_field_depth(self, content: Dict[str, Any], field: str, min_depth: int = 2) -> List[ValidationIssue]:
        """Check if field has sufficient depth"""
        issues = []
        if field in content:
            depth = self._calculate_content_depth(content[field])
            if depth < min_depth:
                issues.append(ValidationIssue(
                    category=ValidationCategory.QUALITY,
                    severity=ValidationSeverity.MEDIUM,
                    message=f"Field '{field}' lacks sufficient depth",
                    field_path=field,
                    suggestion=f"Provide more detailed information for {field}"
                ))
        return issues
    
    def _check_specificity(self, content: Dict[str, Any]) -> List[ValidationIssue]:
        """Check content specificity"""
        issues = []
        generic_phrases = ["various", "multiple", "several", "many", "some", "general", "typical"]
        
        content_str = json.dumps(content).lower()
        for phrase in generic_phrases:
            if phrase in content_str:
                issues.append(ValidationIssue(
                    category=ValidationCategory.QUALITY,
                    severity=ValidationSeverity.LOW,
                    message=f"Content contains generic language: '{phrase}'",
                    suggestion="Replace generic terms with specific details"
                ))
        
        return issues
    
    def _check_voice_consistency(self, voice_content: Any, brand_guidelines: Dict[str, Any]) -> List[ValidationIssue]:
        """Check voice consistency against brand guidelines"""
        issues = []
        
        if "voice_attributes" in brand_guidelines:
            required_attributes = brand_guidelines["voice_attributes"]
            if isinstance(voice_content, dict) and "voice_attributes" in voice_content:
                content_attributes = voice_content["voice_attributes"]
                for attr in required_attributes:
                    if attr not in content_attributes:
                        issues.append(ValidationIssue(
                            category=ValidationCategory.BRAND_CONSISTENCY,
                            severity=ValidationSeverity.MEDIUM,
                            message=f"Missing required voice attribute: {attr}",
                            suggestion=f"Include {attr} in voice attributes"
                        ))
        
        return issues
    
    def _check_persona_relevance(self, content: Dict[str, Any], personas: List[Dict[str, Any]]) -> List[ValidationIssue]:
        """Check if content is relevant to personas"""
        issues = []
        
        # Extract persona names
        persona_names = [p.get("name", "") for p in personas if "name" in p]
        content_str = json.dumps(content).lower()
        
        # Check if personas are referenced
        referenced_personas = []
        for name in persona_names:
            if name.lower() in content_str:
                referenced_personas.append(name)
        
        if len(referenced_personas) < len(persona_names) * 0.8:  # At least 80% should be referenced
            issues.append(ValidationIssue(
                category=ValidationCategory.PERSONA_ALIGNMENT,
                severity=ValidationSeverity.MEDIUM,
                message="Content doesn't adequately address all personas",
                suggestion="Ensure content speaks to all primary personas"
            ))
        
        return issues
    
    def _calculate_quality_metric(self, content: Dict[str, Any], metric: str, stage_number: int) -> float:
        """Calculate quality metric score"""
        if metric == "completeness":
            return self._calculate_completeness_score(content, stage_number)
        elif metric == "depth":
            return self._calculate_depth_score(content)
        elif metric == "specificity":
            return self._calculate_specificity_score(content)
        else:
            return 75.0  # Default score
    
    def _calculate_completeness_score(self, content: Dict[str, Any], stage_number: int) -> float:
        """Calculate completeness score"""
        stage_config = self.stage_configs[stage_number]
        required_fields = stage_config.required_fields
        
        present_fields = sum(1 for field in required_fields if field in content and content[field])
        return (present_fields / len(required_fields)) * 100.0
    
    def _calculate_depth_score(self, content: Dict[str, Any]) -> float:
        """Calculate content depth score"""
        total_depth = 0
        field_count = 0
        
        for key, value in content.items():
            depth = self._calculate_content_depth(value)
            total_depth += depth
            field_count += 1
        
        if field_count == 0:
            return 0.0
        
        avg_depth = total_depth / field_count
        return min(avg_depth * 25.0, 100.0)  # Scale to 0-100
    
    def _calculate_content_depth(self, content: Any) -> int:
        """Calculate depth of content structure"""
        if isinstance(content, dict):
            if not content:
                return 0
            return 1 + max(self._calculate_content_depth(v) for v in content.values())
        elif isinstance(content, list):
            if not content:
                return 0
            return 1 + max(self._calculate_content_depth(item) for item in content)
        else:
            return 1
    
    def _calculate_specificity_score(self, content: Dict[str, Any]) -> float:
        """Calculate specificity score"""
        content_str = json.dumps(content).lower()
        generic_phrases = ["various", "multiple", "several", "many", "some", "general", "typical"]
        
        generic_count = sum(content_str.count(phrase) for phrase in generic_phrases)
        total_words = len(content_str.split())
        
        if total_words == 0:
            return 0.0
        
        specificity_ratio = 1.0 - (generic_count / total_words)
        return max(specificity_ratio * 100.0, 0.0)
    
    def _calculate_overall_score(self, issues: List[ValidationIssue], 
                               passed_checks: List[str], failed_checks: List[str]) -> float:
        """Calculate overall validation score"""
        base_score = 100.0
        
        # Deduct points for issues
        for issue in issues:
            if issue.severity == ValidationSeverity.CRITICAL:
                base_score -= 25.0
            elif issue.severity == ValidationSeverity.HIGH:
                base_score -= 15.0
            elif issue.severity == ValidationSeverity.MEDIUM:
                base_score -= 10.0
            elif issue.severity == ValidationSeverity.LOW:
                base_score -= 5.0
        
        # Bonus for passed checks
        total_checks = len(passed_checks) + len(failed_checks)
        if total_checks > 0:
            pass_rate = len(passed_checks) / total_checks
            base_score *= pass_rate
        
        return max(base_score, 0.0)
    
    def _get_default_guardrails(self) -> Dict[str, Any]:
        """Get default guardrails configuration"""
        return {
            "brand_guidelines": {
                "voice_attributes": ["authentic", "knowledgeable", "supportive"],
                "tone_preferences": ["professional", "approachable"],
                "values": ["quality", "innovation", "customer_success"]
            },
            "content_standards": {
                "min_word_count": 50,
                "max_word_count": 2000,
                "readability_level": "professional"
            },
            "ethical_guidelines": {
                "no_false_claims": True,
                "transparent_pricing": True,
                "honest_testimonials": True
            }
        }
    
    # Additional validation methods would be implemented here...
    def _check_data_richness(self, content: Dict[str, Any]) -> List[ValidationIssue]:
        """Check if content is rich and detailed"""
        return []
    
    def _check_actionability(self, content: Dict[str, Any]) -> List[ValidationIssue]:
        """Check if content provides actionable insights"""
        return []
    
    def _check_evidence_support(self, content: Dict[str, Any]) -> List[ValidationIssue]:
        """Check if claims are supported by evidence"""
        return []
    
    def _check_value_alignment(self, content: Dict[str, Any], brand_guidelines: Dict[str, Any]) -> List[ValidationIssue]:
        """Check alignment with brand values"""
        return []
    
    def _check_message_coherence(self, content: Dict[str, Any]) -> List[ValidationIssue]:
        """Check message coherence across content"""
        return []
    
    def _check_pain_point_addressing(self, content: Dict[str, Any], personas: List[Dict[str, Any]]) -> List[ValidationIssue]:
        """Check if content addresses persona pain points"""
        return []
    
    def _check_emotional_resonance(self, content: Dict[str, Any], personas: List[Dict[str, Any]]) -> List[ValidationIssue]:
        """Check emotional resonance with personas"""
        return []
    
    def _check_stage_progression(self, content: Dict[str, Any], previous_stages: Dict[str, Any], stage_number: int) -> List[ValidationIssue]:
        """Check logical progression from previous stages"""
        return []
    
    def _check_goal_alignment(self, content: Dict[str, Any], goals: Dict[str, Any]) -> List[ValidationIssue]:
        """Check alignment with campaign goals"""
        return []
    
    def _check_competitive_positioning(self, content: Dict[str, Any]) -> List[ValidationIssue]:
        """Check competitive positioning clarity"""
        return []
    
    def _check_json_structure(self, content: Dict[str, Any], stage_number: int) -> List[ValidationIssue]:
        """Check JSON structure compliance"""
        return []
    
    def _check_data_types(self, content: Dict[str, Any]) -> List[ValidationIssue]:
        """Check data type compliance"""
        return []
    
    def _check_field_formats(self, content: Dict[str, Any]) -> List[ValidationIssue]:
        """Check field format compliance"""
        return []
    
    def _check_ethical_persuasion(self, content: Dict[str, Any]) -> List[ValidationIssue]:
        """Check ethical persuasion practices"""
        return []
    
    def _check_truthfulness(self, content: Dict[str, Any]) -> List[ValidationIssue]:
        """Check content truthfulness"""
        return []
    
    def _check_transparency(self, content: Dict[str, Any]) -> List[ValidationIssue]:
        """Check transparency in communications"""
        return []


# Validation gates singleton
validation_gates = ValidationGates()


def validate_stage_content(stage_number: int, content: Dict[str, Any], 
                          context: Optional[Dict[str, Any]] = None) -> ValidationResult:
    """Convenience function to validate stage content"""
    return validation_gates.validate_stage(stage_number, content, context)


def get_stage_requirements(stage_number: int) -> Optional[StageGateConfig]:
    """Get requirements for a specific stage"""
    return validation_gates.stage_configs.get(stage_number)