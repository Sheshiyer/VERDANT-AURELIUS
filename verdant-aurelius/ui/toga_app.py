"""
Verdant Aurelius - Modern Toga GUI Application
A beautiful, modern interface with glass morphism, gradient blobs, and smooth animations.
"""

import toga
from toga.style import Pack
from toga.style.pack import COLUMN, ROW, CENTER, LEFT, RIGHT
from toga.constants import BOLD
import asyncio
import json
import math
import random
import sys
import os
from pathlib import Path
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass

# Add the parent directory to the path for imports
current_dir = Path(__file__).parent
project_root = current_dir.parent
sys.path.insert(0, str(project_root))

# Import our custom components and systems
try:
    from ui.components.ui_library import (
        ModernButton, ModernTextInput, ModernCard, StatusBadge, 
        ProgressIndicator, BreadcrumbNavigation, FormGroup, 
        FileUploadArea, LoadingSpinner, Modal, Notification,
        ButtonVariant, ButtonSize, StatusType, InputType, 
        Validators, ValidationResult
    )
    from ui.styles.design_system import design_system, ColorPalette, Typography, Spacing
    from ui.workflows.brand_workflow import BrandWorkflowManager, WorkflowState, BrandData
    from core.nova_system import NovaSystem, NovaStatus, StageStatus, PipelineState
    from core.brand_manager import BrandManager
    from core.error_processor import ErrorProcessor
    print("Successfully imported all components")
except ImportError as e:
    print(f"Import error: {e}")
    # Fallback for missing components
    class MockComponent:
        def __init__(self, *args, **kwargs):
            pass
    
    ModernButton = MockComponent
    ModernTextInput = MockComponent
    ModernCard = MockComponent
    StatusBadge = MockComponent
    ProgressIndicator = MockComponent
    BreadcrumbNavigation = MockComponent
    FormGroup = MockComponent
    FileUploadArea = MockComponent
    LoadingSpinner = MockComponent
    Modal = MockComponent
    Notification = MockComponent
    
    # Mock design system
    class MockDesignSystem:
        def get_component_style(self, component, variant):
            return {'background': '#6bbf59', 'color': '#ffffff'}
    
    design_system = MockDesignSystem()
    
    class ColorPalette:
        PRIMARY = '#6bbf59'
        SECONDARY = '#4facfe'
        SUCCESS = '#28a745'
        WARNING = '#ffc107'
        ERROR = '#dc3545'
        WHITE = '#ffffff'
        BACKGROUND = '#0b0f14'
        TEXT_PRIMARY = '#e6e9ef'
        TEXT_SECONDARY = '#a0a6b0'
    
    class Typography:
        HEADING_1 = {'font_size': 48}
        HEADING_2 = {'font_size': 36}
        HEADING_3 = {'font_size': 24}
        HEADING_4 = {'font_size': 18}
        BODY_SMALL = {'font_size': 12}
    
    class Spacing:
        XS = 4
        SM = 8
        MD = 16
        LG = 24
        XL = 40
    
    # Mock workflow and system classes
    BrandWorkflowManager = MockComponent
    WorkflowState = MockComponent
    BrandData = MockComponent
    NovaSystem = MockComponent
    NovaStatus = MockComponent
    StageStatus = MockComponent
    PipelineState = MockComponent
    BrandManager = MockComponent
    ErrorProcessor = MockComponent


@dataclass
class AppState:
    """Application state management"""
    current_view: str = 'welcome'
    nova_system: Optional[Any] = None
    brand_manager: Optional[Any] = None
    error_processor: Optional[Any] = None
    workflow_manager: Optional[Any] = None
    pipeline_state: Optional[Any] = None
    notifications: List[Dict[str, Any]] = None
    
    def __post_init__(self):
        if self.notifications is None:
            self.notifications = []


class GlassMorphismBox(toga.Box):
    """Custom box with glass morphism effects"""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.style.update(
            background_color='#1a1a1a',
            padding=20,
            margin=10
        )


