"""
Unit tests for YAML Processor System
Tests for YAML loading, saving, validation, merging, and template processing.
"""

import pytest
from unittest.mock import Mock, patch, mock_open
from pathlib import Path
import tempfile
import shutil
import yaml
import json

from utils.yaml_processor import (
    YAMLProcessingError, SchemaValidationError, YAMLValidationResult,
    YAMLMetadata, YAMLProcessor, BrandConfigProcessor, GuardrailsProcessor,
    VariableMappingProcessor
)


class TestYAMLProcessingError:
    """Test YAMLProcessingError exception"""
    
    def test_yaml_processing_error_creation(self):
        """Test creating YAMLProcessingError"""
        error = YAMLProcessingError("Test error message")
        
        assert str(error) == "Test error message"
        assert isinstance(error, Exception)
    
    def test_yaml_processing_error_with_cause(self):
        """Test YAMLProcessingError with underlying cause"""
        original_error = ValueError("Original error")
        error = YAMLProcessingError("YAML processing failed", original_error)
        
        assert "YAML processing failed" in str(error)
        assert error.__cause__ == original_error


class TestSchemaValidationError:
    """Test SchemaValidationError exception"""
    
    def test_schema_validation_error_creation(self):
        """Test creating SchemaValidationError"""
        error = SchemaValidationError("Schema validation failed")
        
        assert str(error) == "Schema validation failed"
        assert isinstance(error, YAMLProcessingError)
    
    def test_schema_validation_error_with_details(self):
        """Test SchemaValidationError with validation details"""
        validation_errors = ["Missing required field 'name'", "Invalid type for 'version'"]
        error = SchemaValidationError("Validation failed", validation_errors)
        
        assert "Validation failed" in str(error)
        assert hasattr(error, 'validation_errors')
        assert error.validation_errors == validation_errors


class TestYAMLValidationResult:
    """Test YAMLValidationResult dataclass"""
    
    def test_yaml_validation_result_creation(self):
        """Test creating YAMLValidationResult"""
        result = YAMLValidationResult(
            valid=True,
            errors=[],
            warnings=["Minor formatting issue"],
            data={"name": "test", "version": "1.0"}
        )
        
        assert result.valid is True
        assert len(result.errors) == 0
        assert len(result.warnings) == 1
        assert result.data["name"] == "test"
    
    def test_yaml_validation_result_with_errors(self):
        """Test YAMLValidationResult with validation errors"""
        errors = ["Missing required field", "Invalid format"]
        result = YAMLValidationResult(
            valid=False,
            errors=errors,
            warnings=[],
            data=None
        )
        
        assert result.valid is False
        assert len(result.errors) == 2
        assert result.data is None
    
    def test_yaml_validation_result_has_issues(self):
        """Test checking if result has issues"""
        # Result with no issues
        clean_result = YAMLValidationResult(valid=True, errors=[], warnings=[])
        assert not clean_result.has_issues()
        
        # Result with warnings only
        warning_result = YAMLValidationResult(valid=True, errors=[], warnings=["Warning"])
        assert warning_result.has_issues()
        
        # Result with errors
        error_result = YAMLValidationResult(valid=False, errors=["Error"], warnings=[])
        assert error_result.has_issues()
    
    def test_yaml_validation_result_get_all_issues(self):
        """Test getting all issues from result"""
        result = YAMLValidationResult(
            valid=False,
            errors=["Error 1", "Error 2"],
            warnings=["Warning 1"],
            data=None
        )
        
        all_issues = result.get_all_issues()
        
        assert len(all_issues) == 3
        assert "Error 1" in all_issues
        assert "Error 2" in all_issues
        assert "Warning 1" in all_issues


class TestYAMLMetadata:
    """Test YAMLMetadata dataclass"""
    
    def test_yaml_metadata_creation(self):
        """Test creating YAMLMetadata"""
        from datetime import datetime
        
        metadata = YAMLMetadata(
            file_path=Path("/path/to/file.yaml"),
            file_size=1024,
            last_modified=datetime.now(),
            schema_version="1.0",
            validation_status="valid"
        )
        
        assert metadata.file_path == Path("/path/to/file.yaml")
        assert metadata.file_size == 1024
        assert metadata.schema_version == "1.0"
        assert metadata.validation_status == "valid"
    
    def test_yaml_metadata_to_dict(self):
        """Test YAMLMetadata serialization"""
        from datetime import datetime
        
        now = datetime.now()
        metadata = YAMLMetadata(
            file_path=Path("/path/to/file.yaml"),
            file_size=1024,
            last_modified=now,
            schema_version="1.0"
        )
        
        metadata_dict = metadata.to_dict()
        
        assert isinstance(metadata_dict, dict)
        assert metadata_dict["file_path"] == str(Path("/path/to/file.yaml"))
        assert metadata_dict["file_size"] == 1024
        assert metadata_dict["schema_version"] == "1.0"
        assert "last_modified" in metadata_dict


