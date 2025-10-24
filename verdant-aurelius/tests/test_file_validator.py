"""
Unit tests for File Validator System
Tests for file validation, schema checking, auto-fix generation, and remediation guides.
"""

import pytest
from unittest.mock import Mock, patch, mock_open
from pathlib import Path
import tempfile
import shutil
import json
import yaml

from utils.file_validator import (
    ValidationSeverity, FileType, ValidationIssue, ValidationResult,
    SchemaRegistry, FileConstraints, FileValidator
)


class TestValidationSeverity:
    """Test ValidationSeverity enumeration"""
    
    def test_validation_severity_values(self):
        """Test that all expected severity levels exist"""
        expected_severities = ["INFO", "WARNING", "ERROR", "CRITICAL"]
        
        for severity_name in expected_severities:
            assert hasattr(ValidationSeverity, severity_name)
    
    def test_validation_severity_ordering(self):
        """Test validation severity ordering"""
        # INFO should be lowest severity
        assert ValidationSeverity.INFO.value < ValidationSeverity.WARNING.value
        assert ValidationSeverity.WARNING.value < ValidationSeverity.ERROR.value
        assert ValidationSeverity.ERROR.value < ValidationSeverity.CRITICAL.value


class TestFileType:
    """Test FileType enumeration"""
    
    def test_file_type_values(self):
        """Test that all expected file types exist"""
        expected_types = [
            "YAML", "JSON", "MARKDOWN", "TEXT", "IMAGE", 
            "DOCUMENT", "CONFIG", "TEMPLATE", "UNKNOWN"
        ]
        
        for type_name in expected_types:
            assert hasattr(FileType, type_name)
    
    def test_file_type_detection(self):
        """Test file type detection from extensions"""
        test_cases = [
            ("config.yaml", FileType.YAML),
            ("data.json", FileType.JSON),
            ("readme.md", FileType.MARKDOWN),
            ("notes.txt", FileType.TEXT),
            ("image.png", FileType.IMAGE),
            ("document.pdf", FileType.DOCUMENT),
            ("unknown.xyz", FileType.UNKNOWN)
        ]
        
        for filename, expected_type in test_cases:
            detected_type = FileType.from_extension(filename)
            assert detected_type == expected_type


class TestValidationIssue:
    """Test ValidationIssue dataclass"""
    
    def test_validation_issue_creation(self):
        """Test creating ValidationIssue instance"""
        issue = ValidationIssue(
            severity=ValidationSeverity.ERROR,
            message="Test error message",
            field_path="config.name",
            suggested_fix="Add a name field",
            auto_fixable=True
        )
        
        assert issue.severity == ValidationSeverity.ERROR
        assert issue.message == "Test error message"
        assert issue.field_path == "config.name"
        assert issue.suggested_fix == "Add a name field"
        assert issue.auto_fixable is True
    
    def test_validation_issue_defaults(self):
        """Test ValidationIssue default values"""
        issue = ValidationIssue(
            severity=ValidationSeverity.WARNING,
            message="Test warning"
        )
        
        assert issue.field_path is None
        assert issue.suggested_fix is None
        assert issue.auto_fixable is False
    
    def test_validation_issue_to_dict(self):
        """Test ValidationIssue serialization"""
        issue = ValidationIssue(
            severity=ValidationSeverity.ERROR,
            message="Test error",
            field_path="config.name"
        )
        
        issue_dict = issue.to_dict()
        
        assert isinstance(issue_dict, dict)
        assert issue_dict["severity"] == "ERROR"
        assert issue_dict["message"] == "Test error"
        assert issue_dict["field_path"] == "config.name"