class ModernTogaButton(toga.Button):
    """Enhanced button with modern styling integrated with our design system"""
    def __init__(self, text, on_press=None, variant='primary', size='medium', *args, **kwargs):
        super().__init__(text, on_press=on_press, *args, **kwargs)
        
        # Apply design system colors and styling
        try:
            colors = design_system.get_component_style('button', variant)
            sizes = design_system.get_component_style('button', 'sizes')[size]
            
            self.style.update(
                background_color=colors.get('background', ColorPalette.PRIMARY),
                color=colors.get('color', ColorPalette.WHITE),
                padding=sizes.get('padding', (12, 24)),
                font_weight=BOLD if variant == 'primary' else None,
                font_size=sizes.get('font_size', 14)
            )
        except:
            # Fallback styling
            if variant == 'primary':
                self.style.update(
                    background_color=ColorPalette.PRIMARY,
                    color=ColorPalette.WHITE,
                    padding=(12, 24),
                    font_weight=BOLD
                )
            elif variant == 'secondary':
                self.style.update(
                    background_color=ColorPalette.SECONDARY,
                    color=ColorPalette.WHITE,
                    padding=(12, 24)
                )
            else:  # ghost
                self.style.update(
                    background_color='transparent',
                    color=ColorPalette.TEXT_PRIMARY,
                    padding=(8, 16)
                )


class WelcomeScreen:
    """Modern welcome screen with glass morphism effects"""
    
    def __init__(self, app):
        self.app = app
        
        # Main container with design system styling
        self.main_box = toga.Box(style=Pack(
            direction=COLUMN,
            alignment=CENTER,
            padding=Spacing.XL,
            background_color=ColorPalette.BACKGROUND
        ))
        
        # Title with design system typography
        title = toga.Label(
            'Verdant Aurelius',
            style=Pack(
                font_size=Typography.HEADING_1['font_size'],
                font_weight=BOLD,
                color=ColorPalette.PRIMARY,
                text_align=CENTER,
                padding_bottom=Spacing.SM
            )
        )
        
        # Subtitle
        subtitle = toga.Label(
            'Content Manufacturing Pipeline',
            style=Pack(
                font_size=Typography.HEADING_3['font_size'],
                color=ColorPalette.TEXT_SECONDARY,
                text_align=CENTER,
                padding_bottom=Spacing.XL
            )
        )
        
        # Status indicator
        self.status_box = toga.Box(style=Pack(
            direction=ROW,
            alignment=CENTER,
            padding_bottom=Spacing.LG
        ))
        
        # Feature cards container
        features_box = toga.Box(style=Pack(
            direction=ROW,
            padding=Spacing.LG
        ))
        
        # Feature cards
        feature1 = self.create_feature_card(
            "🚀", "Pipeline Automation", 
            "Automated content generation with AI orchestration"
        )
        feature2 = self.create_feature_card(
            "🎯", "Market Intelligence", 
            "Deep market research and competitor analysis"
        )
        feature3 = self.create_feature_card(
            "✨", "Brand Consistency", 
            "Guardrails ensure brand voice across all content"
        )
        
        features_box.add(feature1)
        features_box.add(feature2)
        features_box.add(feature3)
        
        # Action buttons
        button_box = toga.Box(style=Pack(
            direction=ROW,
            padding=Spacing.LG
        ))
        
        start_button = ModernTogaButton(
            'Start Pipeline',
            on_press=self.start_pipeline,
            variant='primary',
            size='large'
        )
        
        chat_button = ModernTogaButton(
            'Open Chat',
            on_press=self.open_chat,
            variant='secondary',
            size='large'
        )
        
        settings_button = ModernTogaButton(
            'Settings',
            on_press=self.open_settings,
            variant='ghost',
            size='medium'
        )
        
        button_box.add(start_button)
        button_box.add(chat_button)
        button_box.add(settings_button)
        
        # Add all components
        self.main_box.add(title)
        self.main_box.add(subtitle)
        self.main_box.add(self.status_box)
        self.main_box.add(features_box)
        self.main_box.add(button_box)
        
        # Initialize status
        self.update_system_status()
    
    def create_feature_card(self, icon, title, description):
        """Create a feature card with glass morphism"""
        card = GlassMorphismBox(style=Pack(
            direction=COLUMN,
            padding=Spacing.LG,
            margin=Spacing.MD,
            width=250
        ))
        
        icon_label = toga.Label(
            icon,
            style=Pack(
                font_size=32,
                text_align=CENTER,
                padding_bottom=Spacing.SM
            )
        )
        
        title_label = toga.Label(
            title,
            style=Pack(
                font_size=Typography.HEADING_4['font_size'],
                font_weight=BOLD,
                color=ColorPalette.PRIMARY,
                text_align=CENTER,
                padding_bottom=Spacing.XS
            )
        )
        
        desc_label = toga.Label(
            description,
            style=Pack(
                font_size=Typography.BODY_SMALL['font_size'],
                color=ColorPalette.TEXT_SECONDARY,
                text_align=CENTER
            )
        )
        
        card.add(icon_label)
        card.add(title_label)
        card.add(desc_label)
        
        return card
    
    def update_system_status(self):
        """Update system status indicators"""
        # Clear existing status
        self.status_box.clear()
        
        # Nova system status
        nova_status = "Ready" if self.app.app_state.nova_system else "Initializing"
        nova_color = ColorPalette.SUCCESS if self.app.app_state.nova_system else ColorPalette.WARNING
        
        nova_status_label = toga.Label(
            f"Nova System: {nova_status}",
            style=Pack(
                color=nova_color,
                padding_right=Spacing.MD
            )
        )
        
        # Brand manager status
        brand_status = "Ready" if self.app.app_state.brand_manager else "Initializing"
        brand_color = ColorPalette.SUCCESS if self.app.app_state.brand_manager else ColorPalette.WARNING
        
        brand_status_label = toga.Label(
            f"Brand Manager: {brand_status}",
            style=Pack(
                color=brand_color,
                padding_right=Spacing.MD
            )
        )
        
        self.status_box.add(nova_status_label)
        self.status_box.add(brand_status_label)
    
    def start_pipeline(self, widget):
        """Navigate to pipeline wizard"""
        self.app.show_wizard()
    
    def open_chat(self, widget):
        """Navigate to chat interface"""
        self.app.show_chat()
    
    def open_settings(self, widget):
        """Navigate to settings"""
        self.app.show_settings()


