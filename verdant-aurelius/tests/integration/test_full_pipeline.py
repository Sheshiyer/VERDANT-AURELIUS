"""
Integration Tests for Content Manufacturing Pipeline
Tests the complete flow from brand creation to Gramax document generation
"""

import pytest
import asyncio
import tempfile
import shutil
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime, timedelta
import json
import yaml

# Import all core systems
import sys
sys.path.append(str(Path(__file__).parent.parent.parent))

from core.brand_manager import (
    EnhancedBrandManager, BrandMetadata, BrandStatus, 
    PipelineStage, ValidationLevel
)
from core.file_validator import FileValidator, YAMLProcessor
from core.gramax_generator import GramaxPipeline, MarkdownTransformer
from core.error_processor import ErrorProcessor, ErrorCategory, ErrorSeverity
from core.validation_system import RealTimeValidationSystem, ValidationLevel as VLevel
from core.accessibility_system import AccessibilitySystem, AccessibilityLevel
from ui.workflows.brand_workflow import BrandWorkflowManager, WorkflowStep


class TestFullPipelineIntegration:
    """Test complete pipeline integration"""
    
    @pytest.fixture
    def temp_workspace(self):
        """Create temporary workspace for testing"""
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def mock_brand_data(self):
        """Mock brand data for testing"""
        return {
            "name": "Test Brand",
            "description": "A test brand for integration testing",
            "target_demographic": "Tech enthusiasts aged 25-40",
            "main_challenge": "Standing out in crowded market",
            "product_name": "InnovateTech Pro",
            "brand_voice": "Professional yet approachable",
            "color_palette": ["#2563eb", "#7c3aed", "#059669"],
            "typography": "Modern sans-serif",
            "logo_style": "Minimalist geometric"
        }
    
    @pytest.fixture
    async def integrated_systems(self, temp_workspace):
        """Initialize all integrated systems"""
        systems = {
            'brand_manager': EnhancedBrandManager(str(temp_workspace)),
            'file_validator': FileValidator(),
            'yaml_processor': YAMLProcessor(),
            'gramax_pipeline': GramaxPipeline(str(temp_workspace / "gramax")),
            'error_processor': ErrorProcessor(),
            'validation_system': RealTimeValidationSystem(),
            'accessibility_system': AccessibilitySystem(),
            'workflow_manager': BrandWorkflowManager()
        }
        
        # Initialize systems
        await systems['validation_system'].initialize()
        await systems['accessibility_system'].initialize()
        
        return systems
    
    @pytest.mark.asyncio
    async def test_complete_brand_creation_flow(self, integrated_systems, mock_brand_data, temp_workspace):
        """Test complete brand creation from start to finish"""
        brand_manager = integrated_systems['brand_manager']
        validation_system = integrated_systems['validation_system']
        error_processor = integrated_systems['error_processor']
        
        # Step 1: Create brand with validation
        try:
            brand_path = await brand_manager.create_brand(
                name=mock_brand_data['name'],
                description=mock_brand_data['description'],
                metadata=mock_brand_data
            )
            
            assert brand_path.exists()
            assert (brand_path / "metadata.yaml").exists()
            
            # Step 2: Validate brand structure
            validation_result = await validation_system.validate_stage(
                stage_id="brand_creation",
                data=mock_brand_data
            )
            
            assert validation_result.is_valid
            assert validation_result.overall_score >= 0.8
            
            # Step 3: Verify folder structure
            expected_folders = [
                "configs", "templates", "assets", "outputs", 
                "references", "workspace"
            ]
            
            for folder in expected_folders:
                assert (brand_path / folder).exists()
                
        except Exception as e:
            # Test error handling
            error_context = error_processor.create_error_context(
                operation="brand_creation",
                component="brand_manager",
                user_data=mock_brand_data
            )
            
            recovery_actions = await error_processor.process_error(e, error_context)
            assert len(recovery_actions) > 0
            assert any(action.can_auto_recover for action in recovery_actions)
    
    @pytest.mark.asyncio
    async def test_workflow_progression(self, integrated_systems, mock_brand_data):
        """Test workflow progression through all stages"""
        workflow_manager = integrated_systems['workflow_manager']
        validation_system = integrated_systems['validation_system']
        
        # Initialize workflow
        workflow_manager.initialize_workflow(mock_brand_data)
        
        # Test each workflow step
        workflow_steps = [
            WorkflowStep.BRAND_BASICS,
            WorkflowStep.VISUAL_IDENTITY,
            WorkflowStep.VOICE_TONE,
            WorkflowStep.ASSETS_TEMPLATES,
            WorkflowStep.REVIEW_FINALIZE
        ]
        
        for step in workflow_steps:
            # Validate step requirements
            validation_result = await validation_system.validate_form(
                form_id=f"workflow_{step.value}",
                data=workflow_manager.get_current_data()
            )
            
            if validation_result.is_valid:
                # Progress to next step
                success = workflow_manager.next_step()
                if step != WorkflowStep.REVIEW_FINALIZE:  # Last step
                    assert success
            else:
                # Handle validation failures
                assert len(validation_result.field_results) > 0
                
        # Verify final state
        assert workflow_manager.is_complete()
        assert workflow_manager.get_completion_percentage() == 100.0
    
    @pytest.mark.asyncio
    async def test_file_validation_integration(self, integrated_systems, temp_workspace):
        """Test file validation across different file types"""
        file_validator = integrated_systems['file_validator']
        yaml_processor = integrated_systems['yaml_processor']
        
        # Create test files
        test_files = {
            'valid_yaml': {
                'path': temp_workspace / "test_config.yaml",
                'content': yaml.dump({
                    'brand': {'name': 'Test', 'version': '1.0'},
                    'settings': {'theme': 'dark', 'language': 'en'}
                })
            },
            'invalid_yaml': {
                'path': temp_workspace / "invalid.yaml",
                'content': "invalid: yaml: content: ["
            },
            'image_file': {
                'path': temp_workspace / "logo.svg",
                'content': '<svg><circle cx="50" cy="50" r="40"/></svg>'
            }
        }
        
        # Write test files
        for file_info in test_files.values():
            file_info['path'].write_text(file_info['content'])
        
        # Test YAML validation
        yaml_result = await yaml_processor.validate_file(
            test_files['valid_yaml']['path']
        )
        assert yaml_result['valid']
        assert yaml_result['data'] is not None
        
        # Test invalid YAML handling
        invalid_result = await yaml_processor.validate_file(
            test_files['invalid_yaml']['path']
        )
        assert not invalid_result['valid']
        assert 'error' in invalid_result
        
        # Test file type validation
        for file_path in [f['path'] for f in test_files.values()]:
            validation_result = await file_validator.validate_file(file_path)
            assert 'file_type' in validation_result
            assert 'size' in validation_result
    
    @pytest.mark.asyncio
    async def test_gramax_generation_pipeline(self, integrated_systems, mock_brand_data, temp_workspace):
        """Test complete Gramax document generation"""
        gramax_pipeline = integrated_systems['gramax_pipeline']
        brand_manager = integrated_systems['brand_manager']
        
        # Create brand first
        brand_path = await brand_manager.create_brand(
            name=mock_brand_data['name'],
            description=mock_brand_data['description'],
            metadata=mock_brand_data
        )
        
        # Generate Gramax documentation
        generation_result = await gramax_pipeline.generate_documentation(
            brand_data=mock_brand_data,
            output_path=temp_workspace / "gramax_output"
        )
        
        assert generation_result.success
        assert generation_result.files_generated > 0
        
        # Verify generated structure
        gramax_output = temp_workspace / "gramax_output"
        assert gramax_output.exists()
        
        # Check for expected files
        expected_files = [
            "00-foundation/brand-dna.md",
            "01-market-understanding/buyer-personas.md",
            "02-product-detailing/positioning.md",
            ".gramax/catalog.yaml"
        ]
        
        for expected_file in expected_files:
            file_path = gramax_output / expected_file
            assert file_path.exists(), f"Missing expected file: {expected_file}"
            
            # Validate content is not empty
            if file_path.suffix == '.md':
                content = file_path.read_text()
                assert len(content.strip()) > 0
                assert '# ' in content  # Has markdown headers
    
    @pytest.mark.asyncio
    async def test_error_recovery_integration(self, integrated_systems, mock_brand_data):
        """Test error recovery across systems"""
        error_processor = integrated_systems['error_processor']
        brand_manager = integrated_systems['brand_manager']
        
        # Simulate various error conditions
        error_scenarios = [
            {
                'operation': 'invalid_brand_name',
                'data': {**mock_brand_data, 'name': ''},
                'expected_category': ErrorCategory.VALIDATION
            },
            {
                'operation': 'missing_required_field',
                'data': {k: v for k, v in mock_brand_data.items() if k != 'description'},
                'expected_category': ErrorCategory.VALIDATION
            }
        ]
        
        for scenario in error_scenarios:
            try:
                # Attempt operation that should fail
                await brand_manager.create_brand(
                    name=scenario['data'].get('name', 'test'),
                    description=scenario['data'].get('description', ''),
                    metadata=scenario['data']
                )
                
                # If we get here, the operation didn't fail as expected
                pytest.fail(f"Expected error for scenario: {scenario['operation']}")
                
            except Exception as e:
                # Test error processing
                error_context = error_processor.create_error_context(
                    operation=scenario['operation'],
                    component="brand_manager",
                    user_data=scenario['data']
                )
                
                recovery_actions = await error_processor.process_error(e, error_context)
                
                assert len(recovery_actions) > 0
                
                # Test recovery action execution
                for action in recovery_actions:
                    if action.can_auto_recover:
                        recovery_result = await error_processor.execute_recovery_action(action)
                        assert recovery_result is not None
    
    @pytest.mark.asyncio
    async def test_accessibility_compliance(self, integrated_systems):
        """Test accessibility compliance across UI components"""
        accessibility_system = integrated_systems['accessibility_system']
        
        # Mock UI components for testing
        mock_components = [
            {
                'id': 'brand_form',
                'type': 'form',
                'elements': [
                    {'type': 'input', 'label': 'Brand Name', 'required': True},
                    {'type': 'textarea', 'label': 'Description', 'required': True},
                    {'type': 'button', 'text': 'Submit', 'role': 'submit'}
                ]
            },
            {
                'id': 'navigation_menu',
                'type': 'navigation',
                'elements': [
                    {'type': 'link', 'text': 'Dashboard', 'href': '/dashboard'},
                    {'type': 'link', 'text': 'Brands', 'href': '/brands'},
                    {'type': 'link', 'text': 'Settings', 'href': '/settings'}
                ]
            }
        ]
        
        for component in mock_components:
            # Audit component accessibility
            audit_result = await accessibility_system.audit_component(
                component_id=component['id'],
                component_data=component
            )
            
            assert audit_result.overall_score >= 0.8  # Minimum AA compliance
            assert audit_result.level in [AccessibilityLevel.AA, AccessibilityLevel.AAA]
            
            # Test keyboard navigation
            keyboard_result = await accessibility_system.test_keyboard_navigation(
                component['id']
            )
            assert keyboard_result['navigable']
            assert keyboard_result['tab_order_valid']
    
    @pytest.mark.asyncio
    async def test_performance_under_load(self, integrated_systems, mock_brand_data):
        """Test system performance under concurrent load"""
        brand_manager = integrated_systems['brand_manager']
        validation_system = integrated_systems['validation_system']
        
        # Create multiple concurrent operations
        concurrent_operations = []
        
        for i in range(10):
            brand_data = {
                **mock_brand_data,
                'name': f"Test Brand {i}",
                'description': f"Test brand {i} for load testing"
            }
            
            # Create concurrent brand creation tasks
            task = asyncio.create_task(
                brand_manager.create_brand(
                    name=brand_data['name'],
                    description=brand_data['description'],
                    metadata=brand_data
                )
            )
            concurrent_operations.append(task)
        
        # Execute all operations concurrently
        start_time = datetime.now()
        results = await asyncio.gather(*concurrent_operations, return_exceptions=True)
        end_time = datetime.now()
        
        # Analyze results
        successful_operations = [r for r in results if not isinstance(r, Exception)]
        failed_operations = [r for r in results if isinstance(r, Exception)]
        
        # Performance assertions
        execution_time = (end_time - start_time).total_seconds()
        assert execution_time < 30.0  # Should complete within 30 seconds
        assert len(successful_operations) >= 8  # At least 80% success rate
        
        # Verify created brands
        for result in successful_operations:
            if hasattr(result, 'exists'):
                assert result.exists()
    
    @pytest.mark.asyncio
    async def test_data_consistency_across_systems(self, integrated_systems, mock_brand_data, temp_workspace):
        """Test data consistency across all systems"""
        brand_manager = integrated_systems['brand_manager']
        file_validator = integrated_systems['file_validator']
        gramax_pipeline = integrated_systems['gramax_pipeline']
        
        # Create brand
        brand_path = await brand_manager.create_brand(
            name=mock_brand_data['name'],
            description=mock_brand_data['description'],
            metadata=mock_brand_data
        )
        
        # Retrieve brand metadata
        metadata = await brand_manager.get_brand_metadata(mock_brand_data['name'])
        
        # Verify data consistency
        assert metadata.name == mock_brand_data['name']
        assert metadata.description == mock_brand_data['description']
        
        # Validate metadata file
        metadata_file = brand_path / "metadata.yaml"
        validation_result = await file_validator.validate_file(metadata_file)
        
        assert validation_result['valid']
        assert validation_result['file_type'] == 'yaml'
        
        # Generate Gramax docs and verify consistency
        generation_result = await gramax_pipeline.generate_documentation(
            brand_data=mock_brand_data,
            output_path=temp_workspace / "consistency_test"
        )
        
        assert generation_result.success
        
        # Check that generated content reflects original data
        brand_dna_file = temp_workspace / "consistency_test" / "00-foundation" / "brand-dna.md"
        if brand_dna_file.exists():
            content = brand_dna_file.read_text()
            assert mock_brand_data['name'] in content
            assert mock_brand_data['description'] in content


