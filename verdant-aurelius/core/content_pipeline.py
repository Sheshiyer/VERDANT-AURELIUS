"""
ContentPipeline - The Heart of Verdant Aurelius
==============================================

The ContentPipeline class orchestrates the complete execution flow of the Seven Transmutations,
integrating all four pillars of Sophrosyne Alchemy and managing the end-to-end content
manufacturing process.

Architecture:
    1. Variable Validation (VariableValidator)
    2. Context Retrieval & Merging
    3. Prompt Orchestration (PromptOrchestrator)  
    4. Guardrail Validation (GuardrailerValidator)
    5. User Feedback Collection
    6. Markdown Transformation (MarkdownTransformer)
    7. Git Synchronization

The Seven Transmutations:
    00-foundation → 01-market-understanding → 02-product-detailing → 
    03-compelling-copy → 04-email-strategy → 05-campaign-messaging → 06-continual-interest
"""

import asyncio
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any, Union, Tuple
from dataclasses import dataclass, field
from enum import Enum

from pydantic import BaseModel, Field, validator
import yaml

from .variable_validator import VariableValidator, ValidationResult
from .prompt_orchestrator import PromptOrchestrator, OrchestrationResult
from .guardrail_validator import GuardrailerValidator, GuardrailValidationResult
from .markdown_transformer import MarkdownTransformer, TransformationResult


class PipelineStage(str, Enum):
    """The Seven Transmutations of Content Manufacturing"""
    FOUNDATION = "00"
    MARKET_UNDERSTANDING = "01"
    PRODUCT_DETAILING = "02"
    COMPELLING_COPY = "03"
    EMAIL_STRATEGY = "04"
    CAMPAIGN_MESSAGING = "05"
    CONTINUAL_INTEREST = "06"


class ExecutionStatus(str, Enum):
    """Pipeline execution status"""
    PENDING = "pending"
    VALIDATING = "validating"
    EXECUTING = "executing"
    REVIEWING = "reviewing"
    TRANSFORMING = "transforming"
    COMMITTING = "committing"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class FeedbackAction(str, Enum):
    """User feedback actions"""
    APPROVE = "approve"
    REVISE = "revise"
    REJECT = "reject"
    SKIP = "skip"


@dataclass
class StageContext:
    """Context data for a pipeline stage"""
    stage: PipelineStage
    user_variables: Dict[str, Any]
    inherited_context: Dict[str, Any] = field(default_factory=dict)
    previous_outputs: Dict[str, Any] = field(default_factory=dict)
    execution_metadata: Dict[str, Any] = field(default_factory=dict)


class StageResult(BaseModel):
    """Result of executing a pipeline stage"""
    stage: PipelineStage
    status: ExecutionStatus
    raw_output: Optional[Dict[str, Any]] = None
    validated_output: Optional[Dict[str, Any]] = None
    markdown_content: Optional[str] = None
    validation_result: Optional[GuardrailValidationResult] = None
    transformation_result: Optional[TransformationResult] = None
    user_feedback: Optional[str] = None
    feedback_action: Optional[FeedbackAction] = None
    execution_time: Optional[float] = None
    error_message: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.now)


class PipelineConfig(BaseModel):
    """Configuration for the content pipeline"""
    project_name: str
    output_directory: Path
    git_enabled: bool = True
    auto_commit: bool = False
    require_approval: bool = True
    max_retries: int = 3
    timeout_seconds: int = 300
    parallel_validation: bool = True
    
    class Config:
        arbitrary_types_allowed = True


