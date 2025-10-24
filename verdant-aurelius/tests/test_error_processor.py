"""
Unit tests for the Error Processing System
Comprehensive test coverage for error handling, recovery, and graceful degradation.
"""

import pytest
import tempfile
import json
import yaml
from pathlib import Path
from datetime import datetime, timezone
from unittest.mock import Mock, patch, MagicMock
import asyncio

from core.error_processor import (
    ErrorProcessor, ErrorCategory, ErrorSeverity, RecoveryStrategy,
    ErrorContext, RecoveryAction, SavePoint, ProcessedError,
    ErrorClassifier, RecoveryEngine, SavePointManager,
    ProcessedErrorException, with_fallback, partial_success
)


class TestErrorClassifier:
    """Test error classification functionality"""
    
    def setup_method(self):
        self.classifier = ErrorClassifier()
    
    def test_classify_validation_error(self):
        """Test classification of validation errors"""
        error = ValueError("Invalid input format")
        context = ErrorContext(operation="validate_input")
        
        category, severity = self.classifier.classify_error(error, context)
        
        assert category == ErrorCategory.VALIDATION
        assert severity == ErrorSeverity.LOW
    
    def test_classify_configuration_error(self):
        """Test classification of configuration errors"""
        error = Exception("YAML configuration error")
        context = ErrorContext(file_path="config.yaml")
        
        category, severity = self.classifier.classify_error(error, context)
        
        assert category == ErrorCategory.CONFIGURATION
        assert severity == ErrorSeverity.MEDIUM
    
    def test_classify_system_error(self):
        """Test classification of system errors"""
        error = RuntimeError("System internal error")
        context = ErrorContext(operation="system_operation")
        
        category, severity = self.classifier.classify_error(error, context)
        
        assert category == ErrorCategory.SYSTEM
        assert severity == ErrorSeverity.HIGH
    
    def test_classify_network_error(self):
        """Test classification of network errors"""
        error = ConnectionError("Network connection failed")
        context = ErrorContext(operation="api_call")
        
        category, severity = self.classifier.classify_error(error, context)
        
        assert category == ErrorCategory.NETWORK
        assert severity == ErrorSeverity.MEDIUM
    
    def test_classify_unknown_error(self):
        """Test classification of unknown errors"""
        error = Exception("Unknown error type")
        context = ErrorContext()
        
        category, severity = self.classifier.classify_error(error, context)
        
        assert category == ErrorCategory.UNKNOWN
        assert severity == ErrorSeverity.MEDIUM


class TestRecoveryEngine:
    """Test recovery strategy generation and execution"""
    
    def setup_method(self):
        self.recovery_engine = RecoveryEngine()
    
    def test_generate_validation_recovery_actions(self):
        """Test recovery actions for validation errors"""
        error = ProcessedError(
            id="test-error",
            timestamp=datetime.now(timezone.utc),
            category=ErrorCategory.VALIDATION,
            severity=ErrorSeverity.LOW,
            message="Validation failed",
            details="Field validation error",
            context=ErrorContext()
        )
        
        actions = self.recovery_engine.generate_recovery_actions(error)
        
        assert len(actions) > 0
        assert any(action.strategy == RecoveryStrategy.MANUAL for action in actions)
        assert any(action.strategy == RecoveryStrategy.FALLBACK for action in actions)
    
    def test_generate_system_recovery_actions(self):
        """Test recovery actions for system errors"""
        error = ProcessedError(
            id="test-error",
            timestamp=datetime.now(timezone.utc),
            category=ErrorCategory.SYSTEM,
            severity=ErrorSeverity.HIGH,
            message="System error",
            details="Internal system failure",
            context=ErrorContext()
        )
        
        actions = self.recovery_engine.generate_recovery_actions(error)
        
        assert len(actions) > 0
        assert any(action.strategy == RecoveryStrategy.RETRY for action in actions)
        assert any(action.strategy == RecoveryStrategy.RESTART for action in actions)
    
    @pytest.mark.asyncio
    async def test_execute_retry_action(self):
        """Test execution of retry recovery action"""
        action = RecoveryAction(
            strategy=RecoveryStrategy.RETRY,
            description="Retry operation",
            parameters={"max_retries": 2, "delay": 0.1}
        )
        context = ErrorContext(operation="test_operation")
        
        result = await self.recovery_engine.execute_recovery_action(action, context)
        
        assert result["success"] is True
        assert "Retried" in result["message"]
    
    @pytest.mark.asyncio
    async def test_execute_fallback_action(self):
        """Test execution of fallback recovery action"""
        action = RecoveryAction(
            strategy=RecoveryStrategy.FALLBACK,
            description="Use fallback data",
            parameters={"fallback_data": {"key": "value"}}
        )
        context = ErrorContext(operation="test_operation")
        
        result = await self.recovery_engine.execute_recovery_action(action, context)
        
        assert result["success"] is True
        assert result["fallback_data"] == {"key": "value"}
    
    @pytest.mark.asyncio
    async def test_execute_skip_action(self):
        """Test execution of skip recovery action"""
        action = RecoveryAction(
            strategy=RecoveryStrategy.SKIP,
            description="Skip operation"
        )
        context = ErrorContext(operation="test_operation")
        
        result = await self.recovery_engine.execute_recovery_action(action, context)
        
        assert result["success"] is True
        assert result["skipped"] is True