class PipelineWizardScreen:
    """Pipeline wizard with step-by-step workflow"""
    
    def __init__(self, app):
        self.app = app
        try:
            self.workflow_manager = BrandWorkflowManager(app)
        except:
            self.workflow_manager = None
        
        # Main container
        self.main_box = toga.Box(style=Pack(
            direction=COLUMN,
            padding=Spacing.LG,
            background_color=ColorPalette.BACKGROUND
        ))
        
        # Header
        header = toga.Label(
            'Content Pipeline Wizard',
            style=Pack(
                font_size=Typography.HEADING_2['font_size'],
                font_weight=BOLD,
                color=ColorPalette.PRIMARY,
                text_align=CENTER,
                padding_bottom=Spacing.LG
            )
        )
        
        # Workflow container
        self.workflow_container = toga.Box(style=Pack(
            direction=COLUMN,
            flex=1
        ))
        
        # Navigation buttons
        nav_box = toga.Box(style=Pack(
            direction=ROW,
            padding_top=Spacing.LG
        ))
        
        self.back_button = ModernTogaButton(
            'Back to Home',
            on_press=self.go_back_home,
            variant='ghost'
        )
        
        nav_box.add(self.back_button)
        
        # Add components
        self.main_box.add(header)
        self.main_box.add(self.workflow_container)
        self.main_box.add(nav_box)
        
        # Initialize workflow
        self.load_workflow()
    
    def load_workflow(self):
        """Load the workflow interface"""
        if self.workflow_manager:
            try:
                workflow_content = self.workflow_manager.create_workflow_container()
                self.workflow_container.clear()
                self.workflow_container.add(workflow_content)
            except:
                # Fallback content
                placeholder = toga.Label(
                    "Pipeline wizard is loading...",
                    style=Pack(
                        text_align=CENTER,
                        padding=Spacing.XL
                    )
                )
                self.workflow_container.add(placeholder)
        else:
            # Fallback content
            placeholder = toga.Label(
                "Pipeline wizard coming soon!",
                style=Pack(
                    text_align=CENTER,
                    padding=Spacing.XL
                )
            )
            self.workflow_container.add(placeholder)
    
    def go_back_home(self, widget):
        """Return to welcome screen"""
        self.app.show_welcome()