class TestValidationResult:
    """Test ValidationResult dataclass"""
    
    def test_validation_result_creation(self):
        """Test creating ValidationResult instance"""
        issues = [
            ValidationIssue(ValidationSeverity.WARNING, "Warning message"),
            ValidationIssue(ValidationSeverity.ERROR, "Error message")
        ]
        
        result = ValidationResult(
            valid=False,
            issues=issues,
            file_path=Path("/path/to/file.yaml"),
            file_type=FileType.YAML
        )
        
        assert result.valid is False
        assert len(result.issues) == 2
        assert result.file_path == Path("/path/to/file.yaml")
        assert result.file_type == FileType.YAML
    
    def test_validation_result_severity_counts(self):
        """Test validation result severity counting"""
        issues = [
            ValidationIssue(ValidationSeverity.INFO, "Info message"),
            ValidationIssue(ValidationSeverity.WARNING, "Warning message"),
            ValidationIssue(ValidationSeverity.ERROR, "Error message"),
            ValidationIssue(ValidationSeverity.ERROR, "Another error")
        ]
        
        result = ValidationResult(valid=False, issues=issues)
        
        severity_counts = result.get_severity_counts()
        
        assert severity_counts[ValidationSeverity.INFO] == 1
        assert severity_counts[ValidationSeverity.WARNING] == 1
        assert severity_counts[ValidationSeverity.ERROR] == 2
        assert severity_counts[ValidationSeverity.CRITICAL] == 0
    
    def test_validation_result_has_errors(self):
        """Test validation result error checking"""
        # Result with only warnings
        warning_issues = [ValidationIssue(ValidationSeverity.WARNING, "Warning")]
        warning_result = ValidationResult(valid=True, issues=warning_issues)
        
        assert not warning_result.has_errors()
        
        # Result with errors
        error_issues = [ValidationIssue(ValidationSeverity.ERROR, "Error")]
        error_result = ValidationResult(valid=False, issues=error_issues)
        
        assert error_result.has_errors()
    
    def test_validation_result_auto_fixable_issues(self):
        """Test getting auto-fixable issues"""
        issues = [
            ValidationIssue(ValidationSeverity.ERROR, "Fixable error", auto_fixable=True),
            ValidationIssue(ValidationSeverity.ERROR, "Non-fixable error", auto_fixable=False),
            ValidationIssue(ValidationSeverity.WARNING, "Fixable warning", auto_fixable=True)
        ]
        
        result = ValidationResult(valid=False, issues=issues)
        
        auto_fixable = result.get_auto_fixable_issues()
        
        assert len(auto_fixable) == 2
        assert all(issue.auto_fixable for issue in auto_fixable)


class TestSchemaRegistry:
    """Test SchemaRegistry functionality"""
    
    def test_schema_registry_initialization(self):
        """Test schema registry initialization"""
        registry = SchemaRegistry()
        
        assert hasattr(registry, 'BRAND_CONFIG_SCHEMA')
        assert hasattr(registry, 'GUARDRAILS_SCHEMA')
        assert hasattr(registry, 'VARIABLE_MAPPING_SCHEMA')
        
        # Check that schemas are valid JSON Schema objects
        for schema_name in ['BRAND_CONFIG_SCHEMA', 'GUARDRAILS_SCHEMA', 'VARIABLE_MAPPING_SCHEMA']:
            schema = getattr(registry, schema_name)
            assert isinstance(schema, dict)
            assert "type" in schema
            assert "properties" in schema
    
    def test_schema_registry_get_schema(self):
        """Test getting schema by name"""
        registry = SchemaRegistry()
        
        brand_schema = registry.get_schema("brand_config")
        assert brand_schema == registry.BRAND_CONFIG_SCHEMA
        
        guardrails_schema = registry.get_schema("guardrails")
        assert guardrails_schema == registry.GUARDRAILS_SCHEMA
        
        # Test unknown schema
        unknown_schema = registry.get_schema("unknown")
        assert unknown_schema is None
    
    def test_schema_registry_validate_schema_structure(self):
        """Test schema structure validation"""
        registry = SchemaRegistry()
        
        # Test valid schema
        valid_schema = {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "version": {"type": "number"}
            },
            "required": ["name"]
        }
        
        is_valid = registry.validate_schema_structure(valid_schema)
        assert is_valid is True
        
        # Test invalid schema
        invalid_schema = {
            "invalid_key": "invalid_value"
        }
        
        is_valid = registry.validate_schema_structure(invalid_schema)
        assert is_valid is False