class TestSavePointManager:
    """Test save point management functionality"""
    
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.save_point_manager = SavePointManager(self.temp_dir)
    
    def teardown_method(self):
        import shutil
        shutil.rmtree(self.temp_dir)
    
    def test_create_save_point(self):
        """Test creating a save point"""
        state_data = {"key": "value", "number": 42}
        
        save_point = self.save_point_manager.create_save_point(
            stage="test-stage",
            operation="test-operation",
            state_data=state_data
        )
        
        assert save_point.id is not None
        assert save_point.stage == "test-stage"
        assert save_point.operation == "test-operation"
        assert save_point.state_data == state_data
        assert save_point.checksum is not None
    
    def test_restore_save_point(self):
        """Test restoring a save point"""
        state_data = {"key": "value", "number": 42}
        
        # Create save point
        original_save_point = self.save_point_manager.create_save_point(
            stage="test-stage",
            operation="test-operation",
            state_data=state_data
        )
        
        # Restore save point
        restored_save_point = self.save_point_manager.restore_save_point(original_save_point.id)
        
        assert restored_save_point is not None
        assert restored_save_point.id == original_save_point.id
        assert restored_save_point.state_data == state_data
    
    def test_list_save_points(self):
        """Test listing save points"""
        # Create multiple save points
        save_point1 = self.save_point_manager.create_save_point(
            stage="stage1", operation="op1", state_data={"data": 1}
        )
        save_point2 = self.save_point_manager.create_save_point(
            stage="stage2", operation="op2", state_data={"data": 2}
        )
        
        # List all save points
        all_save_points = self.save_point_manager.list_save_points()
        assert len(all_save_points) == 2
        
        # List save points for specific stage
        stage1_save_points = self.save_point_manager.list_save_points(stage="stage1")
        assert len(stage1_save_points) == 1
        assert stage1_save_points[0].id == save_point1.id
    
    def test_save_point_integrity(self):
        """Test save point integrity verification"""
        state_data = {"key": "value"}
        
        save_point = self.save_point_manager.create_save_point(
            stage="test-stage",
            operation="test-operation",
            state_data=state_data
        )
        
        # Verify integrity
        assert self.save_point_manager._verify_integrity(save_point) is True
        
        # Corrupt data and verify integrity fails
        save_point.state_data["key"] = "corrupted_value"
        assert self.save_point_manager._verify_integrity(save_point) is False