class ContentPipeline:
    """
    The Heart of Verdant Aurelius - Content Manufacturing Pipeline
    
    Orchestrates the complete execution flow of the Seven Transmutations,
    managing validation, execution, feedback, transformation, and Git synchronization.
    """
    
    def __init__(
        self,
        config: PipelineConfig,
        config_dir: Optional[Path] = None,
        logger: Optional[logging.Logger] = None
    ):
        self.config = config
        self.config_dir = config_dir or Path(__file__).parent.parent / "config"
        self.logger = logger or self._setup_logger()
        
        # Initialize the Four Pillars of Sophrosyne Alchemy
        self.variable_validator = VariableValidator(self.config_dir / "variable-mapping.yaml")
        self.prompt_orchestrator = PromptOrchestrator(self.config_dir / "agent-execution-manifest.yaml")
        self.guardrail_validator = GuardrailerValidator(self.config_dir / "guardrails.yaml")
        self.markdown_transformer = MarkdownTransformer(self.config_dir / "gramax-constraints.yaml")
        
        # Pipeline state
        self.current_stage: Optional[PipelineStage] = None
        self.stage_results: Dict[PipelineStage, StageResult] = {}
        self.global_context: Dict[str, Any] = {}
        self.execution_history: List[Dict[str, Any]] = []
        
        # Output management
        self.output_dir = Path(config.output_directory)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.logger.info(f"ContentPipeline initialized for project: {config.project_name}")
    
    def _setup_logger(self) -> logging.Logger:
        """Setup logging for the pipeline"""
        logger = logging.getLogger(f"verdant_aurelius.pipeline.{self.config.project_name}")
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
    async def initialize_pipeline(self, user_variables: Dict[str, Any]) -> bool:
        """
        Initialize the pipeline with user variables and validate foundation requirements
        
        Args:
            user_variables: Initial variables provided by the user
            
        Returns:
            bool: True if initialization successful, False otherwise
        """
        try:
            self.logger.info("Initializing Verdant Aurelius Content Manufacturing Pipeline")
            
            # Validate foundation variables
            foundation_validation = await self.variable_validator.validate_stage_async(
                PipelineStage.FOUNDATION, user_variables
            )
            
            if not foundation_validation.is_valid:
                self.logger.error(f"Foundation validation failed: {foundation_validation.errors}")
                return False
            
            # Set global context
            self.global_context = {
                "project_name": self.config.project_name,
                "initialized_at": datetime.now().isoformat(),
                "user_variables": user_variables,
                "pipeline_version": "1.0.0"
            }
            
            self.logger.info("Pipeline initialization completed successfully")
            return True
            
        except Exception as e:
            self.logger.error(f"Pipeline initialization failed: {str(e)}")
            return False
    
    async def execute_stage(
        self,
        stage: PipelineStage,
        user_variables: Dict[str, Any],
        skip_validation: bool = False,
        skip_feedback: bool = False
    ) -> StageResult:
        """
        Execute a single stage of the Seven Transmutations
        
        Args:
            stage: The transmutation stage to execute
            user_variables: User-provided variables for this stage
            skip_validation: Skip guardrail validation (for testing)
            skip_feedback: Skip user feedback collection (for automation)
            
        Returns:
            StageResult: Complete result of stage execution
        """
        start_time = datetime.now()
        self.current_stage = stage
        
        result = StageResult(
            stage=stage,
            status=ExecutionStatus.PENDING,
            created_at=start_time
        )
        
        try:
            self.logger.info(f"Starting execution of {stage.value} - {stage.name}")
            
            # Step 1: Variable Validation
            result.status = ExecutionStatus.VALIDATING
            context = await self._prepare_stage_context(stage, user_variables)
            
            validation_result = await self.variable_validator.validate_stage_async(
                stage, context.user_variables
            )
            
            if not validation_result.is_valid:
                result.status = ExecutionStatus.FAILED
                result.error_message = f"Variable validation failed: {validation_result.errors}"
                return result
            
            # Step 2: Prompt Orchestration
            result.status = ExecutionStatus.EXECUTING
            orchestration_result = await self.prompt_orchestrator.execute_transmutation(
                stage, context.user_variables, context.inherited_context
            )
            
            if not orchestration_result.success:
                result.status = ExecutionStatus.FAILED
                result.error_message = f"Orchestration failed: {orchestration_result.error_message}"
                return result
            
            result.raw_output = orchestration_result.final_output
            
            # Step 3: Guardrail Validation
            if not skip_validation:
                guardrail_result = await self.guardrail_validator.validate_output_async(
                    stage, orchestration_result.final_output
                )
                result.validation_result = guardrail_result
                
                # Check for hard violations
                critical_violations = [
                    v for v in guardrail_result.violations 
                    if v.severity.value in ["critical", "hard"]
                ]
                
                if critical_violations and self.config.require_approval:
                    result.status = ExecutionStatus.REVIEWING
                    self.logger.warning(f"Critical violations found in {stage.value}: {len(critical_violations)}")
                    
                    if not skip_feedback:
                        feedback_action = await self._collect_user_feedback(result, critical_violations)
                        result.feedback_action = feedback_action
                        
                        if feedback_action == FeedbackAction.REJECT:
                            result.status = ExecutionStatus.FAILED
                            result.error_message = "User rejected output due to critical violations"
                            return result
                        elif feedback_action == FeedbackAction.REVISE:
                            # Trigger regeneration with feedback
                            return await self._regenerate_stage(stage, context, result.user_feedback)
            
            result.validated_output = orchestration_result.final_output
            
            # Step 4: User Feedback (if required and not skipped)
            if self.config.require_approval and not skip_feedback:
                result.status = ExecutionStatus.REVIEWING
                feedback_action = await self._collect_user_feedback(result)
                result.feedback_action = feedback_action
                
                if feedback_action == FeedbackAction.REJECT:
                    result.status = ExecutionStatus.FAILED
                    result.error_message = "User rejected output"
                    return result
                elif feedback_action == FeedbackAction.REVISE:
                    return await self._regenerate_stage(stage, context, result.user_feedback)
                elif feedback_action == FeedbackAction.SKIP:
                    result.status = ExecutionStatus.SKIPPED
                    return result
            
            # Step 5: Markdown Transformation
            result.status = ExecutionStatus.TRANSFORMING
            transformation_result = await self.markdown_transformer.transform_to_markdown_async(
                orchestration_result.final_output, stage
            )
            
            result.transformation_result = transformation_result
            result.markdown_content = transformation_result.markdown_content
            
            # Step 6: Save Output
            await self._save_stage_output(stage, result)
            
            # Step 7: Git Commit (if enabled)
            if self.config.git_enabled:
                result.status = ExecutionStatus.COMMITTING
                await self._commit_stage_output(stage, result)
            
            result.status = ExecutionStatus.COMPLETED
            result.execution_time = (datetime.now() - start_time).total_seconds()
            
            # Update pipeline state
            self.stage_results[stage] = result
            self._update_execution_history(stage, result)
            
            self.logger.info(f"Stage {stage.value} completed successfully in {result.execution_time:.2f}s")
            return result
            
        except Exception as e:
            result.status = ExecutionStatus.FAILED
            result.error_message = str(e)
            result.execution_time = (datetime.now() - start_time).total_seconds()
            
            self.logger.error(f"Stage {stage.value} failed: {str(e)}")
            return result
    
    async def execute_full_pipeline(
        self,
        user_variables: Dict[str, Any],
        start_stage: PipelineStage = PipelineStage.FOUNDATION,
        end_stage: PipelineStage = PipelineStage.CONTINUAL_INTEREST,
        skip_on_failure: bool = False
    ) -> Dict[PipelineStage, StageResult]:
        """
        Execute the complete Seven Transmutations pipeline
        
        Args:
            user_variables: Initial user variables
            start_stage: Stage to start execution from
            end_stage: Stage to end execution at
            skip_on_failure: Continue pipeline even if a stage fails
            
        Returns:
            Dict[PipelineStage, StageResult]: Results for each executed stage
        """
        self.logger.info(f"Starting full pipeline execution from {start_stage.value} to {end_stage.value}")
        
        # Initialize if not already done
        if not self.global_context:
            success = await self.initialize_pipeline(user_variables)
            if not success:
                raise RuntimeError("Pipeline initialization failed")
        
        # Get ordered stages
        all_stages = list(PipelineStage)
        start_idx = all_stages.index(start_stage)
        end_idx = all_stages.index(end_stage)
        stages_to_execute = all_stages[start_idx:end_idx + 1]
        
        results = {}
        
        for stage in stages_to_execute:
            try:
                result = await self.execute_stage(stage, user_variables)
                results[stage] = result
                
                if result.status == ExecutionStatus.FAILED and not skip_on_failure:
                    self.logger.error(f"Pipeline stopped at {stage.value} due to failure")
                    break
                    
                # Update user_variables with outputs for next stage
                if result.validated_output:
                    user_variables.update(result.validated_output)
                    
            except Exception as e:
                self.logger.error(f"Unexpected error in stage {stage.value}: {str(e)}")
                if not skip_on_failure:
                    break
        
        self.logger.info(f"Pipeline execution completed. Executed {len(results)} stages.")
        return results
    
    async def _prepare_stage_context(
        self,
        stage: PipelineStage,
        user_variables: Dict[str, Any]
    ) -> StageContext:
        """Prepare context for stage execution"""
        
        # Get inherited context from previous stages
        inherited_context = {}
        previous_outputs = {}
        
        for prev_stage, result in self.stage_results.items():
            if result.status == ExecutionStatus.COMPLETED and result.validated_output:
                inherited_context.update(result.validated_output)
                previous_outputs[prev_stage.value] = result.validated_output
        
        # Add global context
        inherited_context.update(self.global_context)
        
        return StageContext(
            stage=stage,
            user_variables=user_variables,
            inherited_context=inherited_context,
            previous_outputs=previous_outputs,
            execution_metadata={
                "timestamp": datetime.now().isoformat(),
                "pipeline_version": "1.0.0"
            }
        )
    
    async def _collect_user_feedback(
        self,
        result: StageResult,
        violations: Optional[List] = None
    ) -> FeedbackAction:
        """
        Collect user feedback on stage output
        
        This is a placeholder implementation. In a real application,
        this would integrate with the IDE or web interface.
        """
        # TODO: Integrate with Nova CLI or IDE interface
        # For now, return APPROVE to continue pipeline
        
        if violations:
            self.logger.warning(f"Stage {result.stage.value} has {len(violations)} violations")
            for violation in violations[:3]:  # Show first 3 violations
                self.logger.warning(f"  - {violation.message}")
        
        # In a real implementation, this would prompt the user
        # For automated execution, we'll approve if no critical violations
        if violations:
            critical_count = len([v for v in violations if v.severity.value == "critical"])
            if critical_count > 0:
                return FeedbackAction.REJECT
        
        return FeedbackAction.APPROVE
    
    async def _regenerate_stage(
        self,
        stage: PipelineStage,
        context: StageContext,
        feedback: Optional[str] = None
    ) -> StageResult:
        """Regenerate stage output with user feedback"""
        
        self.logger.info(f"Regenerating stage {stage.value} with feedback")
        
        # Add feedback to context
        if feedback:
            context.user_variables["user_feedback"] = feedback
            context.execution_metadata["regeneration_reason"] = feedback
        
        # Re-execute with updated context
        return await self.execute_stage(stage, context.user_variables, skip_feedback=True)
    
    async def _save_stage_output(self, stage: PipelineStage, result: StageResult):
        """Save stage output to files"""
        
        stage_dir = self.output_dir / stage.value
        stage_dir.mkdir(parents=True, exist_ok=True)
        
        # Save JSON output
        if result.validated_output:
            json_file = stage_dir / f"{stage.value}_output.json"
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(result.validated_output, f, indent=2, ensure_ascii=False)
        
        # Save Markdown content
        if result.markdown_content:
            md_file = stage_dir / f"{stage.value}_content.md"
            with open(md_file, 'w', encoding='utf-8') as f:
                f.write(result.markdown_content)
        
        # Save stage result metadata
        result_file = stage_dir / f"{stage.value}_result.json"
        result_dict = result.dict()
        # Convert datetime to string for JSON serialization
        result_dict['created_at'] = result.created_at.isoformat()
        
        with open(result_file, 'w', encoding='utf-8') as f:
            json.dump(result_dict, f, indent=2, ensure_ascii=False, default=str)
        
        self.logger.info(f"Stage {stage.value} output saved to {stage_dir}")
    
    async def _commit_stage_output(self, stage: PipelineStage, result: StageResult):
        """Commit stage output to Git (placeholder)"""
        
        # TODO: Implement Git integration
        # This would use the GitSync class when implemented
        
        if self.config.auto_commit:
            commit_message = f"Add {stage.value} - {stage.name} output"
            if result.user_feedback:
                commit_message += f" (with feedback: {result.user_feedback[:50]}...)"
            
            self.logger.info(f"Auto-committing stage {stage.value}: {commit_message}")
            # git_sync.commit_stage(stage, result, commit_message)
    
    def _update_execution_history(self, stage: PipelineStage, result: StageResult):
        """Update execution history"""
        
        history_entry = {
            "stage": stage.value,
            "status": result.status.value,
            "timestamp": result.created_at.isoformat(),
            "execution_time": result.execution_time,
            "has_violations": bool(result.validation_result and result.validation_result.violations),
            "feedback_action": result.feedback_action.value if result.feedback_action else None
        }
        
        self.execution_history.append(history_entry)
    
    def get_pipeline_status(self) -> Dict[str, Any]:
        """Get current pipeline status and progress"""
        
        total_stages = len(PipelineStage)
        completed_stages = len([r for r in self.stage_results.values() if r.status == ExecutionStatus.COMPLETED])
        failed_stages = len([r for r in self.stage_results.values() if r.status == ExecutionStatus.FAILED])
        
        return {
            "project_name": self.config.project_name,
            "current_stage": self.current_stage.value if self.current_stage else None,
            "progress": {
                "total_stages": total_stages,
                "completed": completed_stages,
                "failed": failed_stages,
                "percentage": (completed_stages / total_stages) * 100
            },
            "stage_results": {
                stage.value: {
                    "status": result.status.value,
                    "execution_time": result.execution_time,
                    "has_violations": bool(result.validation_result and result.validation_result.violations)
                }
                for stage, result in self.stage_results.items()
            },
            "last_updated": datetime.now().isoformat()
        }
    
    def get_stage_output(self, stage: PipelineStage) -> Optional[Dict[str, Any]]:
        """Get validated output for a specific stage"""
        
        if stage in self.stage_results:
            return self.stage_results[stage].validated_output
        return None
    
    def reset_pipeline(self, keep_config: bool = True):
        """Reset pipeline state"""
        
        self.current_stage = None
        self.stage_results.clear()
        self.execution_history.clear()
        
        if not keep_config:
            self.global_context.clear()
        
        self.logger.info("Pipeline state reset")