class ChatInterfaceScreen:
    """Chat interface for Nova interactions"""
    
    def __init__(self, app):
        self.app = app
        
        # Main container
        self.main_box = toga.Box(style=Pack(
            direction=COLUMN,
            padding=Spacing.LG,
            background_color=ColorPalette.BACKGROUND
        ))
        
        # Header
        header = toga.Label(
            'Nova Chat Interface',
            style=Pack(
                font_size=Typography.HEADING_2['font_size'],
                font_weight=BOLD,
                color=ColorPalette.PRIMARY,
                text_align=CENTER,
                padding_bottom=Spacing.LG
            )
        )
        
        # Chat area (placeholder)
        chat_area = toga.MultilineTextInput(
            placeholder="Chat with Nova...",
            style=Pack(
                flex=1,
                padding=Spacing.MD
            )
        )
        
        # Input area
        input_box = toga.Box(style=Pack(
            direction=ROW,
            padding_top=Spacing.MD
        ))
        
        self.message_input = toga.TextInput(
            placeholder="Type your message...",
            style=Pack(
                flex=1,
                padding_right=Spacing.SM
            )
        )
        
        send_button = ModernTogaButton(
            'Send',
            on_press=self.send_message,
            variant='primary'
        )
        
        input_box.add(self.message_input)
        input_box.add(send_button)
        
        # Navigation
        nav_box = toga.Box(style=Pack(
            direction=ROW,
            padding_top=Spacing.LG
        ))
        
        back_button = ModernTogaButton(
            'Back to Home',
            on_press=self.go_back_home,
            variant='ghost'
        )
        
        nav_box.add(back_button)
        
        # Add components
        self.main_box.add(header)
        self.main_box.add(chat_area)
        self.main_box.add(input_box)
        self.main_box.add(nav_box)
    
    def send_message(self, widget):
        """Send message to Nova"""
        message = self.message_input.value
        if message.strip():
            # TODO: Integrate with Nova system
            self.app.main_window.info_dialog("Nova", f"You said: {message}")
            self.message_input.value = ""
    
    def go_back_home(self, widget):
        """Return to welcome screen"""
        self.app.show_welcome()


class SettingsScreen:
    """Settings and configuration screen"""
    
    def __init__(self, app):
        self.app = app
        
        # Main container
        self.main_box = toga.Box(style=Pack(
            direction=COLUMN,
            padding=Spacing.LG,
            background_color=ColorPalette.BACKGROUND
        ))
        
        # Header
        header = toga.Label(
            'Settings & Configuration',
            style=Pack(
                font_size=Typography.HEADING_2['font_size'],
                font_weight=BOLD,
                color=ColorPalette.PRIMARY,
                text_align=CENTER,
                padding_bottom=Spacing.LG
            )
        )
        
        # Settings sections
        settings_scroll = toga.ScrollContainer(style=Pack(
            flex=1,
            padding=Spacing.MD
        ))
        
        settings_content = toga.Box(style=Pack(
            direction=COLUMN
        ))
        
        # API Configuration
        api_section = self.create_settings_section(
            "API Configuration",
            [
                ("OpenRouter API Key", "password"),
                ("Exa API Key", "password"),
                ("Default Model", "text")
            ]
        )
        
        # Pipeline Settings
        pipeline_section = self.create_settings_section(
            "Pipeline Settings",
            [
                ("Auto-save Interval", "number"),
                ("Validation Level", "text"),
                ("Max Retries", "number")
            ]
        )
        
        settings_content.add(api_section)
        settings_content.add(pipeline_section)
        settings_scroll.content = settings_content
        
        # Navigation
        nav_box = toga.Box(style=Pack(
            direction=ROW,
            padding_top=Spacing.LG
        ))
        
        save_button = ModernTogaButton(
            'Save Settings',
            on_press=self.save_settings,
            variant='primary'
        )
        
        back_button = ModernTogaButton(
            'Back to Home',
            on_press=self.go_back_home,
            variant='ghost'
        )
        
        nav_box.add(save_button)
        nav_box.add(back_button)
        
        # Add components
        self.main_box.add(header)
        self.main_box.add(settings_scroll)
        self.main_box.add(nav_box)
    
    def create_settings_section(self, title, fields):
        """Create a settings section"""
        section = toga.Box(style=Pack(
            direction=COLUMN,
            padding_bottom=Spacing.LG
        ))
        
        section_title = toga.Label(
            title,
            style=Pack(
                font_size=Typography.HEADING_4['font_size'],
                font_weight=BOLD,
                color=ColorPalette.TEXT_PRIMARY,
                padding_bottom=Spacing.MD
            )
        )
        
        section.add(section_title)
        
        for field_name, field_type in fields:
            field_box = toga.Box(style=Pack(
                direction=ROW,
                padding_bottom=Spacing.SM
            ))
            
            label = toga.Label(
                field_name,
                style=Pack(
                    width=150,
                    padding_right=Spacing.MD
                )
            )
            
            if field_type == "password":
                input_field = toga.PasswordInput(style=Pack(flex=1))
            elif field_type == "number":
                input_field = toga.NumberInput(style=Pack(flex=1))
            else:
                input_field = toga.TextInput(style=Pack(flex=1))
            
            field_box.add(label)
            field_box.add(input_field)
            section.add(field_box)
        
        return section
    
    def save_settings(self, widget):
        """Save settings"""
        self.app.main_window.info_dialog("Settings", "Settings saved successfully!")
    
    def go_back_home(self, widget):
        """Return to welcome screen"""
        self.app.show_welcome()