class TestErrorProcessor:
    """Test main error processor functionality"""
    
    def setup_method(self):
        self.temp_dir = tempfile.mkdtemp()
        self.error_processor = ErrorProcessor(save_directory=self.temp_dir)
    
    def teardown_method(self):
        import shutil
        shutil.rmtree(self.temp_dir)
    
    def test_process_validation_error(self):
        """Test processing a validation error"""
        error = ValueError("Invalid input format")
        context = ErrorContext(
            user_id="test-user",
            operation="validate_input",
            input_data={"field": "invalid_value"}
        )
        
        processed_error = self.error_processor.process_error(error, context)
        
        assert processed_error.category == ErrorCategory.VALIDATION
        assert processed_error.severity == ErrorSeverity.LOW
        assert processed_error.message == "Invalid input format"
        assert processed_error.context.user_id == "test-user"
        assert len(processed_error.recovery_actions) > 0
        assert processed_error.user_friendly_message is not None
    
    def test_process_system_error(self):
        """Test processing a system error"""
        error = RuntimeError("System failure")
        context = ErrorContext(operation="system_operation")
        
        processed_error = self.error_processor.process_error(error, context)
        
        assert processed_error.category == ErrorCategory.SYSTEM
        assert processed_error.severity == ErrorSeverity.HIGH
        assert len(processed_error.suggested_next_steps) > 0
        assert len(processed_error.documentation_links) > 0
    
    def test_error_boundary_success(self):
        """Test error boundary with successful operation"""
        context = ErrorContext(operation="test_operation")
        
        with self.error_processor.error_boundary(context=context):
            result = "success"
        
        # Should not raise any exception
        assert result == "success"
    
    def test_error_boundary_with_error(self):
        """Test error boundary with error"""
        context = ErrorContext(operation="test_operation")
        
        with pytest.raises(ProcessedErrorException) as exc_info:
            with self.error_processor.error_boundary(context=context):
                raise ValueError("Test error")
        
        processed_error = exc_info.value.processed_error
        assert processed_error.category == ErrorCategory.VALIDATION
        assert processed_error.message == "Test error"
    
    def test_error_boundary_with_save_point(self):
        """Test error boundary with save point creation"""
        context = ErrorContext(operation="test_operation")
        state_data = {"key": "value"}
        
        with pytest.raises(ProcessedErrorException) as exc_info:
            with self.error_processor.error_boundary(
                context=context,
                create_save_point=True,
                stage="test-stage",
                operation="test-operation",
                state_data=state_data
            ) as save_point:
                assert save_point is not None
                raise ValueError("Test error")
        
        processed_error = exc_info.value.processed_error
        assert "save_point_id" in processed_error.context.system_info
    
    def test_export_error_report(self):
        """Test exporting error report"""
        # Generate some errors
        error1 = ValueError("Error 1")
        error2 = RuntimeError("Error 2")
        
        self.error_processor.process_error(error1)
        self.error_processor.process_error(error2)
        
        # Export report
        report_path = Path(self.temp_dir) / "error_report.json"
        success = self.error_processor.export_error_report(report_path)
        
        assert success is True
        assert report_path.exists()
        
        # Verify report content
        with open(report_path, 'r') as f:
            report = json.load(f)
        
        assert "generated_at" in report
        assert report["total_errors"] == 2
        assert "errors_by_category" in report
        assert len(report["recent_errors"]) == 2
    
    def test_get_partial_results(self):
        """Test getting partial results for an error"""
        error = ValueError("Test error")
        processed_error = self.error_processor.process_error(error)
        
        # Add partial results
        processed_error.partial_results = {"partial": "data"}
        
        # Retrieve partial results
        partial_results = self.error_processor.get_partial_results(processed_error.id)
        assert partial_results == {"partial": "data"}
    
    def test_error_history_tracking(self):
        """Test error history tracking"""
        initial_count = len(self.error_processor.error_history)
        
        error1 = ValueError("Error 1")
        error2 = RuntimeError("Error 2")
        
        self.error_processor.process_error(error1)
        self.error_processor.process_error(error2)
        
        assert len(self.error_processor.error_history) == initial_count + 2