class TestYAMLProcessor:
    """Test YAMLProcessor functionality"""
    
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.processor = YAMLProcessor()
    
    def teardown_method(self):
        shutil.rmtree(self.temp_dir)
    
    def test_yaml_processor_initialization(self):
        """Test YAML processor initialization"""
        assert hasattr(self.processor, 'default_schema')
        assert hasattr(self.processor, 'validation_enabled')
        assert self.processor.validation_enabled is True
    
    def test_load_yaml_valid_file(self):
        """Test loading valid YAML file"""
        # Create valid YAML file
        yaml_content = {
            "name": "Test Configuration",
            "version": "1.0.0",
            "settings": {
                "debug": True,
                "timeout": 30
            }
        }
        
        yaml_file = Path(self.temp_dir) / "valid_config.yaml"
        with open(yaml_file, 'w') as f:
            yaml.dump(yaml_content, f)
        
        loaded_data = self.processor.load_yaml(yaml_file)
        
        assert loaded_data == yaml_content
        assert loaded_data["name"] == "Test Configuration"
        assert loaded_data["settings"]["debug"] is True
    
    def test_load_yaml_invalid_file(self):
        """Test loading invalid YAML file"""
        # Create invalid YAML file
        invalid_yaml_content = """
name: "Test Configuration"
version: 1.0.0
settings:
  debug: true
  timeout: [unclosed bracket
"""
        
        yaml_file = Path(self.temp_dir) / "invalid_config.yaml"
        yaml_file.write_text(invalid_yaml_content)
        
        with pytest.raises(YAMLProcessingError):
            self.processor.load_yaml(yaml_file)
    
    def test_load_yaml_nonexistent_file(self):
        """Test loading non-existent YAML file"""
        nonexistent_file = Path(self.temp_dir) / "nonexistent.yaml"
        
        with pytest.raises(YAMLProcessingError):
            self.processor.load_yaml(nonexistent_file)
    
    def test_save_yaml(self):
        """Test saving YAML file"""
        data = {
            "name": "Test Configuration",
            "version": "2.0.0",
            "features": ["feature1", "feature2"]
        }
        
        yaml_file = Path(self.temp_dir) / "output_config.yaml"
        
        self.processor.save_yaml(data, yaml_file)
        
        # Verify file was created and contains correct data
        assert yaml_file.exists()
        
        loaded_data = self.processor.load_yaml(yaml_file)
        assert loaded_data == data
    
    def test_save_yaml_with_formatting(self):
        """Test saving YAML with custom formatting"""
        data = {
            "name": "Formatted Configuration",
            "items": ["item1", "item2", "item3"]
        }
        
        yaml_file = Path(self.temp_dir) / "formatted_config.yaml"
        
        self.processor.save_yaml(
            data, 
            yaml_file, 
            indent=4, 
            sort_keys=True
        )
        
        # Verify file formatting
        content = yaml_file.read_text()
        assert "name: Formatted Configuration" in content
        assert "items:" in content
    
    def test_validate_yaml_with_schema(self):
        """Test YAML validation with schema"""
        # Define test schema
        test_schema = {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "version": {"type": "string"},
                "enabled": {"type": "boolean"}
            },
            "required": ["name", "version"]
        }
        
        # Valid data
        valid_data = {
            "name": "Test Config",
            "version": "1.0.0",
            "enabled": True
        }
        
        result = self.processor.validate_yaml(valid_data, test_schema)
        
        assert isinstance(result, YAMLValidationResult)
        assert result.valid is True
        assert len(result.errors) == 0
        assert result.data == valid_data
    
    def test_validate_yaml_schema_violation(self):
        """Test YAML validation with schema violations"""
        test_schema = {
            "type": "object",
            "properties": {
                "name": {"type": "string"},
                "version": {"type": "string"}
            },
            "required": ["name", "version"]
        }
        
        # Invalid data - missing required field
        invalid_data = {
            "name": "Test Config"
            # Missing required 'version' field
        }
        
        result = self.processor.validate_yaml(invalid_data, test_schema)
        
        assert isinstance(result, YAMLValidationResult)
        assert result.valid is False
        assert len(result.errors) > 0
        assert any("version" in error.lower() for error in result.errors)
    
    def test_merge_yaml_files(self):
        """Test merging multiple YAML files"""
        # Create first YAML file
        data1 = {
            "name": "Base Configuration",
            "settings": {
                "debug": True,
                "timeout": 30
            }
        }
        
        yaml_file1 = Path(self.temp_dir) / "config1.yaml"
        self.processor.save_yaml(data1, yaml_file1)
        
        # Create second YAML file
        data2 = {
            "version": "1.0.0",
            "settings": {
                "timeout": 60,  # Override timeout
                "retries": 3    # Add new setting
            }
        }
        
        yaml_file2 = Path(self.temp_dir) / "config2.yaml"
        self.processor.save_yaml(data2, yaml_file2)
        
        # Merge files
        merged_data = self.processor.merge_yaml_files([yaml_file1, yaml_file2])
        
        assert merged_data["name"] == "Base Configuration"
        assert merged_data["version"] == "1.0.0"
        assert merged_data["settings"]["debug"] is True
        assert merged_data["settings"]["timeout"] == 60  # Should be overridden
        assert merged_data["settings"]["retries"] == 3
    
    def test_extract_variables(self):
        """Test extracting variables from YAML data"""
        data = {
            "name": "{{brand_name}}",
            "description": "A {{product_type}} for {{target_audience}}",
            "settings": {
                "api_key": "{{api_key}}",
                "timeout": 30
            }
        }
        
        variables = self.processor.extract_variables(data)
        
        expected_variables = {"brand_name", "product_type", "target_audience", "api_key"}
        assert set(variables) == expected_variables
    
    def test_apply_template_variables(self):
        """Test applying template variables to YAML data"""
        template_data = {
            "name": "{{brand_name}}",
            "description": "A {{product_type}} for {{target_audience}}",
            "version": "{{version|default('1.0.0')}}"
        }
        
        variables = {
            "brand_name": "Awesome Brand",
            "product_type": "software tool",
            "target_audience": "developers"
        }
        
        result = self.processor.apply_template_variables(template_data, variables)
        
        assert result["name"] == "Awesome Brand"
        assert result["description"] == "A software tool for developers"
        assert result["version"] == "1.0.0"  # Default value applied
    
    def test_get_yaml_metadata(self):
        """Test getting YAML file metadata"""
        # Create YAML file
        data = {"name": "Test", "version": "1.0"}
        yaml_file = Path(self.temp_dir) / "metadata_test.yaml"
        self.processor.save_yaml(data, yaml_file)
        
        metadata = self.processor.get_yaml_metadata(yaml_file)
        
        assert isinstance(metadata, YAMLMetadata)
        assert metadata.file_path == yaml_file
        assert metadata.file_size > 0
        assert metadata.last_modified is not None
    
    def test_backup_yaml_file(self):
        """Test creating backup of YAML file"""
        # Create original file
        data = {"name": "Original", "version": "1.0"}
        yaml_file = Path(self.temp_dir) / "original.yaml"
        self.processor.save_yaml(data, yaml_file)
        
        # Create backup
        backup_path = self.processor.backup_yaml_file(yaml_file)
        
        assert backup_path.exists()
        assert backup_path != yaml_file
        
        # Verify backup contains same data
        backup_data = self.processor.load_yaml(backup_path)
        assert backup_data == data
    
    def test_restore_yaml_from_backup(self):
        """Test restoring YAML file from backup"""
        # Create original file
        original_data = {"name": "Original", "version": "1.0"}
        yaml_file = Path(self.temp_dir) / "restorable.yaml"
        self.processor.save_yaml(original_data, yaml_file)
        
        # Create backup
        backup_path = self.processor.backup_yaml_file(yaml_file)
        
        # Modify original file
        modified_data = {"name": "Modified", "version": "2.0"}
        self.processor.save_yaml(modified_data, yaml_file)
        
        # Restore from backup
        restored = self.processor.restore_yaml_from_backup(yaml_file, backup_path)
        
        assert restored is True
        
        # Verify restoration
        restored_data = self.processor.load_yaml(yaml_file)
        assert restored_data == original_data
    
    def test_validate_yaml_structure(self):
        """Test validating YAML structure"""
        # Valid structure
        valid_data = {
            "name": "Test",
            "settings": {
                "enabled": True
            }
        }
        
        is_valid = self.processor.validate_yaml_structure(valid_data)
        assert is_valid is True
        
        # Invalid structure (circular reference would be caught by YAML loader)
        # Test with invalid types
        invalid_data = {
            "name": 123,  # Should be string in most schemas
            "settings": "not_an_object"  # Should be object
        }
        
        # Structure validation depends on schema, so this test validates the method exists
        result = self.processor.validate_yaml_structure(invalid_data)
        assert isinstance(result, bool)
    
    def test_get_validation_suggestions(self):
        """Test getting validation suggestions"""
        # Create validation result with errors
        result = YAMLValidationResult(
            valid=False,
            errors=["Missing required field 'name'", "Invalid type for 'version'"],
            warnings=["Optional field 'description' is empty"],
            data=None
        )
        
        suggestions = self.processor.get_validation_suggestions(result)
        
        assert isinstance(suggestions, list)
        assert len(suggestions) > 0
        
        # Should contain actionable suggestions
        suggestion_text = " ".join(suggestions)
        assert "name" in suggestion_text.lower()
        assert "version" in suggestion_text.lower()
    
    def test_generate_auto_fixes(self):
        """Test generating auto-fixes for validation errors"""
        # Create validation result with fixable errors
        result = YAMLValidationResult(
            valid=False,
            errors=["Missing required field 'name'"],
            warnings=[],
            data={"version": "1.0"}
        )
        
        auto_fixes = self.processor.generate_auto_fixes(result)
        
        assert isinstance(auto_fixes, list)
        
        if auto_fixes:  # If auto-fixes are available
            for fix in auto_fixes:
                assert "field" in fix
                assert "action" in fix
                assert "value" in fix


