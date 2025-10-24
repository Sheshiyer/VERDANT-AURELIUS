"""
Verdant Aurelius Error Processing System
Comprehensive error handling with graceful degradation and recovery flows.
"""

import traceback
import logging
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Any, Union, Callable, Type
from dataclasses import dataclass, field, asdict
from enum import Enum
import asyncio
from contextlib import contextmanager
import pickle
import hashlib


class ErrorCategory(Enum):
    """Error categories for classification"""
    VALIDATION = "validation"
    CONFIGURATION = "configuration"
    SYSTEM = "system"
    NETWORK = "network"
    PERMISSION = "permission"
    RESOURCE = "resource"
    USER_INPUT = "user_input"
    INTEGRATION = "integration"
    PIPELINE = "pipeline"
    UNKNOWN = "unknown"


class ErrorSeverity(Enum):
    """Error severity levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RecoveryStrategy(Enum):
    """Available recovery strategies"""
    RETRY = "retry"
    FALLBACK = "fallback"
    SKIP = "skip"
    MANUAL = "manual"
    RESTART = "restart"
    IGNORE = "ignore"


@dataclass
class ErrorContext:
    """Context information for errors"""
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    brand_id: Optional[str] = None
    stage: Optional[str] = None
    operation: Optional[str] = None
    file_path: Optional[str] = None
    input_data: Optional[Dict[str, Any]] = None
    system_info: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {k: v for k, v in asdict(self).items() if v is not None}


@dataclass
class RecoveryAction:
    """Recovery action definition"""
    strategy: RecoveryStrategy
    description: str
    auto_executable: bool = False
    requires_user_input: bool = False
    estimated_time_seconds: int = 0
    success_probability: float = 0.0
    side_effects: List[str] = field(default_factory=list)
    parameters: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class SavePoint:
    """Save point for recovery"""
    id: str
    timestamp: datetime
    stage: str
    operation: str
    state_data: Dict[str, Any]
    file_path: Optional[str] = None
    checksum: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "stage": self.stage,
            "operation": self.operation,
            "state_data": self.state_data,
            "file_path": self.file_path,
            "checksum": self.checksum
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SavePoint':
        return cls(
            id=data["id"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            stage=data["stage"],
            operation=data["operation"],
            state_data=data["state_data"],
            file_path=data.get("file_path"),
            checksum=data.get("checksum")
        )


@dataclass
class ProcessedError:
    """Processed error with recovery information"""
    id: str
    timestamp: datetime
    category: ErrorCategory
    severity: ErrorSeverity
    message: str
    details: str
    context: ErrorContext
    stack_trace: Optional[str] = None
    recovery_actions: List[RecoveryAction] = field(default_factory=list)
    partial_results: Optional[Dict[str, Any]] = None
    suggested_next_steps: List[str] = field(default_factory=list)
    related_errors: List[str] = field(default_factory=list)
    user_friendly_message: Optional[str] = None
    documentation_links: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "timestamp": self.timestamp.isoformat(),
            "category": self.category.value,
            "severity": self.severity.value,
            "message": self.message,
            "details": self.details,
            "context": self.context.to_dict(),
            "stack_trace": self.stack_trace,
            "recovery_actions": [action.to_dict() for action in self.recovery_actions],
            "partial_results": self.partial_results,
            "suggested_next_steps": self.suggested_next_steps,
            "related_errors": self.related_errors,
            "user_friendly_message": self.user_friendly_message,
            "documentation_links": self.documentation_links
        }
    
    def get_user_message(self) -> str:
        """Get user-friendly error message"""
        if self.user_friendly_message:
            return self.user_friendly_message
        
        # Generate user-friendly message based on category
        category_messages = {
            ErrorCategory.VALIDATION: "There's an issue with the data you provided. Please check the highlighted fields and try again.",
            ErrorCategory.CONFIGURATION: "There's a configuration problem. Please check your settings and try again.",
            ErrorCategory.SYSTEM: "We're experiencing a technical issue. Please try again in a moment.",
            ErrorCategory.NETWORK: "There's a connection problem. Please check your internet connection and try again.",
            ErrorCategory.PERMISSION: "You don't have permission to perform this action. Please contact support if you believe this is an error.",
            ErrorCategory.RESOURCE: "We're temporarily unable to process your request due to high demand. Please try again shortly.",
            ErrorCategory.USER_INPUT: "Please check your input and try again.",
            ErrorCategory.INTEGRATION: "There's an issue with an external service. Please try again later.",
            ErrorCategory.PIPELINE: "There's an issue with the processing pipeline. Please try again or contact support."
        }
        
        return category_messages.get(self.category, "An unexpected error occurred. Please try again or contact support.")


class ErrorClassifier:
    """Classifies errors into categories and determines severity"""
    
    def __init__(self):
        self.classification_rules = self._build_classification_rules()
    
    def classify_error(self, error: Exception, context: ErrorContext) -> tuple[ErrorCategory, ErrorSeverity]:
        """Classify error and determine severity"""
        error_type = type(error).__name__
        error_message = str(error).lower()
        
        # Check classification rules
        for rule in self.classification_rules:
            if self._matches_rule(error, error_message, context, rule):
                return rule["category"], rule["severity"]
        
        # Default classification
        return ErrorCategory.UNKNOWN, ErrorSeverity.MEDIUM
    
    def _build_classification_rules(self) -> List[Dict[str, Any]]:
        """Build error classification rules"""
        return [
            # Validation errors
            {
                "patterns": ["validation", "invalid", "required", "missing", "format"],
                "error_types": ["ValueError", "ValidationError", "JSONValidationError"],
                "category": ErrorCategory.VALIDATION,
                "severity": ErrorSeverity.LOW
            },
            # Configuration errors
            {
                "patterns": ["config", "setting", "yaml", "json", "schema"],
                "error_types": ["YAMLError", "JSONDecodeError", "ConfigError"],
                "category": ErrorCategory.CONFIGURATION,
                "severity": ErrorSeverity.MEDIUM
            },
            # System errors
            {
                "patterns": ["system", "internal", "unexpected"],
                "error_types": ["SystemError", "RuntimeError", "OSError"],
                "category": ErrorCategory.SYSTEM,
                "severity": ErrorSeverity.HIGH
            },
            # Network errors
            {
                "patterns": ["network", "connection", "timeout", "unreachable"],
                "error_types": ["ConnectionError", "TimeoutError", "URLError"],
                "category": ErrorCategory.NETWORK,
                "severity": ErrorSeverity.MEDIUM
            },
            # Permission errors
            {
                "patterns": ["permission", "access", "denied", "forbidden"],
                "error_types": ["PermissionError", "OSError"],
                "category": ErrorCategory.PERMISSION,
                "severity": ErrorSeverity.HIGH
            },
            # Resource errors
            {
                "patterns": ["memory", "disk", "space", "limit", "quota"],
                "error_types": ["MemoryError", "OSError"],
                "category": ErrorCategory.RESOURCE,
                "severity": ErrorSeverity.HIGH
            },
            # User input errors
            {
                "patterns": ["input", "parameter", "argument"],
                "error_types": ["TypeError", "ValueError"],
                "category": ErrorCategory.USER_INPUT,
                "severity": ErrorSeverity.LOW
            }
        ]
    
    def _matches_rule(self, error: Exception, error_message: str, context: ErrorContext, rule: Dict[str, Any]) -> bool:
        """Check if error matches classification rule"""
        # Check error type
        if "error_types" in rule and type(error).__name__ in rule["error_types"]:
            return True
        
        # Check message patterns
        if "patterns" in rule:
            for pattern in rule["patterns"]:
                if pattern in error_message:
                    return True
        
        return False


class RecoveryEngine:
    """Generates and executes recovery strategies"""
    
    def __init__(self):
        self.recovery_strategies = self._build_recovery_strategies()
    
    def generate_recovery_actions(self, error: ProcessedError) -> List[RecoveryAction]:
        """Generate recovery actions for an error"""
        actions = []
        
        # Get strategies for this error category
        strategies = self.recovery_strategies.get(error.category, [])
        
        for strategy_config in strategies:
            action = RecoveryAction(
                strategy=strategy_config["strategy"],
                description=strategy_config["description"],
                auto_executable=strategy_config.get("auto_executable", False),
                requires_user_input=strategy_config.get("requires_user_input", False),
                estimated_time_seconds=strategy_config.get("estimated_time_seconds", 0),
                success_probability=strategy_config.get("success_probability", 0.5),
                side_effects=strategy_config.get("side_effects", []),
                parameters=strategy_config.get("parameters", {})
            )
            actions.append(action)
        
        # Sort by success probability (highest first)
        actions.sort(key=lambda x: x.success_probability, reverse=True)
        
        return actions
    
    async def execute_recovery_action(self, action: RecoveryAction, context: ErrorContext) -> Dict[str, Any]:
        """Execute a recovery action"""
        try:
            if action.strategy == RecoveryStrategy.RETRY:
                return await self._execute_retry(action, context)
            elif action.strategy == RecoveryStrategy.FALLBACK:
                return await self._execute_fallback(action, context)
            elif action.strategy == RecoveryStrategy.SKIP:
                return await self._execute_skip(action, context)
            elif action.strategy == RecoveryStrategy.RESTART:
                return await self._execute_restart(action, context)
            else:
                return {"success": False, "message": "Recovery strategy not implemented"}
        
        except Exception as e:
            return {
                "success": False,
                "message": f"Recovery action failed: {str(e)}",
                "error": str(e)
            }
    
    def _build_recovery_strategies(self) -> Dict[ErrorCategory, List[Dict[str, Any]]]:
        """Build recovery strategies for each error category"""
        return {
            ErrorCategory.VALIDATION: [
                {
                    "strategy": RecoveryStrategy.MANUAL,
                    "description": "Review and correct the validation errors",
                    "requires_user_input": True,
                    "success_probability": 0.9
                },
                {
                    "strategy": RecoveryStrategy.FALLBACK,
                    "description": "Use default values for invalid fields",
                    "auto_executable": True,
                    "success_probability": 0.7
                }
            ],
            ErrorCategory.CONFIGURATION: [
                {
                    "strategy": RecoveryStrategy.FALLBACK,
                    "description": "Use default configuration",
                    "auto_executable": True,
                    "success_probability": 0.8
                },
                {
                    "strategy": RecoveryStrategy.MANUAL,
                    "description": "Fix configuration manually",
                    "requires_user_input": True,
                    "success_probability": 0.9
                }
            ],
            ErrorCategory.SYSTEM: [
                {
                    "strategy": RecoveryStrategy.RETRY,
                    "description": "Retry the operation",
                    "auto_executable": True,
                    "estimated_time_seconds": 5,
                    "success_probability": 0.6
                },
                {
                    "strategy": RecoveryStrategy.RESTART,
                    "description": "Restart the process",
                    "auto_executable": True,
                    "estimated_time_seconds": 30,
                    "success_probability": 0.8
                }
            ],
            ErrorCategory.NETWORK: [
                {
                    "strategy": RecoveryStrategy.RETRY,
                    "description": "Retry with exponential backoff",
                    "auto_executable": True,
                    "estimated_time_seconds": 10,
                    "success_probability": 0.7
                },
                {
                    "strategy": RecoveryStrategy.FALLBACK,
                    "description": "Use cached data if available",
                    "auto_executable": True,
                    "success_probability": 0.5
                }
            ],
            ErrorCategory.PERMISSION: [
                {
                    "strategy": RecoveryStrategy.MANUAL,
                    "description": "Contact administrator for permissions",
                    "requires_user_input": True,
                    "success_probability": 0.8
                }
            ],
            ErrorCategory.RESOURCE: [
                {
                    "strategy": RecoveryStrategy.RETRY,
                    "description": "Retry after waiting for resources",
                    "auto_executable": True,
                    "estimated_time_seconds": 60,
                    "success_probability": 0.6
                },
                {
                    "strategy": RecoveryStrategy.FALLBACK,
                    "description": "Use reduced functionality mode",
                    "auto_executable": True,
                    "success_probability": 0.7
                }
            ],
            ErrorCategory.USER_INPUT: [
                {
                    "strategy": RecoveryStrategy.MANUAL,
                    "description": "Correct the input and try again",
                    "requires_user_input": True,
                    "success_probability": 0.9
                }
            ]
        }
    
    async def _execute_retry(self, action: RecoveryAction, context: ErrorContext) -> Dict[str, Any]:
        """Execute retry strategy"""
        max_retries = action.parameters.get("max_retries", 3)
        delay = action.parameters.get("delay", 1)
        
        for attempt in range(max_retries):
            await asyncio.sleep(delay * (2 ** attempt))  # Exponential backoff
            
            # Here you would retry the original operation
            # This is a placeholder - actual implementation would depend on the operation
            
        return {"success": True, "message": f"Retried {max_retries} times"}
    
    async def _execute_fallback(self, action: RecoveryAction, context: ErrorContext) -> Dict[str, Any]:
        """Execute fallback strategy"""
        fallback_data = action.parameters.get("fallback_data", {})
        
        return {
            "success": True,
            "message": "Using fallback data",
            "fallback_data": fallback_data
        }
    
    async def _execute_skip(self, action: RecoveryAction, context: ErrorContext) -> Dict[str, Any]:
        """Execute skip strategy"""
        return {
            "success": True,
            "message": "Skipped problematic operation",
            "skipped": True
        }
    
    async def _execute_restart(self, action: RecoveryAction, context: ErrorContext) -> Dict[str, Any]:
        """Execute restart strategy"""
        return {
            "success": True,
            "message": "Process restart initiated",
            "restart_required": True
        }


class SavePointManager:
    """Manages save points for recovery"""
    
    def __init__(self, save_directory: Union[str, Path]):
        self.save_directory = Path(save_directory)
        self.save_directory.mkdir(parents=True, exist_ok=True)
    
    def create_save_point(self, stage: str, operation: str, state_data: Dict[str, Any], 
                         context: Optional[ErrorContext] = None) -> SavePoint:
        """Create a save point"""
        save_point_id = str(uuid.uuid4())
        timestamp = datetime.now(timezone.utc)
        
        # Calculate checksum for integrity
        checksum = self._calculate_checksum(state_data)
        
        save_point = SavePoint(
            id=save_point_id,
            timestamp=timestamp,
            stage=stage,
            operation=operation,
            state_data=state_data,
            checksum=checksum
        )
        
        # Save to disk
        self._save_to_disk(save_point)
        
        return save_point
    
    def restore_save_point(self, save_point_id: str) -> Optional[SavePoint]:
        """Restore a save point"""
        try:
            save_point = self._load_from_disk(save_point_id)
            
            if save_point and self._verify_integrity(save_point):
                return save_point
            
        except Exception as e:
            logging.error(f"Error restoring save point {save_point_id}: {e}")
        
        return None
    
    def list_save_points(self, stage: Optional[str] = None) -> List[SavePoint]:
        """List available save points"""
        save_points = []
        
        for file_path in self.save_directory.glob("*.json"):
            try:
                save_point = self._load_from_disk(file_path.stem)
                if save_point and (not stage or save_point.stage == stage):
                    save_points.append(save_point)
            except Exception:
                continue
        
        # Sort by timestamp (newest first)
        save_points.sort(key=lambda x: x.timestamp, reverse=True)
        
        return save_points
    
    def cleanup_old_save_points(self, max_age_days: int = 30, max_count: int = 100):
        """Clean up old save points"""
        save_points = self.list_save_points()
        
        # Remove old save points
        cutoff_date = datetime.now(timezone.utc) - timedelta(days=max_age_days)
        
        for save_point in save_points:
            if save_point.timestamp < cutoff_date or len(save_points) > max_count:
                self._delete_save_point(save_point.id)
                save_points.remove(save_point)
    
    def _calculate_checksum(self, data: Dict[str, Any]) -> str:
        """Calculate checksum for data integrity"""
        data_str = json.dumps(data, sort_keys=True)
        return hashlib.sha256(data_str.encode()).hexdigest()
    
    def _save_to_disk(self, save_point: SavePoint):
        """Save save point to disk"""
        file_path = self.save_directory / f"{save_point.id}.json"
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(save_point.to_dict(), f, indent=2)
    
    def _load_from_disk(self, save_point_id: str) -> Optional[SavePoint]:
        """Load save point from disk"""
        file_path = self.save_directory / f"{save_point_id}.json"
        
        if not file_path.exists():
            return None
        
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        return SavePoint.from_dict(data)
    
    def _verify_integrity(self, save_point: SavePoint) -> bool:
        """Verify save point integrity"""
        if not save_point.checksum:
            return True  # No checksum to verify
        
        calculated_checksum = self._calculate_checksum(save_point.state_data)
        return calculated_checksum == save_point.checksum
    
    def _delete_save_point(self, save_point_id: str):
        """Delete save point from disk"""
        file_path = self.save_directory / f"{save_point_id}.json"
        if file_path.exists():
            file_path.unlink()


class GracefulDegradation:
    """Handles graceful degradation of functionality"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.degraded_features: Dict[str, str] = {}
        self.fallback_handlers: Dict[str, Callable] = {}
        self.feature_health: Dict[str, float] = {}
    
    def register_fallback(self, feature: str, handler: Callable):
        """Register a fallback handler for a feature"""
        self.fallback_handlers[feature] = handler
        self.logger.info(f"Registered fallback for feature: {feature}")
    
    def degrade_feature(self, feature: str, reason: str, health_score: float = 0.0):
        """Mark a feature as degraded"""
        self.degraded_features[feature] = reason
        self.feature_health[feature] = health_score
        self.logger.warning(f"Feature degraded: {feature} - {reason} (health: {health_score})")
    
    def is_degraded(self, feature: str) -> bool:
        """Check if a feature is degraded"""
        return feature in self.degraded_features
    
    def get_fallback(self, feature: str) -> Optional[Callable]:
        """Get fallback handler for feature"""
        return self.fallback_handlers.get(feature)
    
    def restore_feature(self, feature: str):
        """Restore a degraded feature"""
        if feature in self.degraded_features:
            del self.degraded_features[feature]
            self.feature_health[feature] = 1.0
            self.logger.info(f"Feature restored: {feature}")
    
    def get_status(self) -> Dict[str, Any]:
        """Get degradation status"""
        return {
            "degraded_features": self.degraded_features.copy(),
            "available_fallbacks": list(self.fallback_handlers.keys()),
            "total_degraded": len(self.degraded_features),
            "feature_health": self.feature_health.copy(),
            "overall_health": sum(self.feature_health.values()) / len(self.feature_health) if self.feature_health else 1.0
        }
    
    @contextmanager
    def graceful_execution(self, feature: str, fallback_result: Any = None):
        """Execute with graceful degradation"""
        try:
            if self.is_degraded(feature):
                fallback = self.get_fallback(feature)
                if fallback:
                    yield fallback
                else:
                    yield lambda *args, **kwargs: fallback_result
            else:
                yield None
        except Exception as e:
            self.degrade_feature(feature, str(e))
            fallback = self.get_fallback(feature)
            if fallback:
                yield fallback
            else:
                yield lambda *args, **kwargs: fallback_result