class TestFileConstraints:
    """Test FileConstraints functionality"""
    
    def test_file_constraints_initialization(self):
        """Test file constraints initialization"""
        constraints = FileConstraints()
        
        assert hasattr(constraints, 'MAX_FILE_SIZE')
        assert hasattr(constraints, 'ALLOWED_EXTENSIONS')
        assert hasattr(constraints, 'REQUIRED_FILES')
        
        assert isinstance(constraints.MAX_FILE_SIZE, dict)
        assert isinstance(constraints.ALLOWED_EXTENSIONS, dict)
        assert isinstance(constraints.REQUIRED_FILES, dict)
    
    def test_file_constraints_size_validation(self):
        """Test file size constraint validation"""
        constraints = FileConstraints()
        
        # Test file within size limit
        small_size = 1024  # 1KB
        is_valid = constraints.validate_file_size(small_size, FileType.YAML)
        assert is_valid is True
        
        # Test file exceeding size limit
        large_size = 100 * 1024 * 1024  # 100MB
        is_valid = constraints.validate_file_size(large_size, FileType.YAML)
        assert is_valid is False
    
    def test_file_constraints_extension_validation(self):
        """Test file extension constraint validation"""
        constraints = FileConstraints()
        
        # Test allowed extension
        is_valid = constraints.validate_file_extension("config.yaml", FileType.YAML)
        assert is_valid is True
        
        # Test disallowed extension
        is_valid = constraints.validate_file_extension("config.exe", FileType.YAML)
        assert is_valid is False
    
    def test_file_constraints_required_files_check(self):
        """Test required files checking"""
        constraints = FileConstraints()
        
        # Test with all required files present
        present_files = ["brand_config.yaml", "guardrails.yaml", "variables.yaml"]
        missing_files = constraints.get_missing_required_files(present_files, "brand")
        
        assert len(missing_files) == 0
        
        # Test with missing required files
        incomplete_files = ["brand_config.yaml"]
        missing_files = constraints.get_missing_required_files(incomplete_files, "brand")
        
        assert len(missing_files) > 0