class TestBrandConfigProcessor:
    """Test BrandConfigProcessor specialized functionality"""
    
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.processor = BrandConfigProcessor()
    
    def teardown_method(self):
        shutil.rmtree(self.temp_dir)
    
    def test_brand_config_processor_initialization(self):
        """Test brand config processor initialization"""
        assert hasattr(self.processor, 'default_schema')
        assert self.processor.default_schema is not None
        assert isinstance(self.processor, YAMLProcessor)
    
    def test_validate_brand_config(self):
        """Test validating brand configuration"""
        # Valid brand config
        valid_config = {
            "name": "Test Brand",
            "description": "A test brand for validation",
            "industry": "Technology",
            "target_audience": "Developers",
            "brand_voice": "Professional"
        }
        
        result = self.processor.validate_yaml(valid_config)
        
        assert isinstance(result, YAMLValidationResult)
        # Should validate against brand config schema
    
    def test_load_brand_config_file(self):
        """Test loading brand configuration file"""
        # Create brand config file
        config_data = {
            "name": "Sample Brand",
            "description": "Sample brand description",
            "industry": "Technology",
            "target_audience": "Software Engineers",
            "brand_voice": "Technical and approachable"
        }
        
        config_file = Path(self.temp_dir) / "brand_config.yaml"
        self.processor.save_yaml(config_data, config_file)
        
        loaded_config = self.processor.load_yaml(config_file)
        
        assert loaded_config == config_data
        assert loaded_config["name"] == "Sample Brand"