class TestSystemIntegrationEdgeCases:
    """Test edge cases and boundary conditions"""
    
    @pytest.mark.asyncio
    async def test_concurrent_brand_operations(self, integrated_systems, temp_workspace):
        """Test concurrent operations on the same brand"""
        brand_manager = integrated_systems['brand_manager']
        
        brand_data = {
            'name': 'Concurrent Test Brand',
            'description': 'Testing concurrent operations',
            'target_demographic': 'Test users'
        }
        
        # Create brand
        brand_path = await brand_manager.create_brand(
            name=brand_data['name'],
            description=brand_data['description'],
            metadata=brand_data
        )
        
        # Perform concurrent operations
        update_tasks = []
        for i in range(5):
            updated_data = {
                **brand_data,
                'description': f'Updated description {i}',
                'version': f'1.{i}'
            }
            
            task = asyncio.create_task(
                brand_manager.update_brand_metadata(
                    brand_data['name'],
                    updated_data
                )
            )
            update_tasks.append(task)
        
        # Execute concurrent updates
        results = await asyncio.gather(*update_tasks, return_exceptions=True)
        
        # Verify final state is consistent
        final_metadata = await brand_manager.get_brand_metadata(brand_data['name'])
        assert final_metadata is not None
        assert final_metadata.name == brand_data['name']
    
    @pytest.mark.asyncio
    async def test_large_file_handling(self, integrated_systems, temp_workspace):
        """Test handling of large files and datasets"""
        file_validator = integrated_systems['file_validator']
        
        # Create large test file
        large_content = "x" * (10 * 1024 * 1024)  # 10MB
        large_file = temp_workspace / "large_file.txt"
        large_file.write_text(large_content)
        
        # Test validation with size limits
        validation_result = await file_validator.validate_file(
            large_file,
            max_size_mb=5  # Smaller than file size
        )
        
        assert not validation_result['valid']
        assert 'size_exceeded' in validation_result.get('errors', [])
    
    @pytest.mark.asyncio
    async def test_memory_cleanup(self, integrated_systems):
        """Test memory cleanup and resource management"""
        validation_system = integrated_systems['validation_system']
        
        # Create many validation operations
        for i in range(100):
            await validation_system.validate_field(
                field_id=f"test_field_{i}",
                value=f"test_value_{i}",
                rules=['required', 'min_length:5']
            )
        
        # Force cleanup
        await validation_system.cleanup_cache()
        
        # Verify cache is cleaned
        cache_size = len(validation_system._validation_cache)
        assert cache_size < 50  # Should have cleaned up old entries


if __name__ == "__main__":
    # Run integration tests
    pytest.main([__file__, "-v", "--asyncio-mode=auto"])