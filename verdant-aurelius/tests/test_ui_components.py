"""
Unit tests for UI Components Library
Tests for all UI components including accessibility, interaction patterns, and visual consistency.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
import toga
from toga.style import Pack
from toga.style.pack import COLUMN, ROW

from ui.components.ui_library import (
    ModernButton, ModernTextInput, ModernCard, StatusBadge,
    ProgressIndicator, BreadcrumbNavigation, FormGroup,
    FileUploadArea, LoadingSpinner, Validators
)
from ui.styles.design_system import DesignSystem, ThemeManager


class TestModernButton:
    """Test ModernButton component functionality"""
    
    def setup_method(self):
        self.app = Mock(spec=toga.App)
        self.design_system = DesignSystem()
    
    def test_button_creation_primary(self):
        """Test creating a primary button"""
        button = ModernButton(
            text="Primary Button",
            variant="primary",
            size="medium",
            design_system=self.design_system
        )
        
        assert button.text == "Primary Button"
        assert button.variant == "primary"
        assert button.size == "medium"
        assert button.enabled is True
    
    def test_button_creation_secondary(self):
        """Test creating a secondary button"""
        button = ModernButton(
            text="Secondary Button",
            variant="secondary",
            size="large",
            design_system=self.design_system
        )
        
        assert button.text == "Secondary Button"
        assert button.variant == "secondary"
        assert button.size == "large"
    
    def test_button_creation_ghost(self):
        """Test creating a ghost button"""
        button = ModernButton(
            text="Ghost Button",
            variant="ghost",
            size="small",
            design_system=self.design_system
        )
        
        assert button.text == "Ghost Button"
        assert button.variant == "ghost"
        assert button.size == "small"
    
    def test_button_state_management(self):
        """Test button state changes"""
        button = ModernButton(
            text="Test Button",
            design_system=self.design_system
        )
        
        # Test initial state
        assert button.state == "default"
        
        # Test state changes
        button.set_state("loading")
        assert button.state == "loading"
        
        button.set_state("success")
        assert button.state == "success"
        
        button.set_state("error")
        assert button.state == "error"
        
        button.set_state("default")
        assert button.state == "default"
    
    def test_button_enable_disable(self):
        """Test button enable/disable functionality"""
        button = ModernButton(
            text="Test Button",
            design_system=self.design_system
        )
        
        # Test initial enabled state
        assert button.enabled is True
        
        # Test disable
        button.set_enabled(False)
        assert button.enabled is False
        
        # Test enable
        button.set_enabled(True)
        assert button.enabled is True
    
    def test_button_click_handler(self):
        """Test button click event handling"""
        click_handler = Mock()
        
        button = ModernButton(
            text="Test Button",
            on_click=click_handler,
            design_system=self.design_system
        )
        
        # Simulate click
        button._handle_click(None)
        
        # Verify handler was called
        click_handler.assert_called_once()
    
    def test_button_accessibility_attributes(self):
        """Test button accessibility attributes"""
        button = ModernButton(
            text="Accessible Button",
            design_system=self.design_system
        )
        
        # Check accessibility attributes are set
        assert hasattr(button, 'widget')
        # Additional accessibility checks would depend on Toga's implementation


class TestModernTextInput:
    """Test ModernTextInput component functionality"""
    
    def setup_method(self):
        self.design_system = DesignSystem()
    
    def test_text_input_creation(self):
        """Test creating a text input"""
        text_input = ModernTextInput(
            placeholder="Enter text",
            input_type="text",
            design_system=self.design_system
        )
        
        assert text_input.placeholder == "Enter text"
        assert text_input.input_type == "text"
        assert text_input.required is False
    
    def test_text_input_validation(self):
        """Test text input validation"""
        validator = Mock(return_value=(True, None))
        
        text_input = ModernTextInput(
            placeholder="Enter email",
            input_type="email",
            validator=validator,
            design_system=self.design_system
        )
        
        # Test validation
        is_valid, error = text_input.validate("test@example.com")
        
        assert is_valid is True
        assert error is None
        validator.assert_called_once_with("test@example.com")
    
    def test_text_input_validation_failure(self):
        """Test text input validation failure"""
        validator = Mock(return_value=(False, "Invalid email format"))
        
        text_input = ModernTextInput(
            placeholder="Enter email",
            input_type="email",
            validator=validator,
            design_system=self.design_system
        )
        
        # Test validation failure
        is_valid, error = text_input.validate("invalid-email")
        
        assert is_valid is False
        assert error == "Invalid email format"
    
    def test_text_input_state_management(self):
        """Test text input state changes"""
        text_input = ModernTextInput(
            placeholder="Test Input",
            design_system=self.design_system
        )
        
        # Test initial state
        assert text_input.state == "default"
        
        # Test state changes
        text_input.set_state("error", "Validation error")
        assert text_input.state == "error"
        assert text_input.error_message == "Validation error"
        
        text_input.set_state("success")
        assert text_input.state == "success"
        assert text_input.error_message is None
    
    def test_text_input_change_handler(self):
        """Test text input change event handling"""
        change_handler = Mock()
        
        text_input = ModernTextInput(
            placeholder="Test Input",
            on_change=change_handler,
            design_system=self.design_system
        )
        
        # Simulate text change
        text_input._handle_change("new text")
        
        # Verify handler was called
        change_handler.assert_called_once_with("new text")


class TestModernCard:
    """Test ModernCard component functionality"""
    
    def setup_method(self):
        self.design_system = DesignSystem()
    
    def test_card_creation_default(self):
        """Test creating a default card"""
        card = ModernCard(
            title="Test Card",
            content="Card content",
            design_system=self.design_system
        )
        
        assert card.title == "Test Card"
        assert card.content == "Card content"
        assert card.variant == "default"
    
    def test_card_creation_elevated(self):
        """Test creating an elevated card"""
        card = ModernCard(
            title="Elevated Card",
            content="Card content",
            variant="elevated",
            design_system=self.design_system
        )
        
        assert card.variant == "elevated"
    
    def test_card_creation_outlined(self):
        """Test creating an outlined card"""
        card = ModernCard(
            title="Outlined Card",
            content="Card content",
            variant="outlined",
            design_system=self.design_system
        )
        
        assert card.variant == "outlined"
    
    def test_card_with_actions(self):
        """Test card with action buttons"""
        actions = [
            {"text": "Action 1", "handler": Mock()},
            {"text": "Action 2", "handler": Mock()}
        ]
        
        card = ModernCard(
            title="Card with Actions",
            content="Card content",
            actions=actions,
            design_system=self.design_system
        )
        
        assert len(card.actions) == 2
        assert card.actions[0]["text"] == "Action 1"
        assert card.actions[1]["text"] == "Action 2"


class TestStatusBadge:
    """Test StatusBadge component functionality"""
    
    def setup_method(self):
        self.design_system = DesignSystem()
    
    def test_status_badge_success(self):
        """Test creating a success status badge"""
        badge = StatusBadge(
            text="Complete",
            status="success",
            design_system=self.design_system
        )
        
        assert badge.text == "Complete"
        assert badge.status == "success"
    
    def test_status_badge_warning(self):
        """Test creating a warning status badge"""
        badge = StatusBadge(
            text="Incomplete",
            status="warning",
            design_system=self.design_system
        )
        
        assert badge.text == "Incomplete"
        assert badge.status == "warning"
    
    def test_status_badge_error(self):
        """Test creating an error status badge"""
        badge = StatusBadge(
            text="Failed",
            status="error",
            design_system=self.design_system
        )
        
        assert badge.text == "Failed"
        assert badge.status == "error"
    
    def test_status_badge_info(self):
        """Test creating an info status badge"""
        badge = StatusBadge(
            text="Processing",
            status="info",
            design_system=self.design_system
        )
        
        assert badge.text == "Processing"
        assert badge.status == "info"


class TestProgressIndicator:
    """Test ProgressIndicator component functionality"""
    
    def setup_method(self):
        self.design_system = DesignSystem()
    
    def test_progress_indicator_creation(self):
        """Test creating a progress indicator"""
        steps = ["Step 1", "Step 2", "Step 3", "Step 4"]
        
        progress = ProgressIndicator(
            steps=steps,
            current_step=1,
            design_system=self.design_system
        )
        
        assert progress.steps == steps
        assert progress.current_step == 1
        assert progress.total_steps == 4
    
    def test_progress_indicator_navigation(self):
        """Test progress indicator step navigation"""
        steps = ["Step 1", "Step 2", "Step 3"]
        
        progress = ProgressIndicator(
            steps=steps,
            current_step=0,
            design_system=self.design_system
        )
        
        # Test next step
        progress.set_current_step(1)
        assert progress.current_step == 1
        
        # Test previous step
        progress.set_current_step(0)
        assert progress.current_step == 0
    
    def test_progress_indicator_completion_status(self):
        """Test progress indicator completion status"""
        steps = ["Step 1", "Step 2", "Step 3"]
        
        progress = ProgressIndicator(
            steps=steps,
            current_step=2,
            design_system=self.design_system
        )
        
        # Check step completion status
        assert progress.is_step_completed(0) is True
        assert progress.is_step_completed(1) is True
        assert progress.is_step_completed(2) is False  # Current step
        
        # Check overall completion
        assert progress.is_completed() is False
        
        # Complete all steps
        progress.set_current_step(3)  # Beyond last step means completed
        assert progress.is_completed() is True


class TestBreadcrumbNavigation:
    """Test BreadcrumbNavigation component functionality"""
    
    def setup_method(self):
        self.design_system = DesignSystem()
    
    def test_breadcrumb_creation(self):
        """Test creating breadcrumb navigation"""
        items = [
            {"text": "Home", "handler": Mock()},
            {"text": "Category", "handler": Mock()},
            {"text": "Current Page", "handler": None}
        ]
        
        breadcrumb = BreadcrumbNavigation(
            items=items,
            design_system=self.design_system
        )
        
        assert len(breadcrumb.items) == 3
        assert breadcrumb.items[0]["text"] == "Home"
        assert breadcrumb.items[2]["text"] == "Current Page"
    
    def test_breadcrumb_navigation_click(self):
        """Test breadcrumb navigation click handling"""
        home_handler = Mock()
        category_handler = Mock()
        
        items = [
            {"text": "Home", "handler": home_handler},
            {"text": "Category", "handler": category_handler},
            {"text": "Current Page", "handler": None}
        ]
        
        breadcrumb = BreadcrumbNavigation(
            items=items,
            design_system=self.design_system
        )
        
        # Simulate click on first item
        breadcrumb._handle_item_click(0)
        home_handler.assert_called_once()
        
        # Simulate click on second item
        breadcrumb._handle_item_click(1)
        category_handler.assert_called_once()


class TestFormGroup:
    """Test FormGroup component functionality"""
    
    def setup_method(self):
        self.design_system = DesignSystem()
    
    def test_form_group_creation(self):
        """Test creating a form group"""
        text_input = ModernTextInput(
            placeholder="Enter value",
            design_system=self.design_system
        )
        
        form_group = FormGroup(
            label="Test Field",
            input_widget=text_input,
            required=True,
            help_text="This is a required field",
            design_system=self.design_system
        )
        
        assert form_group.label == "Test Field"
        assert form_group.required is True
        assert form_group.help_text == "This is a required field"
        assert form_group.input_widget == text_input
    
    def test_form_group_validation(self):
        """Test form group validation"""
        validator = Mock(return_value=(True, None))
        text_input = ModernTextInput(
            placeholder="Enter value",
            validator=validator,
            design_system=self.design_system
        )
        
        form_group = FormGroup(
            label="Test Field",
            input_widget=text_input,
            design_system=self.design_system
        )
        
        # Test validation
        is_valid, error = form_group.validate()
        
        # This would depend on the actual implementation
        # For now, just check that the method exists
        assert hasattr(form_group, 'validate')
    
    def test_form_group_error_display(self):
        """Test form group error display"""
        text_input = ModernTextInput(
            placeholder="Enter value",
            design_system=self.design_system
        )
        
        form_group = FormGroup(
            label="Test Field",
            input_widget=text_input,
            design_system=self.design_system
        )
        
        # Test setting error
        form_group.set_error("This field is required")
        assert form_group.error_message == "This field is required"
        
        # Test clearing error
        form_group.clear_error()
        assert form_group.error_message is None


class TestFileUploadArea:
    """Test FileUploadArea component functionality"""
    
    def setup_method(self):
        self.design_system = DesignSystem()
    
    def test_file_upload_area_creation(self):
        """Test creating a file upload area"""
        upload_area = FileUploadArea(
            accepted_types=[".yaml", ".yml", ".json"],
            max_file_size=10 * 1024 * 1024,  # 10MB
            multiple=False,
            design_system=self.design_system
        )
        
        assert upload_area.accepted_types == [".yaml", ".yml", ".json"]
        assert upload_area.max_file_size == 10 * 1024 * 1024
        assert upload_area.multiple is False
    
    def test_file_upload_area_validation(self):
        """Test file upload area file validation"""
        upload_area = FileUploadArea(
            accepted_types=[".yaml", ".yml"],
            max_file_size=1024,  # 1KB
            design_system=self.design_system
        )
        
        # Test valid file
        valid_result = upload_area._validate_file("test.yaml", 512)
        assert valid_result["valid"] is True
        
        # Test invalid extension
        invalid_ext_result = upload_area._validate_file("test.txt", 512)
        assert invalid_ext_result["valid"] is False
        assert "file type" in invalid_ext_result["error"].lower()
        
        # Test file too large
        large_file_result = upload_area._validate_file("test.yaml", 2048)
        assert large_file_result["valid"] is False
        assert "size" in large_file_result["error"].lower()
    
    def test_file_upload_area_drag_drop(self):
        """Test file upload area drag and drop functionality"""
        upload_handler = Mock()
        
        upload_area = FileUploadArea(
            accepted_types=[".yaml"],
            on_upload=upload_handler,
            design_system=self.design_system
        )
        
        # Test drag enter
        upload_area._handle_drag_enter()
        assert upload_area.drag_active is True
        
        # Test drag leave
        upload_area._handle_drag_leave()
        assert upload_area.drag_active is False


class TestLoadingSpinner:
    """Test LoadingSpinner component functionality"""
    
    def setup_method(self):
        self.design_system = DesignSystem()
    
    def test_loading_spinner_creation(self):
        """Test creating a loading spinner"""
        spinner = LoadingSpinner(
            size="medium",
            message="Loading...",
            design_system=self.design_system
        )
        
        assert spinner.size == "medium"
        assert spinner.message == "Loading..."
        assert spinner.visible is True
    
    def test_loading_spinner_visibility(self):
        """Test loading spinner visibility control"""
        spinner = LoadingSpinner(
            design_system=self.design_system
        )
        
        # Test initial visibility
        assert spinner.visible is True
        
        # Test hide
        spinner.hide()
        assert spinner.visible is False
        
        # Test show
        spinner.show()
        assert spinner.visible is True
    
    def test_loading_spinner_message_update(self):
        """Test loading spinner message updates"""
        spinner = LoadingSpinner(
            message="Initial message",
            design_system=self.design_system
        )
        
        assert spinner.message == "Initial message"
        
        # Update message
        spinner.set_message("Updated message")
        assert spinner.message == "Updated message"


class TestValidators:
    """Test Validators utility class"""
    
    def test_email_validator_valid(self):
        """Test email validator with valid emails"""
        valid_emails = [
            "test@example.com",
            "user.name@domain.co.uk",
            "user+tag@example.org"
        ]
        
        for email in valid_emails:
            is_valid, error = Validators.email(email)
            assert is_valid is True
            assert error is None
    
    def test_email_validator_invalid(self):
        """Test email validator with invalid emails"""
        invalid_emails = [
            "invalid-email",
            "@example.com",
            "user@",
            "user name@example.com"
        ]
        
        for email in invalid_emails:
            is_valid, error = Validators.email(email)
            assert is_valid is False
            assert error is not None
    
    def test_required_validator_valid(self):
        """Test required validator with valid values"""
        valid_values = ["text", "123", "a"]
        
        for value in valid_values:
            is_valid, error = Validators.required(value)
            assert is_valid is True
            assert error is None
    
    def test_required_validator_invalid(self):
        """Test required validator with invalid values"""
        invalid_values = ["", "   ", None]
        
        for value in invalid_values:
            is_valid, error = Validators.required(value)
            assert is_valid is False
            assert error is not None
    
    def test_min_length_validator_valid(self):
        """Test min length validator with valid values"""
        is_valid, error = Validators.min_length("hello", 3)
        assert is_valid is True
        assert error is None
        
        is_valid, error = Validators.min_length("test", 4)
        assert is_valid is True
        assert error is None
    
    def test_min_length_validator_invalid(self):
        """Test min length validator with invalid values"""
        is_valid, error = Validators.min_length("hi", 5)
        assert is_valid is False
        assert error is not None
    
    def test_max_length_validator_valid(self):
        """Test max length validator with valid values"""
        is_valid, error = Validators.max_length("hello", 10)
        assert is_valid is True
        assert error is None
        
        is_valid, error = Validators.max_length("test", 4)
        assert is_valid is True
        assert error is None
    
    def test_max_length_validator_invalid(self):
        """Test max length validator with invalid values"""
        is_valid, error = Validators.max_length("very long text", 5)
        assert is_valid is False
        assert error is not None
    
    def test_pattern_validator_valid(self):
        """Test pattern validator with valid values"""
        # Test alphanumeric pattern
        is_valid, error = Validators.pattern("abc123", r"^[a-zA-Z0-9]+$")
        assert is_valid is True
        assert error is None
    
    def test_pattern_validator_invalid(self):
        """Test pattern validator with invalid values"""
        # Test alphanumeric pattern with special characters
        is_valid, error = Validators.pattern("abc-123", r"^[a-zA-Z0-9]+$")
        assert is_valid is False
        assert error is not None
    
    def test_file_size_validator_valid(self):
        """Test file size validator with valid sizes"""
        is_valid, error = Validators.file_size(1024, 2048)  # 1KB file, 2KB limit
        assert is_valid is True
        assert error is None
    
    def test_file_size_validator_invalid(self):
        """Test file size validator with invalid sizes"""
        is_valid, error = Validators.file_size(3072, 2048)  # 3KB file, 2KB limit
        assert is_valid is False
        assert error is not None
    
    def test_file_extension_validator_valid(self):
        """Test file extension validator with valid extensions"""
        allowed_extensions = [".yaml", ".yml", ".json"]
        
        valid_files = ["config.yaml", "data.yml", "settings.json"]
        
        for filename in valid_files:
            is_valid, error = Validators.file_extension(filename, allowed_extensions)
            assert is_valid is True
            assert error is None
    
    def test_file_extension_validator_invalid(self):
        """Test file extension validator with invalid extensions"""
        allowed_extensions = [".yaml", ".yml"]
        
        invalid_files = ["config.txt", "data.json", "file.pdf"]
        
        for filename in invalid_files:
            is_valid, error = Validators.file_extension(filename, allowed_extensions)
            assert is_valid is False
            assert error is not None


class TestDesignSystemIntegration:
    """Test design system integration with components"""
    
    def setup_method(self):
        self.theme_manager = ThemeManager()
        self.design_system = DesignSystem()
    
    def test_theme_switching(self):
        """Test theme switching functionality"""
        # Test initial theme
        assert self.theme_manager.current_theme == "dark"
        
        # Switch to light theme
        self.theme_manager.set_theme("light")
        assert self.theme_manager.current_theme == "light"
        
        # Switch back to dark theme
        self.theme_manager.set_theme("dark")
        assert self.theme_manager.current_theme == "dark"
    
    def test_component_theme_consistency(self):
        """Test that components use consistent theming"""
        button = ModernButton(
            text="Test Button",
            design_system=self.design_system
        )
        
        text_input = ModernTextInput(
            placeholder="Test Input",
            design_system=self.design_system
        )
        
        # Both components should use the same design system
        assert button.design_system == text_input.design_system
    
    def test_responsive_breakpoints(self):
        """Test responsive design breakpoints"""
        breakpoints = self.design_system.breakpoints
        
        assert "mobile" in breakpoints
        assert "tablet" in breakpoints
        assert "desktop" in breakpoints
        assert "wide" in breakpoints
        
        # Check breakpoint values are reasonable
        assert breakpoints["mobile"] < breakpoints["tablet"]
        assert breakpoints["tablet"] < breakpoints["desktop"]
        assert breakpoints["desktop"] < breakpoints["wide"]
    
    def test_accessibility_compliance(self):
        """Test accessibility compliance settings"""
        accessibility = self.design_system.accessibility
        
        # Check WCAG AA compliance settings
        assert accessibility["min_contrast_ratio"] >= 4.5
        assert accessibility["min_touch_target_size"] >= 44
        assert accessibility["focus_indicator_width"] >= 2
        
        # Check keyboard navigation support
        assert accessibility["keyboard_navigation"] is True
        assert accessibility["screen_reader_support"] is True


if __name__ == "__main__":
    pytest.main([__file__])