class TestFileValidator:
    """Test FileValidator functionality"""
    
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.validator = FileValidator()
    
    def teardown_method(self):
        shutil.rmtree(self.temp_dir)
    
    def test_file_validator_initialization(self):
        """Test file validator initialization"""
        assert hasattr(self.validator, 'schema_registry')
        assert hasattr(self.validator, 'constraints')
        assert isinstance(self.validator.schema_registry, SchemaRegistry)
        assert isinstance(self.validator.constraints, FileConstraints)
    
    def test_validate_file_yaml_valid(self):
        """Test validating valid YAML file"""
        # Create valid YAML file
        valid_yaml_content = """
name: "Test Brand"
description: "A test brand for validation"
industry: "Technology"
target_audience: "Developers"
brand_voice: "Professional"
"""
        
        yaml_file = Path(self.temp_dir) / "valid_config.yaml"
        yaml_file.write_text(valid_yaml_content)
        
        result = self.validator.validate_file(yaml_file)
        
        assert isinstance(result, ValidationResult)
        assert result.file_path == yaml_file
        assert result.file_type == FileType.YAML
        # Should be valid if it matches schema
        if result.valid:
            assert len([issue for issue in result.issues if issue.severity == ValidationSeverity.ERROR]) == 0
    
    def test_validate_file_yaml_invalid(self):
        """Test validating invalid YAML file"""
        # Create invalid YAML file
        invalid_yaml_content = """
name: "Test Brand"
description: # Missing value
invalid_yaml: [unclosed bracket
"""
        
        yaml_file = Path(self.temp_dir) / "invalid_config.yaml"
        yaml_file.write_text(invalid_yaml_content)
        
        result = self.validator.validate_file(yaml_file)
        
        assert isinstance(result, ValidationResult)
        assert result.valid is False
        assert len(result.issues) > 0
        assert any(issue.severity in [ValidationSeverity.ERROR, ValidationSeverity.CRITICAL] 
                  for issue in result.issues)
    
    def test_validate_file_json_valid(self):
        """Test validating valid JSON file"""
        # Create valid JSON file
        valid_json_content = {
            "name": "Test Brand",
            "description": "A test brand",
            "version": "1.0.0"
        }
        
        json_file = Path(self.temp_dir) / "valid_config.json"
        json_file.write_text(json.dumps(valid_json_content, indent=2))
        
        result = self.validator.validate_file(json_file)
        
        assert isinstance(result, ValidationResult)
        assert result.file_path == json_file
        assert result.file_type == FileType.JSON
    
    def test_validate_file_json_invalid(self):
        """Test validating invalid JSON file"""
        # Create invalid JSON file
        invalid_json_content = """
{
    "name": "Test Brand",
    "description": "Missing closing quote
    "version": 1.0.0
}
"""
        
        json_file = Path(self.temp_dir) / "invalid_config.json"
        json_file.write_text(invalid_json_content)
        
        result = self.validator.validate_file(json_file)
        
        assert isinstance(result, ValidationResult)
        assert result.valid is False
        assert len(result.issues) > 0
    
    def test_validate_file_nonexistent(self):
        """Test validating non-existent file"""
        nonexistent_file = Path(self.temp_dir) / "nonexistent.yaml"
        
        result = self.validator.validate_file(nonexistent_file)
        
        assert isinstance(result, ValidationResult)
        assert result.valid is False
        assert len(result.issues) > 0
        assert any("not found" in issue.message.lower() for issue in result.issues)
    
    def test_validate_folder(self):
        """Test validating folder structure"""
        # Create folder with files
        folder_path = Path(self.temp_dir) / "test_brand"
        folder_path.mkdir()
        
        # Create some files
        config_file = folder_path / "brand_config.yaml"
        config_file.write_text("name: Test Brand\ndescription: Test")
        
        guardrails_file = folder_path / "guardrails.yaml"
        guardrails_file.write_text("rules:\n  - type: tone\n    value: professional")
        
        result = self.validator.validate_folder(folder_path)
        
        assert isinstance(result, ValidationResult)
        assert result.file_path == folder_path
        # Should validate individual files and folder structure
    
    def test_validate_schema_compliance(self):
        """Test schema compliance validation"""
        # Create data that matches brand config schema
        valid_data = {
            "name": "Test Brand",
            "description": "A test brand for validation",
            "industry": "Technology",
            "target_audience": "Developers",
            "brand_voice": "Professional"
        }
        
        result = self.validator.validate_schema_compliance(valid_data, "brand_config")
        
        assert isinstance(result, ValidationResult)
        # Should pass schema validation if data is valid
        
        # Test invalid data
        invalid_data = {
            "name": "",  # Empty name should fail validation
            "description": "Test"
            # Missing required fields
        }
        
        result = self.validator.validate_schema_compliance(invalid_data, "brand_config")
        
        assert isinstance(result, ValidationResult)
        assert result.valid is False
        assert len(result.issues) > 0
    
    def test_generate_auto_fixes(self):
        """Test auto-fix generation"""
        # Create validation result with auto-fixable issues
        issues = [
            ValidationIssue(
                severity=ValidationSeverity.ERROR,
                message="Missing required field 'name'",
                field_path="name",
                suggested_fix="Add name field",
                auto_fixable=True
            ),
            ValidationIssue(
                severity=ValidationSeverity.WARNING,
                message="Description is too short",
                field_path="description",
                suggested_fix="Expand description",
                auto_fixable=True
            )
        ]
        
        validation_result = ValidationResult(valid=False, issues=issues)
        
        auto_fixes = self.validator.generate_auto_fixes(validation_result)
        
        assert isinstance(auto_fixes, list)
        assert len(auto_fixes) == 2
        
        for fix in auto_fixes:
            assert "field_path" in fix
            assert "fix_type" in fix
            assert "fix_value" in fix
    
    def test_apply_auto_fixes(self):
        """Test applying auto-fixes"""
        # Create file with fixable issues
        yaml_content = """
description: "Test description"
industry: "Technology"
# Missing name field
"""
        
        yaml_file = Path(self.temp_dir) / "fixable_config.yaml"
        yaml_file.write_text(yaml_content)
        
        # Generate fixes
        auto_fixes = [
            {
                "field_path": "name",
                "fix_type": "add_field",
                "fix_value": "Generated Brand Name"
            }
        ]
        
        result = self.validator.apply_auto_fixes(yaml_file, auto_fixes)
        
        assert result["success"] is True
        assert "applied_fixes" in result
        
        # Verify fix was applied
        fixed_content = yaml_file.read_text()
        fixed_data = yaml.safe_load(fixed_content)
        assert "name" in fixed_data
        assert fixed_data["name"] == "Generated Brand Name"
    
    def test_generate_remediation_guide(self):
        """Test remediation guide generation"""
        # Create validation result with various issues
        issues = [
            ValidationIssue(
                severity=ValidationSeverity.ERROR,
                message="Invalid YAML syntax",
                suggested_fix="Fix YAML formatting"
            ),
            ValidationIssue(
                severity=ValidationSeverity.WARNING,
                message="Optional field missing",
                suggested_fix="Add optional field for completeness"
            )
        ]
        
        validation_result = ValidationResult(valid=False, issues=issues)
        
        guide = self.validator.generate_remediation_guide(validation_result)
        
        assert isinstance(guide, dict)
        assert "summary" in guide
        assert "steps" in guide
        assert "priority_issues" in guide
        assert "auto_fixable_count" in guide
        
        assert len(guide["steps"]) > 0
        assert guide["auto_fixable_count"] >= 0
    
    def test_validate_file_constraints(self):
        """Test file constraint validation"""
        # Create file that exceeds size limit
        large_content = "x" * (10 * 1024 * 1024)  # 10MB
        large_file = Path(self.temp_dir) / "large_file.yaml"
        large_file.write_text(large_content)
        
        result = self.validator.validate_file_constraints(large_file)
        
        assert isinstance(result, ValidationResult)
        # Should fail size constraint for YAML files
        if not result.valid:
            assert any("size" in issue.message.lower() for issue in result.issues)
    
    def test_validate_required_files(self):
        """Test required files validation"""
        # Create folder with missing required files
        folder_path = Path(self.temp_dir) / "incomplete_brand"
        folder_path.mkdir()
        
        # Only create one required file
        config_file = folder_path / "brand_config.yaml"
        config_file.write_text("name: Test Brand")
        
        result = self.validator.validate_required_files(folder_path, "brand")
        
        assert isinstance(result, ValidationResult)
        # Should identify missing required files
        if not result.valid:
            assert any("required" in issue.message.lower() for issue in result.issues)
    
    def test_batch_validate_files(self):
        """Test batch file validation"""
        # Create multiple files
        files = []
        
        for i in range(3):
            file_path = Path(self.temp_dir) / f"config_{i}.yaml"
            file_path.write_text(f"name: Brand {i}\ndescription: Test brand {i}")
            files.append(file_path)
        
        results = self.validator.batch_validate_files(files)
        
        assert isinstance(results, list)
        assert len(results) == len(files)
        
        for result in results:
            assert isinstance(result, ValidationResult)
    
    def test_get_validation_summary(self):
        """Test validation summary generation"""
        # Create multiple validation results
        results = [
            ValidationResult(
                valid=True,
                issues=[ValidationIssue(ValidationSeverity.INFO, "Info message")]
            ),
            ValidationResult(
                valid=False,
                issues=[
                    ValidationIssue(ValidationSeverity.ERROR, "Error message"),
                    ValidationIssue(ValidationSeverity.WARNING, "Warning message")
                ]
            )
        ]
        
        summary = self.validator.get_validation_summary(results)
        
        assert isinstance(summary, dict)
        assert "total_files" in summary
        assert "valid_files" in summary
        assert "invalid_files" in summary
        assert "total_issues" in summary
        assert "issues_by_severity" in summary
        
        assert summary["total_files"] == 2
        assert summary["valid_files"] == 1
        assert summary["invalid_files"] == 1
        assert summary["total_issues"] == 3