class ErrorProcessor:
    """Main error processing system with recovery capabilities"""
    
    def __init__(self, save_directory: Union[str, Path] = "./save_points"):
        self.classifier = ErrorClassifier()
        self.recovery_engine = RecoveryEngine()
        self.save_point_manager = SavePointManager(save_directory)
        self.graceful_degradation = GracefulDegradation()
        self.logger = self._setup_logger()
        self.error_history: List[ProcessedError] = []
        self.auto_recovery_enabled = True
        self.max_recovery_attempts = 3
    
    def process_error(self, error: Exception, context: Optional[ErrorContext] = None) -> ProcessedError:
        """Process an error and generate recovery information"""
        if context is None:
            context = ErrorContext()
        
        # Classify error
        category, severity = self.classifier.classify_error(error, context)
        
        # Create processed error
        processed_error = ProcessedError(
            id=str(uuid.uuid4()),
            timestamp=datetime.now(timezone.utc),
            category=category,
            severity=severity,
            message=str(error),
            details=self._extract_error_details(error),
            context=context,
            stack_trace=traceback.format_exc()
        )
        
        # Generate recovery actions
        processed_error.recovery_actions = self.recovery_engine.generate_recovery_actions(processed_error)
        
        # Generate user-friendly information
        processed_error.user_friendly_message = self._generate_user_message(processed_error)
        processed_error.suggested_next_steps = self._generate_next_steps(processed_error)
        processed_error.documentation_links = self._get_documentation_links(processed_error)
        
        # Log error
        self._log_error(processed_error)
        
        # Store in history
        self.error_history.append(processed_error)
        
        return processed_error
    
    @contextmanager
    def error_boundary(self, context: Optional[ErrorContext] = None, 
                      create_save_point: bool = False, 
                      stage: Optional[str] = None,
                      operation: Optional[str] = None,
                      state_data: Optional[Dict[str, Any]] = None):
        """Context manager for error handling with optional save points"""
        save_point = None
        
        try:
            # Create save point if requested
            if create_save_point and stage and operation and state_data:
                save_point = self.save_point_manager.create_save_point(stage, operation, state_data, context)
            
            yield save_point
            
        except Exception as e:
            processed_error = self.process_error(e, context)
            
            # Add save point info to error if available
            if save_point:
                processed_error.context.system_info = processed_error.context.system_info or {}
                processed_error.context.system_info["save_point_id"] = save_point.id
            
            raise ProcessedErrorException(processed_error) from e
    
    def get_partial_results(self, error_id: str) -> Optional[Dict[str, Any]]:
        """Get partial results for an error"""
        for error in self.error_history:
            if error.id == error_id:
                return error.partial_results
        return None
    
    def export_error_report(self, output_path: Union[str, Path]) -> bool:
        """Export error report for troubleshooting"""
        try:
            report = {
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "total_errors": len(self.error_history),
                "errors_by_category": self._get_error_statistics(),
                "recent_errors": [error.to_dict() for error in self.error_history[-10:]],
                "save_points": [sp.to_dict() for sp in self.save_point_manager.list_save_points()[:5]]
            }
            
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(report, f, indent=2)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error exporting report: {e}")
            return False
    
    def import_error_context(self, import_path: Union[str, Path]) -> bool:
        """Import error context for troubleshooting"""
        try:
            with open(import_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # Import error history
            if "errors" in data:
                for error_data in data["errors"]:
                    # Reconstruct ProcessedError objects
                    # This is a simplified version - full implementation would be more complex
                    pass
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error importing context: {e}")
            return False
    
    def _extract_error_details(self, error: Exception) -> str:
        """Extract detailed error information"""
        details = []
        
        # Basic error info
        details.append(f"Error Type: {type(error).__name__}")
        details.append(f"Error Message: {str(error)}")
        
        # Additional attributes
        if hasattr(error, 'errno'):
            details.append(f"Error Code: {error.errno}")
        
        if hasattr(error, 'filename'):
            details.append(f"File: {error.filename}")
        
        if hasattr(error, 'lineno'):
            details.append(f"Line: {error.lineno}")
        
        return "\n".join(details)
    
    def _generate_user_message(self, error: ProcessedError) -> str:
        """Generate user-friendly error message"""
        return error.get_user_message()
    
    def _generate_next_steps(self, error: ProcessedError) -> List[str]:
        """Generate suggested next steps"""
        steps = []
        
        if error.recovery_actions:
            # Add steps based on recovery actions
            for action in error.recovery_actions[:3]:  # Top 3 actions
                if action.requires_user_input:
                    steps.append(f"Manual action required: {action.description}")
                else:
                    steps.append(f"Try: {action.description}")
        
        # Add general steps based on category
        category_steps = {
            ErrorCategory.VALIDATION: [
                "Check the highlighted fields for errors",
                "Ensure all required fields are filled",
                "Verify data formats match requirements"
            ],
            ErrorCategory.CONFIGURATION: [
                "Check configuration files for syntax errors",
                "Verify all required settings are present",
                "Try resetting to default configuration"
            ],
            ErrorCategory.SYSTEM: [
                "Try the operation again",
                "Check system resources (memory, disk space)",
                "Contact support if the problem persists"
            ]
        }
        
        steps.extend(category_steps.get(error.category, ["Contact support for assistance"]))
        
        return steps[:5]  # Limit to 5 steps
    
    def _get_documentation_links(self, error: ProcessedError) -> List[str]:
        """Get relevant documentation links"""
        # This would be populated with actual documentation URLs
        base_docs = "https://docs.verdant-aurelius.com"
        
        links = []
        
        category_docs = {
            ErrorCategory.VALIDATION: f"{base_docs}/validation-guide",
            ErrorCategory.CONFIGURATION: f"{base_docs}/configuration",
            ErrorCategory.SYSTEM: f"{base_docs}/troubleshooting",
            ErrorCategory.PIPELINE: f"{base_docs}/pipeline-guide"
        }
        
        if error.category in category_docs:
            links.append(category_docs[error.category])
        
        # Add general troubleshooting guide
        links.append(f"{base_docs}/troubleshooting")
        
        return links
    
    def _get_error_statistics(self) -> Dict[str, int]:
        """Get error statistics by category"""
        stats = {}
        
        for error in self.error_history:
            category = error.category.value
            stats[category] = stats.get(category, 0) + 1
        
        return stats
    
    def _setup_logger(self) -> logging.Logger:
        """Setup error logging"""
        logger = logging.getLogger("verdant_aurelius.errors")
        logger.setLevel(logging.INFO)
        
        # Create file handler
        handler = logging.FileHandler("errors.log")
        handler.setLevel(logging.INFO)
        
        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        
        logger.addHandler(handler)
        
        return logger
    
    def _log_error(self, error: ProcessedError):
        """Log processed error"""
        self.logger.error(
            f"Error {error.id}: {error.category.value} - {error.message}",
            extra={
                "error_id": error.id,
                "category": error.category.value,
                "severity": error.severity.value,
                "context": error.context.to_dict()
            }
        )


class ProcessedErrorException(Exception):
    """Exception that wraps a ProcessedError"""
    
    def __init__(self, processed_error: ProcessedError):
        self.processed_error = processed_error
        super().__init__(processed_error.message)


# Utility functions for graceful degradation
def with_fallback(primary_func: Callable, fallback_func: Callable, 
                 fallback_condition: Callable[[Exception], bool] = None):
    """Decorator for graceful degradation with fallback"""
    def wrapper(*args, **kwargs):
        try:
            return primary_func(*args, **kwargs)
        except Exception as e:
            if fallback_condition is None or fallback_condition(e):
                return fallback_func(*args, **kwargs)
            else:
                raise
    return wrapper


def partial_success(func: Callable, error_processor: ErrorProcessor):
    """Decorator to handle partial success scenarios"""
    def wrapper(*args, **kwargs):
        results = []
        errors = []
        
        # This is a simplified example - actual implementation would depend on the function
        try:
            return func(*args, **kwargs)
        except Exception as e:
            processed_error = error_processor.process_error(e)
            # Return partial results if available
            if processed_error.partial_results:
                return processed_error.partial_results
            else:
                raise ProcessedErrorException(processed_error)
    
    return wrapper