class TestProcessedError:
    """Test ProcessedError functionality"""
    
    def test_get_user_message_with_custom_message(self):
        """Test getting user message with custom message"""
        error = ProcessedError(
            id="test-error",
            timestamp=datetime.now(timezone.utc),
            category=ErrorCategory.VALIDATION,
            severity=ErrorSeverity.LOW,
            message="Technical error message",
            details="Technical details",
            context=ErrorContext(),
            user_friendly_message="Custom user message"
        )
        
        assert error.get_user_message() == "Custom user message"
    
    def test_get_user_message_validation_category(self):
        """Test getting user message for validation category"""
        error = ProcessedError(
            id="test-error",
            timestamp=datetime.now(timezone.utc),
            category=ErrorCategory.VALIDATION,
            severity=ErrorSeverity.LOW,
            message="Technical error message",
            details="Technical details",
            context=ErrorContext()
        )
        
        message = error.get_user_message()
        assert "data you provided" in message
        assert "highlighted fields" in message
    
    def test_get_user_message_system_category(self):
        """Test getting user message for system category"""
        error = ProcessedError(
            id="test-error",
            timestamp=datetime.now(timezone.utc),
            category=ErrorCategory.SYSTEM,
            severity=ErrorSeverity.HIGH,
            message="Technical error message",
            details="Technical details",
            context=ErrorContext()
        )
        
        message = error.get_user_message()
        assert "technical issue" in message
        assert "try again" in message
    
    def test_to_dict_serialization(self):
        """Test ProcessedError serialization to dictionary"""
        error = ProcessedError(
            id="test-error",
            timestamp=datetime.now(timezone.utc),
            category=ErrorCategory.VALIDATION,
            severity=ErrorSeverity.LOW,
            message="Test message",
            details="Test details",
            context=ErrorContext(user_id="test-user")
        )
        
        error_dict = error.to_dict()
        
        assert error_dict["id"] == "test-error"
        assert error_dict["category"] == "validation"
        assert error_dict["severity"] == "low"
        assert error_dict["message"] == "Test message"
        assert error_dict["context"]["user_id"] == "test-user"


class TestUtilityFunctions:
    """Test utility functions for graceful degradation"""
    
    def test_with_fallback_success(self):
        """Test with_fallback when primary function succeeds"""
        def primary_func(x):
            return x * 2
        
        def fallback_func(x):
            return x + 1
        
        wrapped_func = with_fallback(primary_func, fallback_func)
        result = wrapped_func(5)
        
        assert result == 10  # Primary function result
    
    def test_with_fallback_failure(self):
        """Test with_fallback when primary function fails"""
        def primary_func(x):
            raise ValueError("Primary failed")
        
        def fallback_func(x):
            return x + 1
        
        wrapped_func = with_fallback(primary_func, fallback_func)
        result = wrapped_func(5)
        
        assert result == 6  # Fallback function result
    
    def test_with_fallback_conditional(self):
        """Test with_fallback with conditional fallback"""
        def primary_func(x):
            if x < 0:
                raise ValueError("Negative value")
            return x * 2
        
        def fallback_func(x):
            return 0
        
        def should_fallback(error):
            return isinstance(error, ValueError)
        
        wrapped_func = with_fallback(primary_func, fallback_func, should_fallback)
        
        # Should use fallback for negative values
        result1 = wrapped_func(-5)
        assert result1 == 0
        
        # Should use primary for positive values
        result2 = wrapped_func(5)
        assert result2 == 10
    
    def test_partial_success_decorator(self):
        """Test partial_success decorator"""
        error_processor = ErrorProcessor()
        
        @partial_success
        def test_function(data):
            if "error" in data:
                raise ValueError("Test error")
            return {"result": "success"}
        
        # Test successful execution
        result = test_function({"key": "value"})
        assert result == {"result": "success"}
        
        # Test with error (would need more complex setup for partial results)
        with pytest.raises(ProcessedErrorException):
            test_function({"error": True})