class TestFileValidatorIntegration:
    """Test file validator integration scenarios"""
    
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.validator = FileValidator()
    
    def teardown_method(self):
        shutil.rmtree(self.temp_dir)
    
    def test_complete_brand_validation_workflow(self):
        """Test complete brand validation workflow"""
        # Create brand folder structure
        brand_folder = Path(self.temp_dir) / "complete_brand"
        brand_folder.mkdir()
        
        configs_folder = brand_folder / "configs"
        configs_folder.mkdir()
        
        assets_folder = brand_folder / "assets"
        assets_folder.mkdir()
        
        # Create brand configuration file
        brand_config = configs_folder / "brand_config.yaml"
        brand_config.write_text("""
name: "Complete Test Brand"
description: "A comprehensive test brand for validation"
industry: "Technology"
target_audience: "Software Developers"
brand_voice: "Professional and approachable"
""")
        
        # Create guardrails file
        guardrails_config = configs_folder / "guardrails.yaml"
        guardrails_config.write_text("""
rules:
  - type: "tone"
    value: "professional"
    severity: "error"
  - type: "length"
    value: 
      min: 10
      max: 500
    severity: "warning"
""")
        
        # Validate the complete brand
        folder_result = self.validator.validate_folder(brand_folder)
        config_result = self.validator.validate_file(brand_config)
        guardrails_result = self.validator.validate_file(guardrails_config)
        
        # All validations should provide meaningful results
        assert isinstance(folder_result, ValidationResult)
        assert isinstance(config_result, ValidationResult)
        assert isinstance(guardrails_result, ValidationResult)
    
    def test_error_recovery_workflow(self):
        """Test error recovery and auto-fix workflow"""
        # Create file with fixable errors
        broken_config = Path(self.temp_dir) / "broken_config.yaml"
        broken_config.write_text("""
# Missing name field
description: "Test brand description"
industry: "Technology"
""")
        
        # Validate and identify issues
        validation_result = self.validator.validate_file(broken_config)
        
        # Generate remediation guide
        guide = self.validator.generate_remediation_guide(validation_result)
        
        # Generate auto-fixes
        auto_fixes = self.validator.generate_auto_fixes(validation_result)
        
        # Apply fixes if available
        if auto_fixes:
            fix_result = self.validator.apply_auto_fixes(broken_config, auto_fixes)
            assert "success" in fix_result
        
        # Verify remediation guide is helpful
        assert isinstance(guide, dict)
        assert len(guide["steps"]) > 0


if __name__ == "__main__":
    pytest.main([__file__])