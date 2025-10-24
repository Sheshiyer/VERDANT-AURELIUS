"""
Verdant Aurelius File Validator
Comprehensive validation system for YAML configs, assets, and file constraints.
"""

import os
import yaml
import json
import mimetypes
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple, Union
from dataclasses import dataclass, field
from enum import Enum
import jsonschema
from jsonschema import validate, ValidationError as JSONValidationError
import magic  # python-magic for file type detection
import hashlib
from PIL import Image
import re


class ValidationSeverity(Enum):
    """Validation error severity levels"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class FileType(Enum):
    """Supported file types"""
    YAML = "yaml"
    JSON = "json"
    MARKDOWN = "markdown"
    IMAGE = "image"
    PDF = "pdf"
    TEXT = "text"
    UNKNOWN = "unknown"


@dataclass
class ValidationIssue:
    """Individual validation issue"""
    severity: ValidationSeverity
    message: str
    field_path: str = ""
    suggested_fix: str = ""
    auto_fixable: bool = False
    line_number: Optional[int] = None
    column_number: Optional[int] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "severity": self.severity.value,
            "message": self.message,
            "field_path": self.field_path,
            "suggested_fix": self.suggested_fix,
            "auto_fixable": self.auto_fixable,
            "line_number": self.line_number,
            "column_number": self.column_number
        }


@dataclass
class ValidationResult:
    """Validation result container"""
    is_valid: bool
    file_path: str
    file_type: FileType
    issues: List[ValidationIssue] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    auto_fixes_available: List[str] = field(default_factory=list)
    
    def add_issue(self, severity: ValidationSeverity, message: str, **kwargs):
        """Add a validation issue"""
        issue = ValidationIssue(severity=severity, message=message, **kwargs)
        self.issues.append(issue)
        
        if severity in [ValidationSeverity.ERROR, ValidationSeverity.CRITICAL]:
            self.is_valid = False
    
    def get_issues_by_severity(self, severity: ValidationSeverity) -> List[ValidationIssue]:
        """Get issues by severity level"""
        return [issue for issue in self.issues if issue.severity == severity]
    
    def has_critical_issues(self) -> bool:
        """Check if there are critical issues"""
        return any(issue.severity == ValidationSeverity.CRITICAL for issue in self.issues)
    
    def has_errors(self) -> bool:
        """Check if there are errors"""
        return any(issue.severity in [ValidationSeverity.ERROR, ValidationSeverity.CRITICAL] for issue in self.issues)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_valid": self.is_valid,
            "file_path": self.file_path,
            "file_type": self.file_type.value,
            "issues": [issue.to_dict() for issue in self.issues],
            "metadata": self.metadata,
            "auto_fixes_available": self.auto_fixes_available
        }


class SchemaRegistry:
    """Registry for validation schemas"""
    
    BRAND_CONFIG_SCHEMA = {
        "type": "object",
        "required": ["brand", "pipeline"],
        "properties": {
            "brand": {
                "type": "object",
                "required": ["name"],
                "properties": {
                    "name": {"type": "string", "minLength": 1, "maxLength": 100},
                    "description": {"type": "string", "maxLength": 500},
                    "target_audience": {"type": "string", "maxLength": 200},
                    "unique_value_prop": {"type": "string", "maxLength": 300},
                    "brand_voice": {"type": "string", "maxLength": 200},
                    "industry": {"type": "string", "maxLength": 100},
                    "company_size": {"type": "string", "enum": ["startup", "small", "medium", "large", "enterprise"]},
                    "budget_range": {"type": "string", "enum": ["low", "medium", "high", "premium"]},
                    "launch_timeline": {"type": "string", "maxLength": 100}
                }
            },
            "pipeline": {
                "type": "object",
                "required": ["stages", "model"],
                "properties": {
                    "stages": {
                        "type": "array",
                        "items": {"type": "string"},
                        "minItems": 1
                    },
                    "model": {
                        "type": "string",
                        "enum": ["claude-sonnet-4.5", "gpt-4", "claude-opus", "gpt-4-turbo"]
                    },
                    "output_format": {
                        "type": "string",
                        "enum": ["markdown", "json", "html"]
                    },
                    "temperature": {"type": "number", "minimum": 0, "maximum": 2},
                    "max_tokens": {"type": "integer", "minimum": 100, "maximum": 8000}
                }
            },
            "integrations": {
                "type": "object",
                "properties": {
                    "gramax": {"type": "boolean"},
                    "git_repo": {"type": "string"},
                    "webhook_url": {"type": "string", "format": "uri"}
                }
            }
        }
    }
    
    GUARDRAILS_SCHEMA = {
        "type": "object",
        "required": ["validation", "content_rules"],
        "properties": {
            "validation": {
                "type": "object",
                "properties": {
                    "tone_consistency": {
                        "type": "object",
                        "required": ["enabled", "severity"],
                        "properties": {
                            "enabled": {"type": "boolean"},
                            "severity": {"type": "string", "enum": ["soft", "hard"]},
                            "threshold": {"type": "number", "minimum": 0, "maximum": 1}
                        }
                    },
                    "persona_specificity": {
                        "type": "object",
                        "required": ["enabled", "severity"],
                        "properties": {
                            "enabled": {"type": "boolean"},
                            "severity": {"type": "string", "enum": ["soft", "hard"]},
                            "min_specificity_score": {"type": "number", "minimum": 0, "maximum": 1}
                        }
                    },
                    "brand_voice_compliance": {
                        "type": "object",
                        "required": ["enabled", "severity"],
                        "properties": {
                            "enabled": {"type": "boolean"},
                            "severity": {"type": "string", "enum": ["soft", "hard"]},
                            "voice_keywords": {"type": "array", "items": {"type": "string"}}
                        }
                    }
                }
            },
            "content_rules": {
                "type": "object",
                "required": ["max_length"],
                "properties": {
                    "max_length": {
                        "type": "object",
                        "properties": {
                            "email": {"type": "integer", "minimum": 50, "maximum": 2000},
                            "ad_copy": {"type": "integer", "minimum": 10, "maximum": 500},
                            "social": {"type": "integer", "minimum": 10, "maximum": 500},
                            "blog_post": {"type": "integer", "minimum": 100, "maximum": 5000}
                        }
                    },
                    "required_elements": {
                        "type": "array",
                        "items": {"type": "string"}
                    },
                    "forbidden_words": {
                        "type": "array",
                        "items": {"type": "string"}
                    },
                    "sentiment_requirements": {
                        "type": "object",
                        "properties": {
                            "min_positive_score": {"type": "number", "minimum": -1, "maximum": 1},
                            "max_negative_score": {"type": "number", "minimum": -1, "maximum": 1}
                        }
                    }
                }
            },
            "gramax_constraints": {
                "type": "object",
                "properties": {
                    "max_sidebar_depth": {"type": "integer", "minimum": 1, "maximum": 6},
                    "supported_callouts": {
                        "type": "array",
                        "items": {"type": "string"}
                    },
                    "max_file_size_mb": {"type": "number", "minimum": 0.1, "maximum": 100}
                }
            }
        }
    }
    
    VARIABLE_MAPPING_SCHEMA = {
        "type": "object",
        "required": ["variables", "stage_dependencies"],
        "properties": {
            "variables": {
                "type": "object",
                "patternProperties": {
                    "^[a-zA-Z_][a-zA-Z0-9_]*$": {
                        "type": "object",
                        "required": ["type", "required"],
                        "properties": {
                            "type": {"type": "string", "enum": ["string", "number", "boolean", "array", "object"]},
                            "required": {"type": "boolean"},
                            "default": {},
                            "description": {"type": "string"},
                            "validation": {
                                "type": "object",
                                "properties": {
                                    "min_length": {"type": "integer"},
                                    "max_length": {"type": "integer"},
                                    "pattern": {"type": "string"},
                                    "enum": {"type": "array"}
                                }
                            },
                            "source": {"type": "string", "enum": ["user_input", "mcp_tool", "web_scraper", "default"]},
                            "confidence_threshold": {"type": "number", "minimum": 0, "maximum": 1}
                        }
                    }
                }
            },
            "stage_dependencies": {
                "type": "object",
                "patternProperties": {
                    "^\\d{2}-[a-zA-Z-]+$": {
                        "type": "array",
                        "items": {"type": "string"}
                    }
                }
            },
            "data_sources": {
                "type": "object",
                "properties": {
                    "mcp_tools": {"type": "array", "items": {"type": "string"}},
                    "web_scrapers": {"type": "array", "items": {"type": "string"}},
                    "external_apis": {"type": "array", "items": {"type": "string"}}
                }
            }
        }
    }
    
    @classmethod
    def get_schema(cls, schema_name: str) -> Optional[Dict[str, Any]]:
        """Get schema by name"""
        schemas = {
            "brand-config": cls.BRAND_CONFIG_SCHEMA,
            "guardrails": cls.GUARDRAILS_SCHEMA,
            "variable-mapping": cls.VARIABLE_MAPPING_SCHEMA
        }
        return schemas.get(schema_name)


class FileConstraints:
    """File size and type constraints"""
    
    MAX_FILE_SIZES = {
        FileType.YAML: 1024 * 1024,  # 1MB
        FileType.JSON: 1024 * 1024,  # 1MB
        FileType.MARKDOWN: 5 * 1024 * 1024,  # 5MB
        FileType.IMAGE: 10 * 1024 * 1024,  # 10MB
        FileType.PDF: 50 * 1024 * 1024,  # 50MB
        FileType.TEXT: 1024 * 1024,  # 1MB
    }
    
    ALLOWED_IMAGE_FORMATS = ['JPEG', 'PNG', 'GIF', 'BMP', 'TIFF', 'SVG']
    MAX_IMAGE_DIMENSIONS = (4096, 4096)  # width, height
    
    REQUIRED_CONFIG_FILES = [
        "brand-config.yaml",
        "guardrails.yaml", 
        "variable-mapping.yaml"
    ]
    
    OPTIONAL_CONFIG_FILES = [
        "model-config.json",
        "pipeline-config.yaml",
        "integration-config.yaml"
    ]


class FileValidator:
    """Comprehensive file validation system"""
    
    def __init__(self):
        self.schema_registry = SchemaRegistry()
        self.constraints = FileConstraints()
    
    def validate_file(self, file_path: Union[str, Path]) -> ValidationResult:
        """Validate a single file"""
        file_path = Path(file_path)
        
        if not file_path.exists():
            result = ValidationResult(
                is_valid=False,
                file_path=str(file_path),
                file_type=FileType.UNKNOWN
            )
            result.add_issue(
                ValidationSeverity.CRITICAL,
                f"File does not exist: {file_path}"
            )
            return result
        
        # Detect file type
        file_type = self._detect_file_type(file_path)
        
        result = ValidationResult(
            is_valid=True,
            file_path=str(file_path),
            file_type=file_type
        )
        
        # Basic file validation
        self._validate_file_basic(file_path, result)
        
        # Type-specific validation
        if file_type == FileType.YAML:
            self._validate_yaml_file(file_path, result)
        elif file_type == FileType.JSON:
            self._validate_json_file(file_path, result)
        elif file_type == FileType.IMAGE:
            self._validate_image_file(file_path, result)
        elif file_type == FileType.MARKDOWN:
            self._validate_markdown_file(file_path, result)
        elif file_type == FileType.PDF:
            self._validate_pdf_file(file_path, result)
        
        return result
    
    def validate_brand_folder(self, brand_path: Union[str, Path]) -> Dict[str, ValidationResult]:
        """Validate entire brand folder structure"""
        brand_path = Path(brand_path)
        results = {}
        
        if not brand_path.exists():
            results["folder"] = ValidationResult(
                is_valid=False,
                file_path=str(brand_path),
                file_type=FileType.UNKNOWN
            )
            results["folder"].add_issue(
                ValidationSeverity.CRITICAL,
                f"Brand folder does not exist: {brand_path}"
            )
            return results
        
        # Validate folder structure
        results["structure"] = self._validate_folder_structure(brand_path)
        
        # Validate required config files
        configs_path = brand_path / "configs"
        if configs_path.exists():
            for config_file in self.constraints.REQUIRED_CONFIG_FILES:
                config_path = configs_path / config_file
                if config_path.exists():
                    results[config_file] = self.validate_file(config_path)
                else:
                    results[config_file] = ValidationResult(
                        is_valid=False,
                        file_path=str(config_path),
                        file_type=FileType.YAML
                    )
                    results[config_file].add_issue(
                        ValidationSeverity.ERROR,
                        f"Required config file missing: {config_file}",
                        suggested_fix=f"Create {config_file} with required fields",
                        auto_fixable=True
                    )
        
        # Validate optional files
        for folder_name in ["templates", "assets", "outputs", "references"]:
            folder_path = brand_path / folder_name
            if folder_path.exists():
                for file_path in folder_path.iterdir():
                    if file_path.is_file() and not file_path.name.startswith('.'):
                        results[f"{folder_name}/{file_path.name}"] = self.validate_file(file_path)
        
        return results
    
    def validate_yaml_schema(self, yaml_content: Dict[str, Any], schema_name: str) -> ValidationResult:
        """Validate YAML content against schema"""
        result = ValidationResult(
            is_valid=True,
            file_path=f"schema:{schema_name}",
            file_type=FileType.YAML
        )
        
        schema = self.schema_registry.get_schema(schema_name)
        if not schema:
            result.add_issue(
                ValidationSeverity.ERROR,
                f"Unknown schema: {schema_name}"
            )
            return result
        
        try:
            validate(instance=yaml_content, schema=schema)
        except JSONValidationError as e:
            result.add_issue(
                ValidationSeverity.ERROR,
                f"Schema validation failed: {e.message}",
                field_path=".".join(str(p) for p in e.absolute_path),
                suggested_fix=self._generate_schema_fix_suggestion(e, schema)
            )
        
        return result
    
    def get_auto_fixes(self, validation_result: ValidationResult) -> List[Dict[str, Any]]:
        """Get available auto-fixes for validation issues"""
        auto_fixes = []
        
        for issue in validation_result.issues:
            if issue.auto_fixable:
                auto_fixes.append({
                    "issue": issue.to_dict(),
                    "fix_type": self._determine_fix_type(issue),
                    "fix_data": self._generate_fix_data(issue, validation_result)
                })
        
        return auto_fixes
    
    def apply_auto_fix(self, file_path: Union[str, Path], fix_data: Dict[str, Any]) -> bool:
        """Apply an auto-fix to a file"""
        try:
            file_path = Path(file_path)
            fix_type = fix_data.get("fix_type")
            
            if fix_type == "create_missing_file":
                return self._create_missing_file(file_path, fix_data)
            elif fix_type == "fix_yaml_syntax":
                return self._fix_yaml_syntax(file_path, fix_data)
            elif fix_type == "add_missing_field":
                return self._add_missing_field(file_path, fix_data)
            elif fix_type == "fix_file_permissions":
                return self._fix_file_permissions(file_path, fix_data)
            
            return False
            
        except Exception as e:
            print(f"Error applying auto-fix: {e}")
            return False
    
    def generate_remediation_guide(self, validation_results: Dict[str, ValidationResult]) -> Dict[str, Any]:
        """Generate step-by-step remediation guide"""
        guide = {
            "critical_issues": [],
            "error_issues": [],
            "warning_issues": [],
            "steps": [],
            "estimated_time": 0,
            "auto_fixable_count": 0
        }
        
        # Collect issues by severity
        for file_name, result in validation_results.items():
            for issue in result.issues:
                issue_data = {
                    "file": file_name,
                    "issue": issue.to_dict()
                }
                
                if issue.severity == ValidationSeverity.CRITICAL:
                    guide["critical_issues"].append(issue_data)
                elif issue.severity == ValidationSeverity.ERROR:
                    guide["error_issues"].append(issue_data)
                elif issue.severity == ValidationSeverity.WARNING:
                    guide["warning_issues"].append(issue_data)
                
                if issue.auto_fixable:
                    guide["auto_fixable_count"] += 1
        
        # Generate remediation steps
        guide["steps"] = self._generate_remediation_steps(guide)
        guide["estimated_time"] = self._estimate_remediation_time(guide)
        
        return guide
    
    # Private methods
    def _detect_file_type(self, file_path: Path) -> FileType:
        """Detect file type from extension and content"""
        extension = file_path.suffix.lower()
        
        type_map = {
            '.yaml': FileType.YAML,
            '.yml': FileType.YAML,
            '.json': FileType.JSON,
            '.md': FileType.MARKDOWN,
            '.markdown': FileType.MARKDOWN,
            '.jpg': FileType.IMAGE,
            '.jpeg': FileType.IMAGE,
            '.png': FileType.IMAGE,
            '.gif': FileType.IMAGE,
            '.bmp': FileType.IMAGE,
            '.tiff': FileType.IMAGE,
            '.svg': FileType.IMAGE,
            '.pdf': FileType.PDF,
            '.txt': FileType.TEXT,
        }
        
        return type_map.get(extension, FileType.UNKNOWN)
    
    def _validate_file_basic(self, file_path: Path, result: ValidationResult):
        """Basic file validation (size, permissions, etc.)"""
        try:
            stat = file_path.stat()
            
            # Check file size
            max_size = self.constraints.MAX_FILE_SIZES.get(result.file_type, 1024 * 1024)
            if stat.st_size > max_size:
                result.add_issue(
                    ValidationSeverity.ERROR,
                    f"File size ({stat.st_size} bytes) exceeds maximum ({max_size} bytes)",
                    suggested_fix="Reduce file size or split into smaller files"
                )
            
            # Check file permissions
            if not os.access(file_path, os.R_OK):
                result.add_issue(
                    ValidationSeverity.ERROR,
                    "File is not readable",
                    suggested_fix="Check file permissions",
                    auto_fixable=True
                )
            
            # Store metadata
            result.metadata.update({
                "size_bytes": stat.st_size,
                "created_at": stat.st_ctime,
                "modified_at": stat.st_mtime,
                "permissions": oct(stat.st_mode)[-3:]
            })
            
        except Exception as e:
            result.add_issue(
                ValidationSeverity.ERROR,
                f"Error accessing file: {str(e)}"
            )
    
    def _validate_yaml_file(self, file_path: Path, result: ValidationResult):
        """Validate YAML file syntax and schema"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = yaml.safe_load(f)
            
            if content is None:
                result.add_issue(
                    ValidationSeverity.WARNING,
                    "YAML file is empty"
                )
                return
            
            # Schema validation for known config files
            file_name = file_path.name
            schema_map = {
                "brand-config.yaml": "brand-config",
                "guardrails.yaml": "guardrails",
                "variable-mapping.yaml": "variable-mapping"
            }
            
            if file_name in schema_map:
                schema_result = self.validate_yaml_schema(content, schema_map[file_name])
                result.issues.extend(schema_result.issues)
                if not schema_result.is_valid:
                    result.is_valid = False
            
            result.metadata["yaml_keys"] = list(content.keys()) if isinstance(content, dict) else []
            
        except yaml.YAMLError as e:
            result.add_issue(
                ValidationSeverity.ERROR,
                f"YAML syntax error: {str(e)}",
                line_number=getattr(e, 'problem_mark', {}).get('line'),
                column_number=getattr(e, 'problem_mark', {}).get('column'),
                suggested_fix="Fix YAML syntax errors",
                auto_fixable=True
            )
        except Exception as e:
            result.add_issue(
                ValidationSeverity.ERROR,
                f"Error reading YAML file: {str(e)}"
            )
    
    def _validate_json_file(self, file_path: Path, result: ValidationResult):
        """Validate JSON file syntax"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = json.load(f)
            
            result.metadata["json_keys"] = list(content.keys()) if isinstance(content, dict) else []
            
        except json.JSONDecodeError as e:
            result.add_issue(
                ValidationSeverity.ERROR,
                f"JSON syntax error: {str(e)}",
                line_number=e.lineno,
                column_number=e.colno,
                suggested_fix="Fix JSON syntax errors",
                auto_fixable=True
            )
        except Exception as e:
            result.add_issue(
                ValidationSeverity.ERROR,
                f"Error reading JSON file: {str(e)}"
            )
    
    def _validate_image_file(self, file_path: Path, result: ValidationResult):
        """Validate image file"""
        try:
            with Image.open(file_path) as img:
                # Check format
                if img.format not in self.constraints.ALLOWED_IMAGE_FORMATS:
                    result.add_issue(
                        ValidationSeverity.WARNING,
                        f"Image format '{img.format}' may not be supported",
                        suggested_fix=f"Convert to one of: {', '.join(self.constraints.ALLOWED_IMAGE_FORMATS)}"
                    )
                
                # Check dimensions
                width, height = img.size
                max_width, max_height = self.constraints.MAX_IMAGE_DIMENSIONS
                
                if width > max_width or height > max_height:
                    result.add_issue(
                        ValidationSeverity.WARNING,
                        f"Image dimensions ({width}x{height}) exceed recommended maximum ({max_width}x{max_height})",
                        suggested_fix="Resize image to recommended dimensions"
                    )
                
                result.metadata.update({
                    "format": img.format,
                    "dimensions": [width, height],
                    "mode": img.mode
                })
                
        except Exception as e:
            result.add_issue(
                ValidationSeverity.ERROR,
                f"Error validating image: {str(e)}"
            )
    
    def _validate_markdown_file(self, file_path: Path, result: ValidationResult):
        """Validate Markdown file"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Basic Markdown validation
            lines = content.split('\n')
            
            # Check for frontmatter
            has_frontmatter = content.startswith('---')
            
            # Count headers
            header_counts = {}
            for line in lines:
                if line.strip().startswith('#'):
                    level = len(line) - len(line.lstrip('#'))
                    header_counts[level] = header_counts.get(level, 0) + 1
            
            result.metadata.update({
                "line_count": len(lines),
                "has_frontmatter": has_frontmatter,
                "header_counts": header_counts,
                "word_count": len(content.split())
            })
            
        except Exception as e:
            result.add_issue(
                ValidationSeverity.ERROR,
                f"Error validating Markdown: {str(e)}"
            )
    
    def _validate_pdf_file(self, file_path: Path, result: ValidationResult):
        """Validate PDF file"""
        try:
            # Basic PDF validation - just check if it's a valid PDF
            with open(file_path, 'rb') as f:
                header = f.read(4)
                if header != b'%PDF':
                    result.add_issue(
                        ValidationSeverity.ERROR,
                        "File does not appear to be a valid PDF"
                    )
            
            result.metadata["is_pdf"] = True
            
        except Exception as e:
            result.add_issue(
                ValidationSeverity.ERROR,
                f"Error validating PDF: {str(e)}"
            )
    
    def _validate_folder_structure(self, brand_path: Path) -> ValidationResult:
        """Validate brand folder structure"""
        result = ValidationResult(
            is_valid=True,
            file_path=str(brand_path),
            file_type=FileType.UNKNOWN
        )
        
        required_folders = ["configs", "templates", "assets", "outputs", "references"]
        
        for folder_name in required_folders:
            folder_path = brand_path / folder_name
            if not folder_path.exists():
                result.add_issue(
                    ValidationSeverity.ERROR,
                    f"Required folder missing: {folder_name}",
                    suggested_fix=f"Create folder: {folder_name}",
                    auto_fixable=True
                )
            elif not folder_path.is_dir():
                result.add_issue(
                    ValidationSeverity.ERROR,
                    f"Path exists but is not a folder: {folder_name}"
                )
        
        return result
    
    def _generate_schema_fix_suggestion(self, error: JSONValidationError, schema: Dict[str, Any]) -> str:
        """Generate fix suggestion for schema validation error"""
        if "required" in error.message:
            missing_field = error.message.split("'")[1] if "'" in error.message else "unknown"
            return f"Add required field: {missing_field}"
        elif "enum" in error.message:
            return f"Use one of the allowed values: {error.schema.get('enum', [])}"
        elif "type" in error.message:
            expected_type = error.schema.get('type', 'unknown')
            return f"Change value to type: {expected_type}"
        else:
            return "Fix validation error according to schema requirements"
    
    def _determine_fix_type(self, issue: ValidationIssue) -> str:
        """Determine the type of auto-fix needed"""
        if "missing" in issue.message.lower():
            return "create_missing_file"
        elif "syntax error" in issue.message.lower():
            if "yaml" in issue.message.lower():
                return "fix_yaml_syntax"
            elif "json" in issue.message.lower():
                return "fix_json_syntax"
        elif "required field" in issue.message.lower():
            return "add_missing_field"
        elif "permissions" in issue.message.lower():
            return "fix_file_permissions"
        else:
            return "manual_fix_required"
    
    def _generate_fix_data(self, issue: ValidationIssue, result: ValidationResult) -> Dict[str, Any]:
        """Generate data needed for auto-fix"""
        fix_type = self._determine_fix_type(issue)
        
        if fix_type == "create_missing_file":
            return {
                "template_content": self._get_template_content(result.file_path),
                "file_type": result.file_type.value
            }
        elif fix_type == "add_missing_field":
            return {
                "field_path": issue.field_path,
                "suggested_value": self._get_default_field_value(issue.field_path)
            }
        else:
            return {}
    
    def _get_template_content(self, file_path: str) -> str:
        """Get template content for missing files"""
        file_name = Path(file_path).name
        
        templates = {
            "brand-config.yaml": """brand:
  name: "Your Brand Name"
  description: "Brief brand description"
  target_audience: "Target audience description"
  unique_value_prop: "What makes your brand unique"
  brand_voice: "Brand voice and tone"

pipeline:
  stages:
    - "00-foundation"
    - "01-market-understanding"
    - "02-product-detailing"
    - "03-compelling-copy"
    - "04-email-strategy"
    - "05-campaign-messaging"
    - "06-continual-interest"
  model: "claude-sonnet-4.5"
  output_format: "markdown"
""",
            "guardrails.yaml": """validation:
  tone_consistency:
    enabled: true
    severity: "hard"
  persona_specificity:
    enabled: true
    severity: "hard"
  brand_voice_compliance:
    enabled: true
    severity: "hard"

content_rules:
  max_length:
    email: 500
    ad_copy: 150
    social: 280
  required_elements:
    - "call_to_action"
    - "brand_mention"
  forbidden_words: []
""",
            "variable-mapping.yaml": """variables:
  product_name:
    type: "string"
    required: true
    description: "Name of the product or service"
  target_demographic:
    type: "string"
    required: true
    description: "Primary target demographic"
  main_challenge:
    type: "string"
    required: true
    description: "Main challenge the product solves"

stage_dependencies:
  "01-market-understanding":
    - "product_name"
    - "target_demographic"
  "02-product-detailing":
    - "product_name"
    - "main_challenge"
"""
        }
        
        return templates.get(file_name, "# Template content\n")
    
    def _get_default_field_value(self, field_path: str) -> Any:
        """Get default value for missing field"""
        defaults = {
            "brand.name": "Your Brand Name",
            "brand.description": "Brief brand description",
            "pipeline.model": "claude-sonnet-4.5",
            "pipeline.output_format": "markdown",
            "validation.tone_consistency.enabled": True,
            "validation.tone_consistency.severity": "hard"
        }
        
        return defaults.get(field_path, "")
    
    def _create_missing_file(self, file_path: Path, fix_data: Dict[str, Any]) -> bool:
        """Create missing file with template content"""
        try:
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            content = fix_data.get("template_content", "")
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            return True
        except Exception as e:
            print(f"Error creating file: {e}")
            return False
    
    def _fix_yaml_syntax(self, file_path: Path, fix_data: Dict[str, Any]) -> bool:
        """Attempt to fix basic YAML syntax errors"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Basic YAML fixes
            lines = content.split('\n')
            fixed_lines = []
            
            for line in lines:
                # Fix common indentation issues
                if line.strip() and not line.startswith(' ') and ':' in line:
                    # Ensure proper spacing after colon
                    if ':' in line and not ': ' in line:
                        line = line.replace(':', ': ')
                
                fixed_lines.append(line)
            
            fixed_content = '\n'.join(fixed_lines)
            
            # Test if the fix worked
            yaml.safe_load(fixed_content)
            
            # Write fixed content
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(fixed_content)
            
            return True
            
        except Exception as e:
            print(f"Error fixing YAML syntax: {e}")
            return False
    
    def _add_missing_field(self, file_path: Path, fix_data: Dict[str, Any]) -> bool:
        """Add missing field to YAML/JSON file"""
        try:
            field_path = fix_data.get("field_path", "")
            suggested_value = fix_data.get("suggested_value", "")
            
            if file_path.suffix.lower() in ['.yaml', '.yml']:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = yaml.safe_load(f) or {}
                
                # Add missing field
                keys = field_path.split('.')
                current = content
                for key in keys[:-1]:
                    if key not in current:
                        current[key] = {}
                    current = current[key]
                
                current[keys[-1]] = suggested_value
                
                with open(file_path, 'w', encoding='utf-8') as f:
                    yaml.dump(content, f, default_flow_style=False)
                
                return True
            
        except Exception as e:
            print(f"Error adding missing field: {e}")
            return False
    
    def _fix_file_permissions(self, file_path: Path, fix_data: Dict[str, Any]) -> bool:
        """Fix file permissions"""
        try:
            # Make file readable
            current_mode = file_path.stat().st_mode
            new_mode = current_mode | 0o644  # Add read permissions
            file_path.chmod(new_mode)
            return True
        except Exception as e:
            print(f"Error fixing permissions: {e}")
            return False
    
    def _generate_remediation_steps(self, guide: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate step-by-step remediation guide"""
        steps = []
        
        # Step 1: Fix critical issues first
        if guide["critical_issues"]:
            steps.append({
                "step": 1,
                "title": "Fix Critical Issues",
                "description": "Address critical issues that prevent the brand from functioning",
                "issues": guide["critical_issues"],
                "estimated_minutes": len(guide["critical_issues"]) * 5
            })
        
        # Step 2: Fix errors
        if guide["error_issues"]:
            steps.append({
                "step": len(steps) + 1,
                "title": "Fix Configuration Errors",
                "description": "Resolve configuration and validation errors",
                "issues": guide["error_issues"],
                "estimated_minutes": len(guide["error_issues"]) * 3
            })
        
        # Step 3: Address warnings
        if guide["warning_issues"]:
            steps.append({
                "step": len(steps) + 1,
                "title": "Address Warnings (Optional)",
                "description": "Improve configuration by addressing warnings",
                "issues": guide["warning_issues"],
                "estimated_minutes": len(guide["warning_issues"]) * 2
            })
        
        return steps
    
    def _estimate_remediation_time(self, guide: Dict[str, Any]) -> int:
        """Estimate total remediation time in minutes"""
        total_time = 0
        
        # Critical issues: 5 minutes each
        total_time += len(guide["critical_issues"]) * 5
        
        # Error issues: 3 minutes each
        total_time += len(guide["error_issues"]) * 3
        
        # Warning issues: 2 minutes each
        total_time += len(guide["warning_issues"]) * 2
        
        # Add buffer time
        total_time = int(total_time * 1.2)  # 20% buffer
        
        return total_time