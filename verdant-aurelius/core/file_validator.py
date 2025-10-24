"""
File Validation System for Verdant Aurelius
Provides comprehensive file validation with schema checking, content analysis, and remediation guidance.
"""

import os
import json
import yaml
import mimetypes
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple, Union
from dataclasses import dataclass, field
from datetime import datetime
import hashlib
import magic
import logging

@dataclass
class ValidationResult:
    """Result of file validation"""
    is_valid: bool
    file_path: str
    file_type: str
    mime_type: str
    size_bytes: int
    checksum: str
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    suggestions: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    validation_timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

@dataclass
class FileConstraints:
    """File validation constraints"""
    max_size_bytes: Optional[int] = None
    min_size_bytes: Optional[int] = None
    allowed_extensions: Optional[List[str]] = None
    allowed_mime_types: Optional[List[str]] = None
    required_schema: Optional[Dict[str, Any]] = None
    custom_validators: List[str] = field(default_factory=list)

class FileValidator:
    """Enhanced file validator with schema validation and content analysis"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # Default constraints for different file types
        self.default_constraints = {
            'config': FileConstraints(
                max_size_bytes=1024 * 1024,  # 1MB
                allowed_extensions=['.json', '.yaml', '.yml', '.toml'],
                allowed_mime_types=['application/json', 'text/yaml', 'text/plain']
            ),
            'template': FileConstraints(
                max_size_bytes=5 * 1024 * 1024,  # 5MB
                allowed_extensions=['.md', '.html', '.txt', '.jinja2', '.j2'],
                allowed_mime_types=['text/markdown', 'text/html', 'text/plain']
            ),
            'asset': FileConstraints(
                max_size_bytes=50 * 1024 * 1024,  # 50MB
                allowed_extensions=['.png', '.jpg', '.jpeg', '.svg', '.gif', '.webp'],
                allowed_mime_types=['image/png', 'image/jpeg', 'image/svg+xml', 'image/gif', 'image/webp']
            ),
            'document': FileConstraints(
                max_size_bytes=10 * 1024 * 1024,  # 10MB
                allowed_extensions=['.pdf', '.docx', '.doc', '.txt', '.md'],
                allowed_mime_types=['application/pdf', 'application/msword', 'text/plain', 'text/markdown']
            ),
            'media': FileConstraints(
                max_size_bytes=100 * 1024 * 1024,  # 100MB
                allowed_extensions=['.mp4', '.avi', '.mov', '.mp3', '.wav', '.ogg'],
                allowed_mime_types=['video/mp4', 'video/avi', 'video/quicktime', 'audio/mpeg', 'audio/wav']
            )
        }
        
        # Schema validators for different file types
        self.schema_validators = {
            'brand_config': self._validate_brand_config_schema,
            'pipeline_config': self._validate_pipeline_config_schema,
            'template_metadata': self._validate_template_metadata_schema,
            'asset_metadata': self._validate_asset_metadata_schema
        }
    
    def validate_file(
        self, 
        file_path: str, 
        file_type: Optional[str] = None,
        constraints: Optional[FileConstraints] = None,
        schema_type: Optional[str] = None
    ) -> ValidationResult:
        """Comprehensive file validation"""
        
        path = Path(file_path)
        
        # Initialize result
        result = ValidationResult(
            is_valid=True,
            file_path=str(path),
            file_type=file_type or self._detect_file_type(path),
            mime_type="",
            size_bytes=0,
            checksum=""
        )
        
        try:
            # Check if file exists
            if not path.exists():
                result.is_valid = False
                result.errors.append(f"File does not exist: {file_path}")
                return result
            
            # Get file stats
            stat = path.stat()
            result.size_bytes = stat.st_size
            result.mime_type = self._get_mime_type(path)
            result.checksum = self._calculate_checksum(path)
            
            # Apply constraints
            if not constraints and result.file_type in self.default_constraints:
                constraints = self.default_constraints[result.file_type]
            
            if constraints:
                self._validate_constraints(path, result, constraints)
            
            # Validate content based on file type
            self._validate_content(path, result)
            
            # Schema validation if specified
            if schema_type and schema_type in self.schema_validators:
                self.schema_validators[schema_type](path, result)
            
            # Security checks
            self._security_checks(path, result)
            
            # Performance analysis
            self._performance_analysis(path, result)
            
            # Generate suggestions
            self._generate_suggestions(result)
            
        except Exception as e:
            result.is_valid = False
            result.errors.append(f"Validation error: {str(e)}")
            self.logger.error(f"File validation failed for {file_path}: {e}")
        
        return result
    
    def validate_directory(
        self, 
        directory_path: str,
        recursive: bool = True,
        file_pattern: Optional[str] = None
    ) -> Dict[str, ValidationResult]:
        """Validate all files in a directory"""
        
        results = {}
        directory = Path(directory_path)
        
        if not directory.exists() or not directory.is_dir():
            return results
        
        try:
            if recursive:
                pattern = file_pattern or "**/*"
                files = directory.glob(pattern)
            else:
                pattern = file_pattern or "*"
                files = directory.glob(pattern)
            
            for file_path in files:
                if file_path.is_file():
                    relative_path = str(file_path.relative_to(directory))
                    results[relative_path] = self.validate_file(str(file_path))
                    
        except Exception as e:
            self.logger.error(f"Directory validation failed for {directory_path}: {e}")
        
        return results
    
    def get_remediation_guide(self, validation_result: ValidationResult) -> Dict[str, Any]:
        """Generate remediation guide for validation failures"""
        
        guide = {
            "file_path": validation_result.file_path,
            "issues_found": len(validation_result.errors) + len(validation_result.warnings),
            "critical_errors": len(validation_result.errors),
            "warnings": len(validation_result.warnings),
            "remediation_steps": [],
            "automated_fixes": [],
            "manual_actions": [],
            "prevention_tips": []
        }
        
        # Generate specific remediation steps
        for error in validation_result.errors:
            if "size" in error.lower():
                guide["remediation_steps"].append({
                    "issue": error,
                    "action": "Reduce file size or increase size limits",
                    "automated": False,
                    "priority": "high"
                })
            elif "extension" in error.lower() or "mime" in error.lower():
                guide["remediation_steps"].append({
                    "issue": error,
                    "action": "Convert file to supported format",
                    "automated": True,
                    "priority": "medium"
                })
            elif "schema" in error.lower():
                guide["remediation_steps"].append({
                    "issue": error,
                    "action": "Fix JSON/YAML structure according to schema",
                    "automated": False,
                    "priority": "high"
                })
        
        # Add prevention tips
        guide["prevention_tips"] = [
            "Use file validation before uploading",
            "Follow naming conventions",
            "Keep files within size limits",
            "Use supported file formats",
            "Validate JSON/YAML syntax before saving"
        ]
        
        return guide
    
    # === PRIVATE VALIDATION METHODS ===
    
    def _detect_file_type(self, path: Path) -> str:
        """Detect file type based on extension and content"""
        
        extension = path.suffix.lower()
        
        type_mapping = {
            '.json': 'config',
            '.yaml': 'config',
            '.yml': 'config',
            '.toml': 'config',
            '.md': 'template',
            '.html': 'template',
            '.jinja2': 'template',
            '.j2': 'template',
            '.png': 'asset',
            '.jpg': 'asset',
            '.jpeg': 'asset',
            '.svg': 'asset',
            '.gif': 'asset',
            '.webp': 'asset',
            '.pdf': 'document',
            '.docx': 'document',
            '.doc': 'document',
            '.txt': 'document',
            '.mp4': 'media',
            '.avi': 'media',
            '.mov': 'media',
            '.mp3': 'media',
            '.wav': 'media'
        }
        
        return type_mapping.get(extension, 'unknown')
    
    def _get_mime_type(self, path: Path) -> str:
        """Get MIME type for file"""
        try:
            # Try using python-magic for accurate detection
            if hasattr(magic, 'from_file'):
                return magic.from_file(str(path), mime=True)
            else:
                # Fallback to mimetypes
                mime_type, _ = mimetypes.guess_type(str(path))
                return mime_type or "application/octet-stream"
        except Exception:
            # Final fallback
            mime_type, _ = mimetypes.guess_type(str(path))
            return mime_type or "application/octet-stream"
    
    def _calculate_checksum(self, path: Path) -> str:
        """Calculate MD5 checksum of file"""
        try:
            hash_md5 = hashlib.md5()
            with open(path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_md5.update(chunk)
            return hash_md5.hexdigest()
        except Exception:
            return ""
    
    def _validate_constraints(self, path: Path, result: ValidationResult, constraints: FileConstraints):
        """Validate file against constraints"""
        
        # Size constraints
        if constraints.max_size_bytes and result.size_bytes > constraints.max_size_bytes:
            result.is_valid = False
            result.errors.append(f"File size {result.size_bytes} bytes exceeds maximum {constraints.max_size_bytes} bytes")
        
        if constraints.min_size_bytes and result.size_bytes < constraints.min_size_bytes:
            result.is_valid = False
            result.errors.append(f"File size {result.size_bytes} bytes below minimum {constraints.min_size_bytes} bytes")
        
        # Extension constraints
        if constraints.allowed_extensions:
            extension = path.suffix.lower()
            if extension not in constraints.allowed_extensions:
                result.is_valid = False
                result.errors.append(f"File extension '{extension}' not in allowed extensions: {constraints.allowed_extensions}")
        
        # MIME type constraints
        if constraints.allowed_mime_types:
            if result.mime_type not in constraints.allowed_mime_types:
                result.is_valid = False
                result.errors.append(f"MIME type '{result.mime_type}' not in allowed types: {constraints.allowed_mime_types}")
    
    def _validate_content(self, path: Path, result: ValidationResult):
        """Validate file content based on type"""
        
        try:
            if result.file_type == 'config':
                self._validate_config_content(path, result)
            elif result.file_type == 'template':
                self._validate_template_content(path, result)
            elif result.file_type == 'asset':
                self._validate_asset_content(path, result)
            elif result.file_type == 'document':
                self._validate_document_content(path, result)
            elif result.file_type == 'media':
                self._validate_media_content(path, result)
                
        except Exception as e:
            result.warnings.append(f"Content validation failed: {str(e)}")
    
    def _validate_config_content(self, path: Path, result: ValidationResult):
        """Validate configuration file content"""
        
        extension = path.suffix.lower()
        
        try:
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            if extension in ['.json']:
                json.loads(content)
                result.metadata['format'] = 'json'
            elif extension in ['.yaml', '.yml']:
                yaml.safe_load(content)
                result.metadata['format'] = 'yaml'
            elif extension in ['.toml']:
                # Would need toml library
                result.metadata['format'] = 'toml'
                result.warnings.append("TOML validation not implemented")
            
        except json.JSONDecodeError as e:
            result.is_valid = False
            result.errors.append(f"Invalid JSON syntax: {str(e)}")
        except yaml.YAMLError as e:
            result.is_valid = False
            result.errors.append(f"Invalid YAML syntax: {str(e)}")
        except UnicodeDecodeError:
            result.is_valid = False
            result.errors.append("File encoding is not UTF-8")
    
    def _validate_template_content(self, path: Path, result: ValidationResult):
        """Validate template file content"""
        
        try:
            with open(path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Check for common template syntax issues
            if '{{' in content and '}}' not in content:
                result.warnings.append("Unmatched template brackets found")
            
            # Check for valid markdown if .md file
            if path.suffix.lower() == '.md':
                result.metadata['format'] = 'markdown'
                # Could add markdown validation here
            
        except UnicodeDecodeError:
            result.warnings.append("File encoding may not be UTF-8")
    
    def _validate_asset_content(self, path: Path, result: ValidationResult):
        """Validate asset file content"""
        
        # Basic image validation
        if result.mime_type.startswith('image/'):
            try:
                # Could use PIL to validate image integrity
                result.metadata['type'] = 'image'
            except Exception as e:
                result.warnings.append(f"Image validation failed: {str(e)}")
    
    def _validate_document_content(self, path: Path, result: ValidationResult):
        """Validate document file content"""
        
        if result.mime_type == 'application/pdf':
            result.metadata['type'] = 'pdf'
            # Could add PDF validation
        elif path.suffix.lower() in ['.txt', '.md']:
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    content = f.read()
                result.metadata['character_count'] = len(content)
                result.metadata['line_count'] = content.count('\n') + 1
            except UnicodeDecodeError:
                result.warnings.append("Text file encoding may not be UTF-8")
    
    def _validate_media_content(self, path: Path, result: ValidationResult):
        """Validate media file content"""
        
        if result.mime_type.startswith('video/'):
            result.metadata['type'] = 'video'
        elif result.mime_type.startswith('audio/'):
            result.metadata['type'] = 'audio'
    
    def _security_checks(self, path: Path, result: ValidationResult):
        """Perform security checks on file"""
        
        # Check for suspicious file names
        suspicious_patterns = ['../', '.\\', 'script', 'exec', 'eval']
        filename = path.name.lower()
        
        for pattern in suspicious_patterns:
            if pattern in filename:
                result.warnings.append(f"Suspicious filename pattern detected: {pattern}")
        
        # Check file permissions (Unix-like systems)
        try:
            stat = path.stat()
            if stat.st_mode & 0o002:  # World writable
                result.warnings.append("File is world-writable")
        except Exception:
            pass
    
    def _performance_analysis(self, path: Path, result: ValidationResult):
        """Analyze file for performance implications"""
        
        # Large file warnings
        if result.size_bytes > 10 * 1024 * 1024:  # 10MB
            result.warnings.append("Large file may impact performance")
        
        # Add performance metadata
        result.metadata['size_category'] = self._categorize_file_size(result.size_bytes)
    
    def _categorize_file_size(self, size_bytes: int) -> str:
        """Categorize file size"""
        if size_bytes < 1024:
            return "tiny"
        elif size_bytes < 1024 * 1024:
            return "small"
        elif size_bytes < 10 * 1024 * 1024:
            return "medium"
        elif size_bytes < 100 * 1024 * 1024:
            return "large"
        else:
            return "huge"
    
    def _generate_suggestions(self, result: ValidationResult):
        """Generate improvement suggestions"""
        
        if result.warnings:
            result.suggestions.append("Address warnings to improve file quality")
        
        if result.size_bytes > 5 * 1024 * 1024:
            result.suggestions.append("Consider compressing large files")
        
        if result.file_type == 'asset' and result.mime_type.startswith('image/'):
            result.suggestions.append("Optimize images for web use")
    
    # === SCHEMA VALIDATORS ===
    
    def _validate_brand_config_schema(self, path: Path, result: ValidationResult):
        """Validate brand configuration schema"""
        
        try:
            with open(path, 'r') as f:
                if path.suffix.lower() == '.json':
                    data = json.load(f)
                else:
                    data = yaml.safe_load(f)
            
            # Required fields for brand config
            required_fields = ['name', 'description', 'target_audience']
            
            for field in required_fields:
                if field not in data:
                    result.errors.append(f"Missing required field: {field}")
                    result.is_valid = False
            
            # Validate field types
            if 'name' in data and not isinstance(data['name'], str):
                result.errors.append("Field 'name' must be a string")
                result.is_valid = False
            
        except Exception as e:
            result.errors.append(f"Schema validation failed: {str(e)}")
            result.is_valid = False
    
    def _validate_pipeline_config_schema(self, path: Path, result: ValidationResult):
        """Validate pipeline configuration schema"""
        # Implementation for pipeline config validation
        pass
    
    def _validate_template_metadata_schema(self, path: Path, result: ValidationResult):
        """Validate template metadata schema"""
        # Implementation for template metadata validation
        pass
    
    def _validate_asset_metadata_schema(self, path: Path, result: ValidationResult):
        """Validate asset metadata schema"""
        # Implementation for asset metadata validation
        pass


class YAMLProcessor:
    """Enhanced YAML processing with validation and schema support"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def load_yaml(self, file_path: str) -> Tuple[bool, Optional[Dict[str, Any]], List[str]]:
        """Load and validate YAML file"""
        
        errors = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
            
            if data is None:
                errors.append("YAML file is empty or invalid")
                return False, None, errors
            
            return True, data, []
            
        except yaml.YAMLError as e:
            errors.append(f"YAML syntax error: {str(e)}")
            return False, None, errors
        except FileNotFoundError:
            errors.append(f"File not found: {file_path}")
            return False, None, errors
        except Exception as e:
            errors.append(f"Error loading YAML: {str(e)}")
            return False, None, errors
    
    def save_yaml(self, data: Dict[str, Any], file_path: str) -> Tuple[bool, List[str]]:
        """Save data to YAML file"""
        
        errors = []
        
        try:
            # Ensure directory exists
            Path(file_path).parent.mkdir(parents=True, exist_ok=True)
            
            with open(file_path, 'w', encoding='utf-8') as f:
                yaml.dump(data, f, default_flow_style=False, indent=2, sort_keys=False)
            
            return True, []
            
        except Exception as e:
            errors.append(f"Error saving YAML: {str(e)}")
            return False, errors
    
    def validate_schema(self, data: Dict[str, Any], schema: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Validate data against schema"""
        
        errors = []
        
        try:
            # Basic schema validation (could be enhanced with jsonschema library)
            if 'required' in schema:
                for field in schema['required']:
                    if field not in data:
                        errors.append(f"Missing required field: {field}")
            
            if 'properties' in schema:
                for field, field_schema in schema['properties'].items():
                    if field in data:
                        if 'type' in field_schema:
                            expected_type = field_schema['type']
                            actual_value = data[field]
                            
                            if not self._validate_type(actual_value, expected_type):
                                errors.append(f"Field '{field}' has invalid type. Expected {expected_type}")
            
            return len(errors) == 0, errors
            
        except Exception as e:
            errors.append(f"Schema validation error: {str(e)}")
            return False, errors
    
    def _validate_type(self, value: Any, expected_type: str) -> bool:
        """Validate value type"""
        
        type_mapping = {
            'string': str,
            'integer': int,
            'number': (int, float),
            'boolean': bool,
            'array': list,
            'object': dict
        }
        
        expected_python_type = type_mapping.get(expected_type)
        if expected_python_type:
            return isinstance(value, expected_python_type)
        
        return True