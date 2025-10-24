"""
Unit tests for Brand Workflow System
Tests for workflow management, step navigation, and user interaction patterns.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path
import tempfile
import shutil

from ui.workflows.brand_workflow import (
    WorkflowStep, BrandData, WorkflowState, BrandWorkflowManager
)
from core.brand_manager import BrandManager, BrandStatus
from ui.styles.design_system import DesignSystem


class TestWorkflowStep:
    """Test WorkflowStep enumeration"""
    
    def test_workflow_step_values(self):
        """Test that all expected workflow steps exist"""
        expected_steps = [
            "BRAND_SELECTION",
            "FOUNDATION_SETUP", 
            "DATA_SOURCES",
            "MODEL_SELECTION",
            "CONFIGURATION",
            "VALIDATION",
            "EXECUTION",
            "REVIEW"
        ]
        
        for step_name in expected_steps:
            assert hasattr(WorkflowStep, step_name)
    
    def test_workflow_step_order(self):
        """Test that workflow steps have correct ordering"""
        steps = list(WorkflowStep)
        
        # Check that steps are in logical order
        assert steps.index(WorkflowStep.BRAND_SELECTION) < steps.index(WorkflowStep.FOUNDATION_SETUP)
        assert steps.index(WorkflowStep.FOUNDATION_SETUP) < steps.index(WorkflowStep.DATA_SOURCES)
        assert steps.index(WorkflowStep.DATA_SOURCES) < steps.index(WorkflowStep.MODEL_SELECTION)
        assert steps.index(WorkflowStep.MODEL_SELECTION) < steps.index(WorkflowStep.CONFIGURATION)
        assert steps.index(WorkflowStep.CONFIGURATION) < steps.index(WorkflowStep.VALIDATION)
        assert steps.index(WorkflowStep.VALIDATION) < steps.index(WorkflowStep.EXECUTION)
        assert steps.index(WorkflowStep.EXECUTION) < steps.index(WorkflowStep.REVIEW)


class TestBrandData:
    """Test BrandData dataclass"""
    
    def test_brand_data_creation(self):
        """Test creating BrandData instance"""
        brand_data = BrandData(
            name="Test Brand",
            description="A test brand for testing",
            industry="Technology",
            target_audience="Developers",
            brand_voice="Professional and friendly"
        )
        
        assert brand_data.name == "Test Brand"
        assert brand_data.description == "A test brand for testing"
        assert brand_data.industry == "Technology"
        assert brand_data.target_audience == "Developers"
        assert brand_data.brand_voice == "Professional and friendly"
    
    def test_brand_data_defaults(self):
        """Test BrandData default values"""
        brand_data = BrandData()
        
        assert brand_data.name == ""
        assert brand_data.description == ""
        assert brand_data.industry == ""
        assert brand_data.target_audience == ""
        assert brand_data.brand_voice == ""
        assert brand_data.config_files == {}
        assert brand_data.asset_files == {}
        assert brand_data.data_sources == {}
        assert brand_data.model_config == {}
        assert brand_data.pipeline_config == {}
    
    def test_brand_data_validation(self):
        """Test BrandData validation"""
        brand_data = BrandData(
            name="Test Brand",
            description="A test brand",
            industry="Technology"
        )
        
        validation_result = brand_data.validate()
        
        # Should have validation method
        assert hasattr(brand_data, 'validate')
        assert isinstance(validation_result, dict)
        assert "valid" in validation_result
        assert "errors" in validation_result
    
    def test_brand_data_to_dict(self):
        """Test BrandData serialization to dictionary"""
        brand_data = BrandData(
            name="Test Brand",
            description="A test brand",
            industry="Technology"
        )
        
        brand_dict = brand_data.to_dict()
        
        assert isinstance(brand_dict, dict)
        assert brand_dict["name"] == "Test Brand"
        assert brand_dict["description"] == "A test brand"
        assert brand_dict["industry"] == "Technology"


class TestWorkflowState:
    """Test WorkflowState dataclass"""
    
    def test_workflow_state_creation(self):
        """Test creating WorkflowState instance"""
        brand_data = BrandData(name="Test Brand")
        
        workflow_state = WorkflowState(
            current_step=WorkflowStep.BRAND_SELECTION,
            brand_data=brand_data,
            completed_steps=[],
            validation_errors={},
            can_proceed=True
        )
        
        assert workflow_state.current_step == WorkflowStep.BRAND_SELECTION
        assert workflow_state.brand_data == brand_data
        assert workflow_state.completed_steps == []
        assert workflow_state.validation_errors == {}
        assert workflow_state.can_proceed is True
    
    def test_workflow_state_step_completion(self):
        """Test workflow state step completion tracking"""
        workflow_state = WorkflowState()
        
        # Initially no steps completed
        assert len(workflow_state.completed_steps) == 0
        assert not workflow_state.is_step_completed(WorkflowStep.BRAND_SELECTION)
        
        # Mark step as completed
        workflow_state.mark_step_completed(WorkflowStep.BRAND_SELECTION)
        
        assert WorkflowStep.BRAND_SELECTION in workflow_state.completed_steps
        assert workflow_state.is_step_completed(WorkflowStep.BRAND_SELECTION)
    
    def test_workflow_state_validation_errors(self):
        """Test workflow state validation error tracking"""
        workflow_state = WorkflowState()
        
        # Initially no validation errors
        assert len(workflow_state.validation_errors) == 0
        
        # Add validation error
        workflow_state.add_validation_error(WorkflowStep.FOUNDATION_SETUP, "Missing required field")
        
        assert WorkflowStep.FOUNDATION_SETUP in workflow_state.validation_errors
        assert "Missing required field" in workflow_state.validation_errors[WorkflowStep.FOUNDATION_SETUP]
        
        # Clear validation errors for step
        workflow_state.clear_validation_errors(WorkflowStep.FOUNDATION_SETUP)
        
        assert WorkflowStep.FOUNDATION_SETUP not in workflow_state.validation_errors
    
    def test_workflow_state_progress_calculation(self):
        """Test workflow state progress calculation"""
        workflow_state = WorkflowState()
        
        # Initially 0% progress
        assert workflow_state.get_progress_percentage() == 0
        
        # Complete some steps
        total_steps = len(list(WorkflowStep))
        workflow_state.mark_step_completed(WorkflowStep.BRAND_SELECTION)
        workflow_state.mark_step_completed(WorkflowStep.FOUNDATION_SETUP)
        
        expected_progress = (2 / total_steps) * 100
        assert workflow_state.get_progress_percentage() == expected_progress


class TestBrandWorkflowManager:
    """Test BrandWorkflowManager functionality"""
    
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.brand_manager = Mock(spec=BrandManager)
        self.design_system = DesignSystem()
        
        self.workflow_manager = BrandWorkflowManager(
            brand_manager=self.brand_manager,
            design_system=self.design_system
        )
    
    def teardown_method(self):
        shutil.rmtree(self.temp_dir)
    
    def test_workflow_manager_initialization(self):
        """Test workflow manager initialization"""
        assert self.workflow_manager.brand_manager == self.brand_manager
        assert self.workflow_manager.design_system == self.design_system
        assert self.workflow_manager.state.current_step == WorkflowStep.BRAND_SELECTION
        assert len(self.workflow_manager.state.completed_steps) == 0
    
    def test_workflow_manager_step_navigation(self):
        """Test workflow manager step navigation"""
        # Test next step
        initial_step = self.workflow_manager.state.current_step
        self.workflow_manager.next_step()
        
        # Should advance to next step
        steps = list(WorkflowStep)
        expected_next_step = steps[steps.index(initial_step) + 1]
        assert self.workflow_manager.state.current_step == expected_next_step
        
        # Test previous step
        self.workflow_manager.previous_step()
        assert self.workflow_manager.state.current_step == initial_step
    
    def test_workflow_manager_step_validation(self):
        """Test workflow manager step validation"""
        # Mock validation for brand selection step
        self.workflow_manager.state.brand_data.name = "Test Brand"
        
        validation_result = self.workflow_manager.validate_current_step()
        
        assert isinstance(validation_result, dict)
        assert "valid" in validation_result
        assert "errors" in validation_result
    
    def test_workflow_manager_brand_selection_step(self):
        """Test brand selection step functionality"""
        # Test creating new brand
        brand_data = {
            "name": "New Brand",
            "description": "A new brand for testing",
            "industry": "Technology"
        }
        
        self.workflow_manager.create_new_brand(brand_data)
        
        assert self.workflow_manager.state.brand_data.name == "New Brand"
        assert self.workflow_manager.state.brand_data.description == "A new brand for testing"
        assert self.workflow_manager.state.brand_data.industry == "Technology"
    
    def test_workflow_manager_existing_brand_selection(self):
        """Test selecting existing brand"""
        # Mock existing brand
        existing_brand = Mock()
        existing_brand.name = "Existing Brand"
        existing_brand.metadata.description = "An existing brand"
        existing_brand.status = BrandStatus.COMPLETE
        
        self.brand_manager.get_brand.return_value = existing_brand
        
        self.workflow_manager.select_existing_brand("existing-brand-id")
        
        assert self.workflow_manager.state.brand_data.name == "Existing Brand"
        self.brand_manager.get_brand.assert_called_once_with("existing-brand-id")
    
    def test_workflow_manager_foundation_setup_step(self):
        """Test foundation setup step functionality"""
        # Test uploading config files
        config_files = {
            "brand_config": "/path/to/brand.yaml",
            "guardrails": "/path/to/guardrails.yaml"
        }
        
        self.workflow_manager.upload_config_files(config_files)
        
        assert self.workflow_manager.state.brand_data.config_files == config_files
    
    def test_workflow_manager_data_sources_step(self):
        """Test data sources configuration step"""
        # Test configuring data sources
        data_sources = {
            "mcp_tools": {"enabled": True, "tools": ["perplexity", "exa"]},
            "web_scrapers": {"enabled": True, "targets": ["competitors"]},
            "brand_defaults": {"enabled": True}
        }
        
        self.workflow_manager.configure_data_sources(data_sources)
        
        assert self.workflow_manager.state.brand_data.data_sources == data_sources
    
    def test_workflow_manager_model_selection_step(self):
        """Test model selection step functionality"""
        # Test selecting model
        model_config = {
            "primary_model": "claude-sonnet-4",
            "fallback_model": "gpt-4",
            "temperature": 0.7,
            "max_tokens": 4000
        }
        
        self.workflow_manager.select_model(model_config)
        
        assert self.workflow_manager.state.brand_data.model_config == model_config
    
    def test_workflow_manager_configuration_step(self):
        """Test configuration step functionality"""
        # Test pipeline configuration
        pipeline_config = {
            "stages": ["00-foundation", "01-market-understanding"],
            "validation_gates": True,
            "auto_save": True,
            "output_format": "markdown"
        }
        
        self.workflow_manager.configure_pipeline(pipeline_config)
        
        assert self.workflow_manager.state.brand_data.pipeline_config == pipeline_config
    
    def test_workflow_manager_validation_step(self):
        """Test validation step functionality"""
        # Set up complete brand data
        self.workflow_manager.state.brand_data.name = "Complete Brand"
        self.workflow_manager.state.brand_data.description = "A complete brand"
        self.workflow_manager.state.brand_data.config_files = {"brand_config": "/path/to/config"}
        
        # Test validation
        validation_result = self.workflow_manager.validate_complete_setup()
        
        assert isinstance(validation_result, dict)
        assert "valid" in validation_result
        assert "errors" in validation_result
        assert "warnings" in validation_result
    
    def test_workflow_manager_execution_step(self):
        """Test execution step functionality"""
        # Mock pipeline execution
        with patch.object(self.workflow_manager, '_execute_pipeline') as mock_execute:
            mock_execute.return_value = {"success": True, "results": {}}
            
            execution_result = self.workflow_manager.execute_pipeline()
            
            assert execution_result["success"] is True
            mock_execute.assert_called_once()
    
    def test_workflow_manager_review_step(self):
        """Test review step functionality"""
        # Mock execution results
        self.workflow_manager.execution_results = {
            "stages_completed": ["00-foundation", "01-market-understanding"],
            "outputs_generated": ["personas.json", "competitors.json"],
            "validation_passed": True
        }
        
        review_data = self.workflow_manager.get_review_data()
        
        assert "stages_completed" in review_data
        assert "outputs_generated" in review_data
        assert "validation_passed" in review_data
        assert review_data["validation_passed"] is True
    
    def test_workflow_manager_save_state(self):
        """Test workflow state saving"""
        # Set up some state
        self.workflow_manager.state.brand_data.name = "Test Brand"
        self.workflow_manager.state.current_step = WorkflowStep.FOUNDATION_SETUP
        
        # Test save state
        save_result = self.workflow_manager.save_state()
        
        assert save_result["success"] is True
        assert "save_point_id" in save_result
    
    def test_workflow_manager_load_state(self):
        """Test workflow state loading"""
        # Mock save point
        save_point_id = "test-save-point-123"
        
        with patch.object(self.workflow_manager, '_load_state_from_save_point') as mock_load:
            mock_load.return_value = True
            
            load_result = self.workflow_manager.load_state(save_point_id)
            
            assert load_result is True
            mock_load.assert_called_once_with(save_point_id)
    
    def test_workflow_manager_reset_workflow(self):
        """Test workflow reset functionality"""
        # Set up some state
        self.workflow_manager.state.brand_data.name = "Test Brand"
        self.workflow_manager.state.current_step = WorkflowStep.VALIDATION
        self.workflow_manager.state.completed_steps = [WorkflowStep.BRAND_SELECTION]
        
        # Reset workflow
        self.workflow_manager.reset_workflow()
        
        # Should be back to initial state
        assert self.workflow_manager.state.current_step == WorkflowStep.BRAND_SELECTION
        assert len(self.workflow_manager.state.completed_steps) == 0
        assert self.workflow_manager.state.brand_data.name == ""
    
    def test_workflow_manager_can_proceed_validation(self):
        """Test workflow proceed validation"""
        # Initially should not be able to proceed without brand data
        assert self.workflow_manager.can_proceed_to_next_step() is False
        
        # Add required brand data
        self.workflow_manager.state.brand_data.name = "Test Brand"
        self.workflow_manager.state.brand_data.description = "Test description"
        
        # Should now be able to proceed
        assert self.workflow_manager.can_proceed_to_next_step() is True
    
    def test_workflow_manager_error_handling(self):
        """Test workflow error handling"""
        # Test handling validation errors
        validation_errors = {
            "name": "Brand name is required",
            "description": "Description must be at least 10 characters"
        }
        
        self.workflow_manager.handle_validation_errors(validation_errors)
        
        assert WorkflowStep.BRAND_SELECTION in self.workflow_manager.state.validation_errors
        assert self.workflow_manager.state.can_proceed is False
    
    def test_workflow_manager_breadcrumb_navigation(self):
        """Test breadcrumb navigation functionality"""
        # Advance through several steps
        self.workflow_manager.state.current_step = WorkflowStep.CONFIGURATION
        self.workflow_manager.state.completed_steps = [
            WorkflowStep.BRAND_SELECTION,
            WorkflowStep.FOUNDATION_SETUP,
            WorkflowStep.DATA_SOURCES
        ]
        
        breadcrumbs = self.workflow_manager.get_breadcrumbs()
        
        assert len(breadcrumbs) > 0
        assert any("Brand Selection" in item["text"] for item in breadcrumbs)
        assert any("Foundation Setup" in item["text"] for item in breadcrumbs)
    
    def test_workflow_manager_progress_tracking(self):
        """Test workflow progress tracking"""
        # Complete some steps
        self.workflow_manager.state.mark_step_completed(WorkflowStep.BRAND_SELECTION)
        self.workflow_manager.state.mark_step_completed(WorkflowStep.FOUNDATION_SETUP)
        
        progress = self.workflow_manager.get_progress()
        
        assert "percentage" in progress
        assert "current_step" in progress
        assert "completed_steps" in progress
        assert "total_steps" in progress
        
        assert progress["percentage"] > 0
        assert progress["completed_steps"] == 2
    
    def test_workflow_manager_step_descriptions(self):
        """Test workflow step descriptions"""
        descriptions = self.workflow_manager.get_step_descriptions()
        
        assert isinstance(descriptions, dict)
        
        for step in WorkflowStep:
            assert step in descriptions
            assert isinstance(descriptions[step], dict)
            assert "title" in descriptions[step]
            assert "description" in descriptions[step]
    
    def test_workflow_manager_validation_rules(self):
        """Test workflow validation rules"""
        validation_rules = self.workflow_manager.get_validation_rules()
        
        assert isinstance(validation_rules, dict)
        
        for step in WorkflowStep:
            if step in validation_rules:
                assert isinstance(validation_rules[step], list)
                for rule in validation_rules[step]:
                    assert "field" in rule
                    assert "validator" in rule


class TestWorkflowIntegration:
    """Test workflow integration with other components"""
    
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.brand_manager = Mock(spec=BrandManager)
        self.design_system = DesignSystem()
    
    def teardown_method(self):
        shutil.rmtree(self.temp_dir)
    
    def test_workflow_brand_manager_integration(self):
        """Test workflow integration with brand manager"""
        workflow_manager = BrandWorkflowManager(
            brand_manager=self.brand_manager,
            design_system=self.design_system
        )
        
        # Test creating brand through workflow
        brand_data = {
            "name": "Integration Test Brand",
            "description": "Testing integration"
        }
        
        self.brand_manager.create_brand.return_value = Mock(id="new-brand-id")
        
        workflow_manager.create_new_brand(brand_data)
        
        # Should interact with brand manager
        assert workflow_manager.state.brand_data.name == "Integration Test Brand"
    
    def test_workflow_design_system_integration(self):
        """Test workflow integration with design system"""
        workflow_manager = BrandWorkflowManager(
            brand_manager=self.brand_manager,
            design_system=self.design_system
        )
        
        # Test that workflow uses design system for UI components
        assert workflow_manager.design_system == self.design_system
        
        # Test UI component creation uses design system
        progress_indicator = workflow_manager._create_progress_indicator()
        assert hasattr(progress_indicator, 'design_system')
    
    def test_workflow_error_processor_integration(self):
        """Test workflow integration with error processor"""
        workflow_manager = BrandWorkflowManager(
            brand_manager=self.brand_manager,
            design_system=self.design_system
        )
        
        # Test error handling during workflow
        with patch.object(workflow_manager, '_handle_workflow_error') as mock_error_handler:
            # Simulate an error during validation
            try:
                raise ValueError("Test validation error")
            except ValueError as e:
                workflow_manager._handle_workflow_error(e, WorkflowStep.VALIDATION)
            
            mock_error_handler.assert_called_once()


if __name__ == "__main__":
    pytest.main([__file__])