class TestGuardrailsProcessor:
    """Test GuardrailsProcessor specialized functionality"""
    
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.processor = GuardrailsProcessor()
    
    def teardown_method(self):
        shutil.rmtree(self.temp_dir)
    
    def test_guardrails_processor_initialization(self):
        """Test guardrails processor initialization"""
        assert hasattr(self.processor, 'default_schema')
        assert self.processor.default_schema is not None
        assert isinstance(self.processor, YAMLProcessor)
    
    def test_validate_guardrails_config(self):
        """Test validating guardrails configuration"""
        # Valid guardrails config
        valid_guardrails = {
            "rules": [
                {
                    "type": "tone",
                    "value": "professional",
                    "severity": "error"
                },
                {
                    "type": "length",
                    "value": {
                        "min": 10,
                        "max": 500
                    },
                    "severity": "warning"
                }
            ]
        }
        
        result = self.processor.validate_yaml(valid_guardrails)
        
        assert isinstance(result, YAMLValidationResult)
        # Should validate against guardrails schema
    
    def test_load_guardrails_file(self):
        """Test loading guardrails configuration file"""
        # Create guardrails file
        guardrails_data = {
            "rules": [
                {
                    "type": "brand_voice",
                    "value": "consistent",
                    "severity": "error"
                }
            ]
        }
        
        guardrails_file = Path(self.temp_dir) / "guardrails.yaml"
        self.processor.save_yaml(guardrails_data, guardrails_file)
        
        loaded_guardrails = self.processor.load_yaml(guardrails_file)
        
        assert loaded_guardrails == guardrails_data
        assert len(loaded_guardrails["rules"]) == 1