class TestErrorContext:
    """Test ErrorContext functionality"""
    
    def test_error_context_creation(self):
        """Test creating error context"""
        context = ErrorContext(
            user_id="test-user",
            session_id="test-session",
            brand_id="test-brand",
            stage="test-stage",
            operation="test-operation",
            file_path="/path/to/file",
            input_data={"key": "value"},
            system_info={"os": "linux"}
        )
        
        assert context.user_id == "test-user"
        assert context.session_id == "test-session"
        assert context.brand_id == "test-brand"
        assert context.stage == "test-stage"
        assert context.operation == "test-operation"
        assert context.file_path == "/path/to/file"
        assert context.input_data == {"key": "value"}
        assert context.system_info == {"os": "linux"}
    
    def test_error_context_to_dict(self):
        """Test converting error context to dictionary"""
        context = ErrorContext(
            user_id="test-user",
            operation="test-operation",
            input_data={"key": "value"}
        )
        
        context_dict = context.to_dict()
        
        assert context_dict["user_id"] == "test-user"
        assert context_dict["operation"] == "test-operation"
        assert context_dict["input_data"] == {"key": "value"}
        # None values should be excluded
        assert "session_id" not in context_dict


class TestRecoveryAction:
    """Test RecoveryAction functionality"""
    
    def test_recovery_action_creation(self):
        """Test creating recovery action"""
        action = RecoveryAction(
            strategy=RecoveryStrategy.RETRY,
            description="Retry the operation",
            auto_executable=True,
            requires_user_input=False,
            estimated_time_seconds=30,
            success_probability=0.8,
            side_effects=["May cause delay"],
            parameters={"max_retries": 3}
        )
        
        assert action.strategy == RecoveryStrategy.RETRY
        assert action.description == "Retry the operation"
        assert action.auto_executable is True
        assert action.requires_user_input is False
        assert action.estimated_time_seconds == 30
        assert action.success_probability == 0.8
        assert action.side_effects == ["May cause delay"]
        assert action.parameters == {"max_retries": 3}
    
    def test_recovery_action_to_dict(self):
        """Test converting recovery action to dictionary"""
        action = RecoveryAction(
            strategy=RecoveryStrategy.FALLBACK,
            description="Use fallback data",
            success_probability=0.7
        )
        
        action_dict = action.to_dict()
        
        assert action_dict["strategy"] == RecoveryStrategy.FALLBACK
        assert action_dict["description"] == "Use fallback data"
        assert action_dict["success_probability"] == 0.7


class TestSavePoint:
    """Test SavePoint functionality"""
    
    def test_save_point_creation(self):
        """Test creating save point"""
        timestamp = datetime.now(timezone.utc)
        state_data = {"key": "value", "number": 42}
        
        save_point = SavePoint(
            id="test-save-point",
            timestamp=timestamp,
            stage="test-stage",
            operation="test-operation",
            state_data=state_data,
            file_path="/path/to/file",
            checksum="abc123"
        )
        
        assert save_point.id == "test-save-point"
        assert save_point.timestamp == timestamp
        assert save_point.stage == "test-stage"
        assert save_point.operation == "test-operation"
        assert save_point.state_data == state_data
        assert save_point.file_path == "/path/to/file"
        assert save_point.checksum == "abc123"
    
    def test_save_point_serialization(self):
        """Test save point serialization and deserialization"""
        timestamp = datetime.now(timezone.utc)
        state_data = {"key": "value"}
        
        original_save_point = SavePoint(
            id="test-save-point",
            timestamp=timestamp,
            stage="test-stage",
            operation="test-operation",
            state_data=state_data
        )
        
        # Serialize to dict
        save_point_dict = original_save_point.to_dict()
        
        # Deserialize from dict
        restored_save_point = SavePoint.from_dict(save_point_dict)
        
        assert restored_save_point.id == original_save_point.id
        assert restored_save_point.timestamp == original_save_point.timestamp
        assert restored_save_point.stage == original_save_point.stage
        assert restored_save_point.operation == original_save_point.operation
        assert restored_save_point.state_data == original_save_point.state_data


if __name__ == "__main__":
    pytest.main([__file__])