# Utility functions for pipeline management

async def create_pipeline(
    project_name: str,
    output_directory: Union[str, Path],
    **config_kwargs
) -> ContentPipeline:
    """
    Factory function to create a configured ContentPipeline
    
    Args:
        project_name: Name of the project
        output_directory: Directory for pipeline outputs
        **config_kwargs: Additional configuration options
        
    Returns:
        ContentPipeline: Configured pipeline instance
    """
    
    config = PipelineConfig(
        project_name=project_name,
        output_directory=Path(output_directory),
        **config_kwargs
    )
    
    return ContentPipeline(config)


def load_pipeline_state(state_file: Path) -> Dict[str, Any]:
    """Load pipeline state from file"""
    
    with open(state_file, 'r', encoding='utf-8') as f:
        return json.load(f)


def save_pipeline_state(pipeline: ContentPipeline, state_file: Path):
    """Save pipeline state to file"""
    
    state = {
        "config": pipeline.config.dict(),
        "global_context": pipeline.global_context,
        "stage_results": {
            stage.value: result.dict()
            for stage, result in pipeline.stage_results.items()
        },
        "execution_history": pipeline.execution_history,
        "saved_at": datetime.now().isoformat()
    }
    
    with open(state_file, 'w', encoding='utf-8') as f:
        json.dump(state, f, indent=2, ensure_ascii=False, default=str)