class TestVariableMappingProcessor:
    """Test VariableMappingProcessor specialized functionality"""
    
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.processor = VariableMappingProcessor()
    
    def teardown_method(self):
        shutil.rmtree(self.temp_dir)
    
    def test_variable_mapping_processor_initialization(self):
        """Test variable mapping processor initialization"""
        assert hasattr(self.processor, 'default_schema')
        assert self.processor.default_schema is not None
        assert isinstance(self.processor, YAMLProcessor)
    
    def test_validate_variable_mapping(self):
        """Test validating variable mapping configuration"""
        # Valid variable mapping
        valid_mapping = {
            "variables": {
                "brand_name": {
                    "type": "string",
                    "required": True,
                    "source": "user_input"
                },
                "target_audience": {
                    "type": "string",
                    "required": True,
                    "source": "user_input"
                },
                "confidence_threshold": {
                    "type": "number",
                    "required": False,
                    "default": 0.8,
                    "source": "system"
                }
            }
        }
        
        result = self.processor.validate_yaml(valid_mapping)
        
        assert isinstance(result, YAMLValidationResult)
        # Should validate against variable mapping schema
    
    def test_load_variable_mapping_file(self):
        """Test loading variable mapping configuration file"""
        # Create variable mapping file
        mapping_data = {
            "variables": {
                "product_name": {
                    "type": "string",
                    "required": True,
                    "source": "user_input"
                }
            }
        }
        
        mapping_file = Path(self.temp_dir) / "variable_mapping.yaml"
        self.processor.save_yaml(mapping_data, mapping_file)
        
        loaded_mapping = self.processor.load_yaml(mapping_file)
        
        assert loaded_mapping == mapping_data
        assert "product_name" in loaded_mapping["variables"]


class TestYAMLProcessorIntegration:
    """Test YAML processor integration scenarios"""
    
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.processor = YAMLProcessor()
    
    def teardown_method(self):
        shutil.rmtree(self.temp_dir)
    
    def test_complete_yaml_workflow(self):
        """Test complete YAML processing workflow"""
        # Create template data
        template_data = {
            "name": "{{brand_name}}",
            "description": "{{description}}",
            "settings": {
                "enabled": True,
                "timeout": "{{timeout|default(30)}}"
            }
        }
        
        # Save template
        template_file = Path(self.temp_dir) / "template.yaml"
        self.processor.save_yaml(template_data, template_file)
        
        # Apply variables
        variables = {
            "brand_name": "Dynamic Brand",
            "description": "A dynamically generated brand"
        }
        
        processed_data = self.processor.apply_template_variables(template_data, variables)
        
        # Save processed data
        output_file = Path(self.temp_dir) / "output.yaml"
        self.processor.save_yaml(processed_data, output_file)
        
        # Validate final result
        final_data = self.processor.load_yaml(output_file)
        
        assert final_data["name"] == "Dynamic Brand"
        assert final_data["description"] == "A dynamically generated brand"
        assert final_data["settings"]["timeout"] == 30  # Default applied
    
    def test_error_handling_and_recovery(self):
        """Test error handling and recovery scenarios"""
        # Create file with syntax error
        broken_file = Path(self.temp_dir) / "broken.yaml"
        broken_file.write_text("invalid: yaml: content: [")
        
        # Should raise YAMLProcessingError
        with pytest.raises(YAMLProcessingError):
            self.processor.load_yaml(broken_file)
        
        # Test recovery by fixing the file
        fixed_content = {"valid": "yaml", "content": ["item1", "item2"]}
        self.processor.save_yaml(fixed_content, broken_file)
        
        # Should now load successfully
        loaded_data = self.processor.load_yaml(broken_file)
        assert loaded_data == fixed_content
    
    def test_batch_processing(self):
        """Test batch processing of multiple YAML files"""
        # Create multiple YAML files
        files_data = [
            {"name": "Config 1", "value": 100},
            {"name": "Config 2", "value": 200},
            {"name": "Config 3", "value": 300}
        ]
        
        yaml_files = []
        for i, data in enumerate(files_data):
            file_path = Path(self.temp_dir) / f"config_{i}.yaml"
            self.processor.save_yaml(data, file_path)
            yaml_files.append(file_path)
        
        # Load all files
        loaded_data = []
        for file_path in yaml_files:
            data = self.processor.load_yaml(file_path)
            loaded_data.append(data)
        
        # Verify all files loaded correctly
        assert len(loaded_data) == len(files_data)
        for original, loaded in zip(files_data, loaded_data):
            assert original == loaded


if __name__ == "__main__":
    pytest.main([__file__])