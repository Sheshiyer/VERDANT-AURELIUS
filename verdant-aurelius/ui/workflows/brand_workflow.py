"""
Verdant Aurelius Brand Workflow
Linear step-by-step workflow for brand pipeline creation with progress indicators.
"""

import toga
from toga.style import Pack
from toga.style.pack import COLUMN, ROW, CENTER, LEFT, RIGHT
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, field
from enum import Enum
import asyncio
import json
from pathlib import Path

from ..components.ui_library import (
    ModernButton, ModernTextInput, ModernCard, StatusBadge, 
    ProgressIndicator, BreadcrumbNavigation, FormGroup, 
    FileUploadArea, LoadingSpinner, ButtonVariant, ButtonSize,
    StatusType, InputType, Validators, ValidationResult
)
from ..styles.design_system import design_system, ColorPalette, Typography, Spacing


class WorkflowStep(Enum):
    """Workflow step enumeration"""
    BRAND_SELECTION = "brand_selection"
    FOUNDATION_SETUP = "foundation_setup"
    DATA_SOURCES = "data_sources"
    MODEL_SELECTION = "model_selection"
    CONFIGURATION = "configuration"
    VALIDATION = "validation"
    EXECUTION = "execution"
    REVIEW = "review"


@dataclass
class BrandData:
    """Brand data structure"""
    name: str = ""
    description: str = ""
    target_audience: str = ""
    unique_value_prop: str = ""
    brand_voice: str = ""
    created_at: str = ""
    last_modified: str = ""
    completion_percentage: int = 0
    status: str = "incomplete"
    folder_path: str = ""
    config_files: List[str] = field(default_factory=list)
    asset_files: List[str] = field(default_factory=list)


@dataclass
class WorkflowState:
    """Workflow state management"""
    current_step: WorkflowStep = WorkflowStep.BRAND_SELECTION
    brand_data: BrandData = field(default_factory=BrandData)
    validation_errors: Dict[str, List[str]] = field(default_factory=dict)
    is_loading: bool = False
    can_proceed: bool = False
    save_points: Dict[str, Any] = field(default_factory=dict)