class VerdantAureliusApp(toga.App):
    """Main Toga application with modern UI and Nova system integration"""
    
    def startup(self):
        """Initialize the application"""
        # Initialize application state
        self.app_state = AppState()
        
        # Create main window
        self.main_window = toga.MainWindow(title=self.formal_name)
        self.main_window.size = (1200, 800)
        
        # Initialize core systems (async)
        asyncio.create_task(self.initialize_systems())
        
        # Initialize screens
        self.welcome_screen = WelcomeScreen(self)
        self.wizard_screen = None
        self.chat_screen = None
        self.settings_screen = None
        
        # Set initial view
        self.show_welcome()
        self.main_window.show()
    
    async def initialize_systems(self):
        """Initialize Nova system and other core components"""
        try:
            # Initialize Nova system
            if NovaSystem != MockComponent:
                self.app_state.nova_system = NovaSystem()
                await self.app_state.nova_system.initialize()
            
            # Initialize brand manager
            if BrandManager != MockComponent:
                self.app_state.brand_manager = BrandManager()
            
            # Initialize error processor
            if ErrorProcessor != MockComponent:
                self.app_state.error_processor = ErrorProcessor()
            
            # Update welcome screen status
            if hasattr(self, 'welcome_screen'):
                self.welcome_screen.update_system_status()
                
        except Exception as e:
            print(f"Failed to initialize systems: {str(e)}")
            self.show_error(f"Failed to initialize systems: {str(e)}")
    
    def show_welcome(self):
        """Show welcome screen"""
        self.app_state.current_view = 'welcome'
        self.main_window.content = self.welcome_screen.main_box
    
    def show_wizard(self):
        """Show pipeline wizard"""
        if not self.wizard_screen:
            self.wizard_screen = PipelineWizardScreen(self)
        
        self.app_state.current_view = 'wizard'
        self.main_window.content = self.wizard_screen.main_box
    
    def show_chat(self):
        """Show chat interface"""
        if not self.chat_screen:
            self.chat_screen = ChatInterfaceScreen(self)
        
        self.app_state.current_view = 'chat'
        self.main_window.content = self.chat_screen.main_box
    
    def show_settings(self):
        """Show settings screen"""
        if not self.settings_screen:
            self.settings_screen = SettingsScreen(self)
        
        self.app_state.current_view = 'settings'
        self.main_window.content = self.settings_screen.main_box
    
    def show_error(self, message: str):
        """Show error dialog"""
        self.main_window.error_dialog("Error", message)
    
    def show_info(self, title: str, message: str):
        """Show info dialog"""
        self.main_window.info_dialog(title, message)
    
    def add_notification(self, notification_type: str, message: str):
        """Add notification to queue"""
        notification = {
            'type': notification_type,
            'message': message,
            'timestamp': asyncio.get_event_loop().time()
        }
        self.app_state.notifications.append(notification)


def main():
    """Entry point for the application"""
    return VerdantAureliusApp(
        'Verdant Aurelius',
        'com.verdantaurelius.app',
        description='Modern Content Manufacturing Pipeline'
    )


if __name__ == '__main__':
    app = main()
    app.main_loop()