class BrandWorkflowManager:
    """Manages the brand creation workflow"""
    
    def __init__(self, app_instance):
        self.app = app_instance
        self.state = WorkflowState()
        self.steps = [
            "Brand Selection",
            "Foundation Setup", 
            "Data Sources",
            "Model Selection",
            "Configuration",
            "Validation",
            "Execution",
            "Review"
        ]
        self.current_view: Optional[toga.Widget] = None
        
        # Workflow callbacks
        self.on_step_complete: Optional[Callable] = None
        self.on_workflow_complete: Optional[Callable] = None
        self.on_error: Optional[Callable] = None
    
    def get_current_step_index(self) -> int:
        """Get current step index"""
        step_map = {
            WorkflowStep.BRAND_SELECTION: 0,
            WorkflowStep.FOUNDATION_SETUP: 1,
            WorkflowStep.DATA_SOURCES: 2,
            WorkflowStep.MODEL_SELECTION: 3,
            WorkflowStep.CONFIGURATION: 4,
            WorkflowStep.VALIDATION: 5,
            WorkflowStep.EXECUTION: 6,
            WorkflowStep.REVIEW: 7
        }
        return step_map.get(self.state.current_step, 0)
    
    def create_workflow_container(self) -> toga.Box:
        """Create main workflow container"""
        container = toga.Box(
            style=Pack(
                direction=COLUMN,
                background_color=ColorPalette.PRIMARY_DARK,
                padding=Spacing.LG
            )
        )
        
        # Header with progress
        header = self._create_workflow_header()
        container.add(header)
        
        # Main content area
        self.content_area = toga.Box(
            style=Pack(
                direction=COLUMN,
                flex=1,
                padding_top=Spacing.LG
            )
        )
        container.add(self.content_area)
        
        # Navigation footer
        footer = self._create_workflow_footer()
        container.add(footer)
        
        # Load initial step
        self._load_current_step()
        
        return container
    
    def _create_workflow_header(self) -> toga.Box:
        """Create workflow header with progress and breadcrumbs"""
        header = toga.Box(
            style=Pack(
                direction=COLUMN,
                padding_bottom=Spacing.LG
            )
        )
        
        # Title
        title = toga.Label(
            text="Brand Pipeline Creation",
            style=Typography.h1_style()
        )
        header.add(title)
        
        # Progress indicator
        self.progress_indicator = ProgressIndicator(
            steps=self.steps,
            current_step=self.get_current_step_index()
        )
        header.add(self.progress_indicator)
        
        # Breadcrumb navigation
        breadcrumb_items = self._get_breadcrumb_items()
        self.breadcrumbs = BreadcrumbNavigation(items=breadcrumb_items)
        header.add(self.breadcrumbs)
        
        return header
    
    def _create_workflow_footer(self) -> toga.Box:
        """Create workflow footer with navigation buttons"""
        footer = toga.Box(
            style=Pack(
                direction=ROW,
                padding_top=Spacing.LG,
                text_align=RIGHT
            )
        )
        
        # Back button
        self.back_button = ModernButton(
            text="← Back",
            variant=ButtonVariant.SECONDARY,
            on_press=self._go_back,
            disabled=self.get_current_step_index() == 0
        )
        footer.add(self.back_button)
        
        # Save draft button
        self.save_button = ModernButton(
            text="💾 Save Draft",
            variant=ButtonVariant.GHOST,
            on_press=self._save_draft
        )
        footer.add(self.save_button)
        
        # Next/Complete button
        next_text = "Complete" if self.get_current_step_index() == len(self.steps) - 1 else "Next →"
        self.next_button = ModernButton(
            text=next_text,
            variant=ButtonVariant.PRIMARY,
            on_press=self._go_next,
            disabled=not self.state.can_proceed
        )
        footer.add(self.next_button)
        
        return footer
    
    def _get_breadcrumb_items(self) -> List[Dict[str, Any]]:
        """Get breadcrumb navigation items"""
        items = []
        current_index = self.get_current_step_index()
        
        for i, step in enumerate(self.steps):
            if i < current_index:
                # Completed steps are clickable
                items.append({
                    "text": step,
                    "action": lambda idx=i: self._jump_to_step(idx)
                })
            elif i == current_index:
                # Current step is not clickable
                items.append({"text": step})
            else:
                # Future steps are not shown in breadcrumbs
                break
        
        return items
    
    def _load_current_step(self):
        """Load the current workflow step"""
        self.content_area.clear()
        
        step_views = {
            WorkflowStep.BRAND_SELECTION: self._create_brand_selection_view,
            WorkflowStep.FOUNDATION_SETUP: self._create_foundation_setup_view,
            WorkflowStep.DATA_SOURCES: self._create_data_sources_view,
            WorkflowStep.MODEL_SELECTION: self._create_model_selection_view,
            WorkflowStep.CONFIGURATION: self._create_configuration_view,
            WorkflowStep.VALIDATION: self._create_validation_view,
            WorkflowStep.EXECUTION: self._create_execution_view,
            WorkflowStep.REVIEW: self._create_review_view
        }
        
        view_creator = step_views.get(self.state.current_step)
        if view_creator:
            self.current_view = view_creator()
            self.content_area.add(self.current_view)
        
        # Update navigation state
        self._update_navigation_state()
    
    def _create_brand_selection_view(self) -> toga.Box:
        """Create brand selection step view"""
        view = toga.Box(style=Pack(direction=COLUMN))
        
        # Step title and description
        title = toga.Label(
            text="Step 1: Brand Selection",
            style=Typography.h2_style()
        )
        view.add(title)
        
        description = toga.Label(
            text="Choose an existing brand or create a new one for your pipeline.",
            style=Typography.body_large_style()
        )
        view.add(description)
        
        # Brand selection options
        options_container = toga.Box(
            style=Pack(
                direction=ROW,
                padding_top=Spacing.LG
            )
        )
        
        # Existing brands card
        existing_brands_card = ModernCard(
            title="Select Existing Brand",
            content="Choose from previously created brands",
            elevated=True,
            clickable=True,
            on_click=self._show_existing_brands
        )
        options_container.add(existing_brands_card)
        
        # New brand card
        new_brand_card = ModernCard(
            title="Create New Brand",
            content="Start fresh with a new brand setup",
            elevated=True,
            clickable=True,
            on_click=self._show_new_brand_form
        )
        options_container.add(new_brand_card)
        
        view.add(options_container)
        
        # Brand list/form area
        self.brand_content_area = toga.Box(
            style=Pack(
                direction=COLUMN,
                padding_top=Spacing.LG
            )
        )
        view.add(self.brand_content_area)
        
        return view
    
    def _create_foundation_setup_view(self) -> toga.Box:
        """Create foundation setup step view"""
        view = toga.Box(style=Pack(direction=COLUMN))
        
        title = toga.Label(
            text="Step 2: Foundation Setup",
            style=Typography.h2_style()
        )
        view.add(title)
        
        description = toga.Label(
            text="Configure your brand's foundational elements and guardrails.",
            style=Typography.body_large_style()
        )
        view.add(description)
        
        # Foundation form
        form_container = toga.Box(
            style=Pack(
                direction=COLUMN,
                padding_top=Spacing.LG
            )
        )
        
        # Brand description
        self.brand_description_input = ModernTextInput(
            placeholder="Describe your brand's core purpose and mission...",
            input_type=InputType.TEXTAREA,
            required=True,
            validator=Validators.min_length(50)
        )
        description_group = FormGroup(
            label="Brand Description",
            input_widget=self.brand_description_input,
            required=True,
            help_text="Provide a comprehensive description of your brand (minimum 50 characters)"
        )
        form_container.add(description_group)
        
        # Target audience
        self.target_audience_input = ModernTextInput(
            placeholder="Who is your primary target audience?",
            required=True,
            validator=Validators.min_length(20)
        )
        audience_group = FormGroup(
            label="Target Audience",
            input_widget=self.target_audience_input,
            required=True,
            help_text="Define your primary target demographic and psychographics"
        )
        form_container.add(audience_group)
        
        # Unique value proposition
        self.uvp_input = ModernTextInput(
            placeholder="What makes your brand unique?",
            required=True,
            validator=Validators.min_length(30)
        )
        uvp_group = FormGroup(
            label="Unique Value Proposition",
            input_widget=self.uvp_input,
            required=True,
            help_text="Clearly articulate what sets your brand apart from competitors"
        )
        form_container.add(uvp_group)
        
        # Brand voice
        self.brand_voice_input = ModernTextInput(
            placeholder="Describe your brand's voice and tone...",
            required=True,
            validator=Validators.min_length(25)
        )
        voice_group = FormGroup(
            label="Brand Voice & Tone",
            input_widget=self.brand_voice_input,
            required=True,
            help_text="How should your brand communicate? (e.g., professional, friendly, authoritative)"
        )
        form_container.add(voice_group)
        
        view.add(form_container)
        
        # Validation button
        validate_button = ModernButton(
            text="🔍 Validate Foundation",
            variant=ButtonVariant.SECONDARY,
            on_press=self._validate_foundation
        )
        view.add(validate_button)
        
        return view
    
    def _create_data_sources_view(self) -> toga.Box:
        """Create data sources step view"""
        view = toga.Box(style=Pack(direction=COLUMN))
        
        title = toga.Label(
            text="Step 3: Data Sources Configuration",
            style=Typography.h2_style()
        )
        view.add(title)
        
        description = toga.Label(
            text="Configure external data sources and research tools for your pipeline.",
            style=Typography.body_large_style()
        )
        view.add(description)
        
        # Data sources configuration
        sources_container = toga.Box(
            style=Pack(
                direction=COLUMN,
                padding_top=Spacing.LG
            )
        )
        
        # MCP Tools section
        mcp_card = ModernCard(
            title="🔌 MCP Tools",
            content="Configure Perplexity, Exa, and other MCP integrations"
        )
        sources_container.add(mcp_card)
        
        # Web scrapers section
        scrapers_card = ModernCard(
            title="🕷️ Web Scrapers",
            content="Set up competitor analysis and community research"
        )
        sources_container.add(scrapers_card)
        
        # File uploads section
        files_card = ModernCard(
            title="📁 Reference Files",
            content="Upload brand guidelines, research documents, and assets"
        )
        sources_container.add(files_card)
        
        # File upload area
        self.file_upload_area = FileUploadArea(
            accepted_types=[".pdf", ".docx", ".txt", ".md", ".yaml", ".json"],
            max_size_mb=25,
            on_file_selected=self._handle_file_upload
        )
        sources_container.add(self.file_upload_area)
        
        view.add(sources_container)
        
        return view
    
    def _create_model_selection_view(self) -> toga.Box:
        """Create model selection step view"""
        view = toga.Box(style=Pack(direction=COLUMN))
        
        title = toga.Label(
            text="Step 4: AI Model Selection",
            style=Typography.h2_style()
        )
        view.add(title)
        
        description = toga.Label(
            text="Choose the AI models for different stages of your content pipeline.",
            style=Typography.body_large_style()
        )
        view.add(description)
        
        # Model selection grid
        models_container = toga.Box(
            style=Pack(
                direction=COLUMN,
                padding_top=Spacing.LG
            )
        )
        
        # Available models
        models = [
            {"name": "Claude Sonnet 4.5", "description": "Best for creative writing and brand voice", "recommended": True},
            {"name": "GPT-4 Turbo", "description": "Excellent for structured content and analysis", "recommended": False},
            {"name": "Claude Opus", "description": "Premium model for complex reasoning", "recommended": False},
            {"name": "Gemini Pro", "description": "Good balance of speed and quality", "recommended": False}
        ]
        
        for model in models:
            model_card = self._create_model_card(model)
            models_container.add(model_card)
        
        view.add(models_container)
        
        return view
    
    def _create_model_card(self, model: Dict[str, Any]) -> toga.Box:
        """Create model selection card"""
        card = toga.Box(
            style=Pack(
                direction=ROW,
                background_color=ColorPalette.SECONDARY_DARK,
                padding=Spacing.BASE,
                margin_bottom=Spacing.SM
            )
        )
        
        # Model info
        info_container = toga.Box(
            style=Pack(direction=COLUMN, flex=1)
        )
        
        name_label = toga.Label(
            text=model["name"],
            style=Pack(
                color=ColorPalette.PURE_WHITE,
                font_size=16,
                font_weight="600"
            )
        )
        info_container.add(name_label)
        
        desc_label = toga.Label(
            text=model["description"],
            style=Pack(
                color=ColorPalette.MEDIUM_GRAY,
                font_size=14
            )
        )
        info_container.add(desc_label)
        
        card.add(info_container)
        
        # Recommended badge
        if model.get("recommended"):
            recommended_badge = StatusBadge(
                text="Recommended",
                status_type=StatusType.SUCCESS
            )
            card.add(recommended_badge)
        
        # Select button
        select_button = ModernButton(
            text="Select",
            variant=ButtonVariant.PRIMARY if model.get("recommended") else ButtonVariant.SECONDARY,
            size=ButtonSize.SMALL,
            on_press=lambda w, m=model: self._select_model(m)
        )
        card.add(select_button)
        
        return card
    
    def _create_configuration_view(self) -> toga.Box:
        """Create configuration step view"""
        view = toga.Box(style=Pack(direction=COLUMN))
        
        title = toga.Label(
            text="Step 5: Pipeline Configuration",
            style=Typography.h2_style()
        )
        view.add(title)
        
        description = toga.Label(
            text="Fine-tune your content generation pipeline settings.",
            style=Typography.body_large_style()
        )
        view.add(description)
        
        # Configuration options
        config_container = toga.Box(
            style=Pack(
                direction=COLUMN,
                padding_top=Spacing.LG
            )
        )
        
        # Pipeline stages configuration
        stages_card = ModernCard(
            title="📋 Pipeline Stages",
            content="Configure which stages to include in your pipeline"
        )
        config_container.add(stages_card)
        
        # Output format configuration
        output_card = ModernCard(
            title="📄 Output Formats",
            content="Choose output formats and structure preferences"
        )
        config_container.add(output_card)
        
        # Quality settings
        quality_card = ModernCard(
            title="⚙️ Quality Settings",
            content="Set validation thresholds and quality gates"
        )
        config_container.add(quality_card)
        
        view.add(config_container)
        
        return view
    
    def _create_validation_view(self) -> toga.Box:
        """Create validation step view"""
        view = toga.Box(style=Pack(direction=COLUMN))
        
        title = toga.Label(
            text="Step 6: Configuration Validation",
            style=Typography.h2_style()
        )
        view.add(title)
        
        description = toga.Label(
            text="Review and validate your pipeline configuration before execution.",
            style=Typography.body_large_style()
        )
        view.add(description)
        
        # Validation results
        validation_container = toga.Box(
            style=Pack(
                direction=COLUMN,
                padding_top=Spacing.LG
            )
        )
        
        # Run validation button
        validate_button = ModernButton(
            text="🔍 Run Validation",
            variant=ButtonVariant.PRIMARY,
            on_press=self._run_validation
        )
        validation_container.add(validate_button)
        
        # Validation results area
        self.validation_results_area = toga.Box(
            style=Pack(
                direction=COLUMN,
                padding_top=Spacing.BASE
            )
        )
        validation_container.add(self.validation_results_area)
        
        view.add(validation_container)
        
        return view
    
    def _create_execution_view(self) -> toga.Box:
        """Create execution step view"""
        view = toga.Box(style=Pack(direction=COLUMN))
        
        title = toga.Label(
            text="Step 7: Pipeline Execution",
            style=Typography.h2_style()
        )
        view.add(title)
        
        description = toga.Label(
            text="Execute your content generation pipeline and monitor progress.",
            style=Typography.body_large_style()
        )
        view.add(description)
        
        # Execution controls
        execution_container = toga.Box(
            style=Pack(
                direction=COLUMN,
                padding_top=Spacing.LG
            )
        )
        
        # Start execution button
        self.execute_button = ModernButton(
            text="🚀 Start Pipeline",
            variant=ButtonVariant.SUCCESS,
            on_press=self._start_execution
        )
        execution_container.add(self.execute_button)
        
        # Progress area
        self.execution_progress_area = toga.Box(
            style=Pack(
                direction=COLUMN,
                padding_top=Spacing.BASE
            )
        )
        execution_container.add(self.execution_progress_area)
        
        view.add(execution_container)
        
        return view
    
    def _create_review_view(self) -> toga.Box:
        """Create review step view"""
        view = toga.Box(style=Pack(direction=COLUMN))
        
        title = toga.Label(
            text="Step 8: Review & Export",
            style=Typography.h2_style()
        )
        view.add(title)
        
        description = toga.Label(
            text="Review generated content and export to your knowledge portal.",
            style=Typography.body_large_style()
        )
        view.add(description)
        
        # Review content
        review_container = toga.Box(
            style=Pack(
                direction=COLUMN,
                padding_top=Spacing.LG
            )
        )
        
        # Generated content summary
        summary_card = ModernCard(
            title="📊 Generation Summary",
            content="Review what was generated in your pipeline"
        )
        review_container.add(summary_card)
        
        # Export options
        export_card = ModernCard(
            title="📤 Export Options",
            content="Choose how to export your content to Gramax"
        )
        review_container.add(export_card)
        
        # Action buttons
        actions_container = toga.Box(
            style=Pack(
                direction=ROW,
                padding_top=Spacing.LG
            )
        )
        
        export_button = ModernButton(
            text="📤 Export to Gramax",
            variant=ButtonVariant.SUCCESS,
            on_press=self._export_to_gramax
        )
        actions_container.add(export_button)
        
        regenerate_button = ModernButton(
            text="🔄 Regenerate Content",
            variant=ButtonVariant.SECONDARY,
            on_press=self._regenerate_content
        )
        actions_container.add(regenerate_button)
        
        review_container.add(actions_container)
        view.add(review_container)
        
        return view
    
    # Navigation methods
    def _go_back(self, widget):
        """Go to previous step"""
        current_index = self.get_current_step_index()
        if current_index > 0:
            self._jump_to_step(current_index - 1)
    
    def _go_next(self, widget):
        """Go to next step"""
        if self._validate_current_step():
            current_index = self.get_current_step_index()
            if current_index < len(self.steps) - 1:
                self._jump_to_step(current_index + 1)
            else:
                self._complete_workflow()
    
    def _jump_to_step(self, step_index: int):
        """Jump to specific step"""
        step_map = [
            WorkflowStep.BRAND_SELECTION,
            WorkflowStep.FOUNDATION_SETUP,
            WorkflowStep.DATA_SOURCES,
            WorkflowStep.MODEL_SELECTION,
            WorkflowStep.CONFIGURATION,
            WorkflowStep.VALIDATION,
            WorkflowStep.EXECUTION,
            WorkflowStep.REVIEW
        ]
        
        if 0 <= step_index < len(step_map):
            self.state.current_step = step_map[step_index]
            self._load_current_step()
            self._update_progress()
    
    def _update_navigation_state(self):
        """Update navigation button states"""
        current_index = self.get_current_step_index()
        
        # Update back button
        self.back_button.enabled = current_index > 0
        
        # Update next button
        next_text = "Complete" if current_index == len(self.steps) - 1 else "Next →"
        self.next_button.text = next_text
        self.next_button.enabled = self.state.can_proceed
    
    def _update_progress(self):
        """Update progress indicator and breadcrumbs"""
        current_index = self.get_current_step_index()
        self.progress_indicator.update_progress(current_index)
        
        # Update breadcrumbs
        breadcrumb_items = self._get_breadcrumb_items()
        # Note: Would need to rebuild breadcrumbs component
    
    # Validation methods
    def _validate_current_step(self) -> bool:
        """Validate current step before proceeding"""
        step_validators = {
            WorkflowStep.BRAND_SELECTION: self._validate_brand_selection,
            WorkflowStep.FOUNDATION_SETUP: self._validate_foundation_setup,
            WorkflowStep.DATA_SOURCES: self._validate_data_sources,
            WorkflowStep.MODEL_SELECTION: self._validate_model_selection,
            WorkflowStep.CONFIGURATION: self._validate_configuration,
            WorkflowStep.VALIDATION: self._validate_validation_step,
            WorkflowStep.EXECUTION: self._validate_execution,
            WorkflowStep.REVIEW: self._validate_review
        }
        
        validator = step_validators.get(self.state.current_step)
        if validator:
            return validator()
        return True
    
    def _validate_brand_selection(self) -> bool:
        """Validate brand selection step"""
        return bool(self.state.brand_data.name)
    
    def _validate_foundation_setup(self) -> bool:
        """Validate foundation setup step"""
        required_fields = [
            self.state.brand_data.description,
            self.state.brand_data.target_audience,
            self.state.brand_data.unique_value_prop,
            self.state.brand_data.brand_voice
        ]
        return all(field.strip() for field in required_fields)
    
    def _validate_data_sources(self) -> bool:
        """Validate data sources step"""
        # Check if at least one data source is configured
        return True  # Placeholder
    
    def _validate_model_selection(self) -> bool:
        """Validate model selection step"""
        # Check if a model is selected
        return True  # Placeholder
    
    def _validate_configuration(self) -> bool:
        """Validate configuration step"""
        # Check if configuration is complete
        return True  # Placeholder
    
    def _validate_validation_step(self) -> bool:
        """Validate validation step"""
        # Check if validation passed
        return True  # Placeholder
    
    def _validate_execution(self) -> bool:
        """Validate execution step"""
        # Check if execution completed successfully
        return True  # Placeholder
    
    def _validate_review(self) -> bool:
        """Validate review step"""
        # Always valid for review step
        return True
    
    # Event handlers
    def _show_existing_brands(self, widget):
        """Show existing brands list"""
        # Implementation for showing existing brands
        pass
    
    def _show_new_brand_form(self, widget):
        """Show new brand creation form"""
        # Implementation for new brand form
        pass
    
    def _validate_foundation(self, widget):
        """Validate foundation setup"""
        # Implementation for foundation validation
        pass
    
    def _handle_file_upload(self, files: List[str]):
        """Handle file upload"""
        # Implementation for file upload handling
        pass
    
    def _select_model(self, model: Dict[str, Any]):
        """Select AI model"""
        # Implementation for model selection
        pass
    
    def _run_validation(self, widget):
        """Run configuration validation"""
        # Implementation for validation
        pass
    
    def _start_execution(self, widget):
        """Start pipeline execution"""
        # Implementation for execution
        pass
    
    def _export_to_gramax(self, widget):
        """Export content to Gramax"""
        # Implementation for export
        pass
    
    def _regenerate_content(self, widget):
        """Regenerate content"""
        # Implementation for regeneration
        pass
    
    def _save_draft(self, widget):
        """Save current progress as draft"""
        # Implementation for saving draft
        pass
    
    def _complete_workflow(self):
        """Complete the workflow"""
        if self.on_workflow_complete:
            self.on_workflow_complete(self.state.brand_data)
    
    # State management
    def save_state(self) -> Dict[str, Any]:
        """Save current workflow state"""
        return {
            "current_step": self.state.current_step.value,
            "brand_data": {
                "name": self.state.brand_data.name,
                "description": self.state.brand_data.description,
                "target_audience": self.state.brand_data.target_audience,
                "unique_value_prop": self.state.brand_data.unique_value_prop,
                "brand_voice": self.state.brand_data.brand_voice,
                "completion_percentage": self.state.brand_data.completion_percentage,
                "status": self.state.brand_data.status
            },
            "validation_errors": self.state.validation_errors,
            "save_points": self.state.save_points
        }
    
    def load_state(self, state_data: Dict[str, Any]):
        """Load workflow state"""
        if "current_step" in state_data:
            self.state.current_step = WorkflowStep(state_data["current_step"])
        
        if "brand_data" in state_data:
            brand_data = state_data["brand_data"]
            self.state.brand_data.name = brand_data.get("name", "")
            self.state.brand_data.description = brand_data.get("description", "")
            self.state.brand_data.target_audience = brand_data.get("target_audience", "")
            self.state.brand_data.unique_value_prop = brand_data.get("unique_value_prop", "")
            self.state.brand_data.brand_voice = brand_data.get("brand_voice", "")
            self.state.brand_data.completion_percentage = brand_data.get("completion_percentage", 0)
            self.state.brand_data.status = brand_data.get("status", "incomplete")
        
        if "validation_errors" in state_data:
            self.state.validation_errors = state_data["validation_errors"]
        
        if "save_points" in state_data:
            self.state.save_points = state_data["save_points"]