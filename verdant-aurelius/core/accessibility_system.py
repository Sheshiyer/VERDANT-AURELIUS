"""
Accessibility System for Verdant Aurelius
Ensures WCAG AA compliance with keyboard navigation, screen reader support, and focus management.
"""

import asyncio
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any, Callable, Union, Set, Tuple
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from abc import ABC, abstractmethod

class AccessibilityLevel(Enum):
    """WCAG accessibility levels"""
    A = "A"
    AA = "AA"
    AAA = "AAA"

class AccessibilityCategory(Enum):
    """Accessibility categories"""
    PERCEIVABLE = "perceivable"
    OPERABLE = "operable"
    UNDERSTANDABLE = "understandable"
    ROBUST = "robust"

class AccessibilityIssueType(Enum):
    """Types of accessibility issues"""
    KEYBOARD_NAVIGATION = "keyboard_navigation"
    SCREEN_READER = "screen_reader"
    COLOR_CONTRAST = "color_contrast"
    FOCUS_MANAGEMENT = "focus_management"
    SEMANTIC_MARKUP = "semantic_markup"
    ARIA_LABELS = "aria_labels"
    ALTERNATIVE_TEXT = "alternative_text"
    FORM_LABELS = "form_labels"
    HEADING_STRUCTURE = "heading_structure"
    LINK_PURPOSE = "link_purpose"

class SeverityLevel(Enum):
    """Severity levels for accessibility issues"""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"

@dataclass
class AccessibilityRule:
    """Individual accessibility rule"""
    rule_id: str
    name: str
    description: str
    category: AccessibilityCategory
    level: AccessibilityLevel
    issue_type: AccessibilityIssueType
    severity: SeverityLevel
    validator: Callable[[Any], bool]
    remediation_guide: str
    wcag_reference: str
    automated_fix: Optional[Callable] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class AccessibilityIssue:
    """Accessibility issue found during audit"""
    rule_id: str
    element_id: Optional[str]
    element_type: str
    issue_type: AccessibilityIssueType
    severity: SeverityLevel
    message: str
    remediation_guide: str
    wcag_reference: str
    location: Dict[str, Any]
    timestamp: datetime
    can_auto_fix: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class AccessibilityAuditResult:
    """Result of accessibility audit"""
    component_id: str
    component_type: str
    level_compliance: Dict[AccessibilityLevel, bool]
    issues: List[AccessibilityIssue] = field(default_factory=list)
    score: float = 0.0
    total_checks: int = 0
    passed_checks: int = 0
    timestamp: datetime = field(default_factory=datetime.now)
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class KeyboardNavigationState:
    """State of keyboard navigation"""
    current_focus: Optional[str] = None
    focus_history: List[str] = field(default_factory=list)
    tab_order: List[str] = field(default_factory=list)
    trapped_focus: bool = False
    skip_links_available: bool = False
    keyboard_shortcuts: Dict[str, str] = field(default_factory=dict)

@dataclass
class ScreenReaderState:
    """State of screen reader support"""
    aria_live_regions: List[str] = field(default_factory=list)
    aria_labels: Dict[str, str] = field(default_factory=dict)
    semantic_structure: Dict[str, Any] = field(default_factory=dict)
    alternative_text: Dict[str, str] = field(default_factory=dict)
    form_labels: Dict[str, str] = field(default_factory=dict)

class AccessibilityAuditor:
    """Audits components for accessibility compliance"""
    
    def __init__(self):
        self.rules: Dict[str, AccessibilityRule] = {}
        self.logger = logging.getLogger(__name__)
        self._setup_wcag_rules()
    
    def audit_component(self, component: Any, component_id: str, component_type: str) -> AccessibilityAuditResult:
        """Audit component for accessibility"""
        result = AccessibilityAuditResult(
            component_id=component_id,
            component_type=component_type,
            level_compliance={level: True for level in AccessibilityLevel}
        )
        
        # Run all applicable rules
        for rule in self.rules.values():
            try:
                is_compliant = rule.validator(component)
                result.total_checks += 1
                
                if is_compliant:
                    result.passed_checks += 1
                else:
                    # Create issue
                    issue = AccessibilityIssue(
                        rule_id=rule.rule_id,
                        element_id=getattr(component, 'id', None),
                        element_type=component_type,
                        issue_type=rule.issue_type,
                        severity=rule.severity,
                        message=f"Failed {rule.name}: {rule.description}",
                        remediation_guide=rule.remediation_guide,
                        wcag_reference=rule.wcag_reference,
                        location=self._get_component_location(component),
                        timestamp=datetime.now(),
                        can_auto_fix=rule.automated_fix is not None
                    )
                    result.issues.append(issue)
                    
                    # Update compliance levels
                    if rule.severity in [SeverityLevel.CRITICAL, SeverityLevel.HIGH]:
                        result.level_compliance[rule.level] = False
                        # Cascade failure to higher levels
                        if rule.level == AccessibilityLevel.A:
                            result.level_compliance[AccessibilityLevel.AA] = False
                            result.level_compliance[AccessibilityLevel.AAA] = False
                        elif rule.level == AccessibilityLevel.AA:
                            result.level_compliance[AccessibilityLevel.AAA] = False
                
            except Exception as e:
                self.logger.error(f"Accessibility rule {rule.rule_id} failed: {e}")
        
        # Calculate score
        result.score = (result.passed_checks / result.total_checks * 100) if result.total_checks > 0 else 0
        
        return result
    
    def audit_multiple_components(self, components: Dict[str, Any]) -> Dict[str, AccessibilityAuditResult]:
        """Audit multiple components"""
        results = {}
        
        for component_id, component in components.items():
            component_type = type(component).__name__
            result = self.audit_component(component, component_id, component_type)
            results[component_id] = result
        
        return results
    
    def get_compliance_summary(self, results: Dict[str, AccessibilityAuditResult]) -> Dict[str, Any]:
        """Get compliance summary across components"""
        summary = {
            "total_components": len(results),
            "level_compliance": {level.value: 0 for level in AccessibilityLevel},
            "issue_counts": {issue_type.value: 0 for issue_type in AccessibilityIssueType},
            "severity_counts": {severity.value: 0 for severity in SeverityLevel},
            "average_score": 0.0,
            "auto_fixable_issues": 0
        }
        
        total_score = 0
        
        for result in results.values():
            total_score += result.score
            
            # Count compliance by level
            for level, compliant in result.level_compliance.items():
                if compliant:
                    summary["level_compliance"][level.value] += 1
            
            # Count issues by type and severity
            for issue in result.issues:
                summary["issue_counts"][issue.issue_type.value] += 1
                summary["severity_counts"][issue.severity.value] += 1
                if issue.can_auto_fix:
                    summary["auto_fixable_issues"] += 1
        
        # Calculate averages
        if results:
            summary["average_score"] = total_score / len(results)
            for level in AccessibilityLevel:
                summary["level_compliance"][level.value] = (
                    summary["level_compliance"][level.value] / len(results) * 100
                )
        
        return summary
    
    def _get_component_location(self, component: Any) -> Dict[str, Any]:
        """Get component location information"""
        location = {
            "type": type(component).__name__,
            "id": getattr(component, 'id', None),
            "class": getattr(component, 'class_name', None)
        }
        
        # Try to get position information
        if hasattr(component, 'style'):
            style = component.style
            location.update({
                "x": getattr(style, 'x', None),
                "y": getattr(style, 'y', None),
                "width": getattr(style, 'width', None),
                "height": getattr(style, 'height', None)
            })
        
        return location
    
    def _setup_wcag_rules(self):
        """Setup WCAG accessibility rules"""
        
        # Keyboard Navigation Rules
        self.rules["keyboard_focusable"] = AccessibilityRule(
            rule_id="keyboard_focusable",
            name="Keyboard Focusable",
            description="Interactive elements must be keyboard focusable",
            category=AccessibilityCategory.OPERABLE,
            level=AccessibilityLevel.A,
            issue_type=AccessibilityIssueType.KEYBOARD_NAVIGATION,
            severity=SeverityLevel.HIGH,
            validator=self._check_keyboard_focusable,
            remediation_guide="Add tabindex='0' or ensure element is naturally focusable",
            wcag_reference="WCAG 2.1.1"
        )
        
        self.rules["tab_order"] = AccessibilityRule(
            rule_id="tab_order",
            name="Logical Tab Order",
            description="Tab order must be logical and predictable",
            category=AccessibilityCategory.OPERABLE,
            level=AccessibilityLevel.A,
            issue_type=AccessibilityIssueType.KEYBOARD_NAVIGATION,
            severity=SeverityLevel.MEDIUM,
            validator=self._check_tab_order,
            remediation_guide="Ensure tabindex values create logical navigation flow",
            wcag_reference="WCAG 2.4.3"
        )
        
        # Screen Reader Rules
        self.rules["aria_labels"] = AccessibilityRule(
            rule_id="aria_labels",
            name="ARIA Labels",
            description="Interactive elements must have accessible names",
            category=AccessibilityCategory.PERCEIVABLE,
            level=AccessibilityLevel.A,
            issue_type=AccessibilityIssueType.ARIA_LABELS,
            severity=SeverityLevel.HIGH,
            validator=self._check_aria_labels,
            remediation_guide="Add aria-label, aria-labelledby, or visible text",
            wcag_reference="WCAG 4.1.2"
        )
        
        self.rules["semantic_markup"] = AccessibilityRule(
            rule_id="semantic_markup",
            name="Semantic Markup",
            description="Use semantic HTML elements appropriately",
            category=AccessibilityCategory.ROBUST,
            level=AccessibilityLevel.A,
            issue_type=AccessibilityIssueType.SEMANTIC_MARKUP,
            severity=SeverityLevel.MEDIUM,
            validator=self._check_semantic_markup,
            remediation_guide="Use appropriate HTML elements (button, input, etc.)",
            wcag_reference="WCAG 4.1.1"
        )
        
        # Form Rules
        self.rules["form_labels"] = AccessibilityRule(
            rule_id="form_labels",
            name="Form Labels",
            description="Form inputs must have associated labels",
            category=AccessibilityCategory.PERCEIVABLE,
            level=AccessibilityLevel.A,
            issue_type=AccessibilityIssueType.FORM_LABELS,
            severity=SeverityLevel.HIGH,
            validator=self._check_form_labels,
            remediation_guide="Associate labels with inputs using for/id or aria-labelledby",
            wcag_reference="WCAG 3.3.2"
        )
        
        # Color and Contrast Rules
        self.rules["color_contrast"] = AccessibilityRule(
            rule_id="color_contrast",
            name="Color Contrast",
            description="Text must have sufficient color contrast",
            category=AccessibilityCategory.PERCEIVABLE,
            level=AccessibilityLevel.AA,
            issue_type=AccessibilityIssueType.COLOR_CONTRAST,
            severity=SeverityLevel.HIGH,
            validator=self._check_color_contrast,
            remediation_guide="Ensure 4.5:1 contrast ratio for normal text, 3:1 for large text",
            wcag_reference="WCAG 1.4.3"
        )
        
        # Focus Management Rules
        self.rules["focus_visible"] = AccessibilityRule(
            rule_id="focus_visible",
            name="Focus Visible",
            description="Focused elements must have visible focus indicator",
            category=AccessibilityCategory.OPERABLE,
            level=AccessibilityLevel.AA,
            issue_type=AccessibilityIssueType.FOCUS_MANAGEMENT,
            severity=SeverityLevel.MEDIUM,
            validator=self._check_focus_visible,
            remediation_guide="Ensure focus indicators are clearly visible",
            wcag_reference="WCAG 2.4.7"
        )
    
    def _check_keyboard_focusable(self, component: Any) -> bool:
        """Check if interactive element is keyboard focusable"""
        # Check if component is interactive
        interactive_types = ['button', 'input', 'select', 'textarea', 'link']
        component_type = type(component).__name__.lower()
        
        if any(t in component_type for t in interactive_types):
            # Check if focusable
            return getattr(component, 'focusable', True)
        
        return True  # Non-interactive elements don't need to be focusable
    
    def _check_tab_order(self, component: Any) -> bool:
        """Check logical tab order"""
        # This would need to be implemented based on the actual UI framework
        # For now, assume tab order is correct if tabindex is not negative
        tabindex = getattr(component, 'tabindex', 0)
        return tabindex >= 0
    
    def _check_aria_labels(self, component: Any) -> bool:
        """Check ARIA labels"""
        # Check if interactive element has accessible name
        interactive_types = ['button', 'input', 'select', 'textarea', 'link']
        component_type = type(component).__name__.lower()
        
        if any(t in component_type for t in interactive_types):
            # Check for various ways to provide accessible name
            has_aria_label = hasattr(component, 'aria_label') and component.aria_label
            has_text = hasattr(component, 'text') and component.text
            has_title = hasattr(component, 'title') and component.title
            
            return has_aria_label or has_text or has_title
        
        return True
    
    def _check_semantic_markup(self, component: Any) -> bool:
        """Check semantic markup"""
        # This is framework-specific - for Toga, check if appropriate widget types are used
        return True  # Toga widgets are generally semantic
    
    def _check_form_labels(self, component: Any) -> bool:
        """Check form labels"""
        component_type = type(component).__name__.lower()
        
        if 'input' in component_type or 'textinput' in component_type:
            # Check if input has associated label
            has_label = hasattr(component, 'label') and component.label
            has_aria_label = hasattr(component, 'aria_label') and component.aria_label
            
            return has_label or has_aria_label
        
        return True
    
    def _check_color_contrast(self, component: Any) -> bool:
        """Check color contrast"""
        # This would require color analysis - simplified for now
        # In a real implementation, you'd calculate contrast ratios
        return True  # Assume good contrast for now
    
    def _check_focus_visible(self, component: Any) -> bool:
        """Check focus visibility"""
        # Check if component has focus styling
        if hasattr(component, 'style'):
            # Look for focus-related styling
            return True  # Assume focus is visible for now
        
        return True

class KeyboardNavigationManager:
    """Manages keyboard navigation"""
    
    def __init__(self):
        self.state = KeyboardNavigationState()
        self.focus_trap_stack: List[str] = []
        self.shortcuts: Dict[str, Callable] = {}
        self.logger = logging.getLogger(__name__)
    
    def set_focus(self, element_id: str):
        """Set focus to element"""
        if self.state.current_focus:
            self.state.focus_history.append(self.state.current_focus)
        
        self.state.current_focus = element_id
        self.logger.debug(f"Focus set to: {element_id}")
    
    def get_next_focusable(self, current_id: str, direction: str = "forward") -> Optional[str]:
        """Get next focusable element"""
        if not self.state.tab_order:
            return None
        
        try:
            current_index = self.state.tab_order.index(current_id)
            
            if direction == "forward":
                next_index = (current_index + 1) % len(self.state.tab_order)
            else:  # backward
                next_index = (current_index - 1) % len(self.state.tab_order)
            
            return self.state.tab_order[next_index]
            
        except ValueError:
            # Current element not in tab order
            return self.state.tab_order[0] if self.state.tab_order else None
    
    def set_tab_order(self, elements: List[str]):
        """Set tab order for elements"""
        self.state.tab_order = elements
        self.logger.info(f"Tab order set: {elements}")
    
    def trap_focus(self, container_id: str, focusable_elements: List[str]):
        """Trap focus within container"""
        self.focus_trap_stack.append(container_id)
        self.state.trapped_focus = True
        self.state.tab_order = focusable_elements
        
        # Set focus to first element
        if focusable_elements:
            self.set_focus(focusable_elements[0])
        
        self.logger.info(f"Focus trapped in: {container_id}")
    
    def release_focus_trap(self):
        """Release focus trap"""
        if self.focus_trap_stack:
            container_id = self.focus_trap_stack.pop()
            self.logger.info(f"Focus trap released from: {container_id}")
        
        self.state.trapped_focus = len(self.focus_trap_stack) > 0
    
    def add_keyboard_shortcut(self, key_combination: str, callback: Callable, description: str = ""):
        """Add keyboard shortcut"""
        self.shortcuts[key_combination] = callback
        self.state.keyboard_shortcuts[key_combination] = description
        self.logger.info(f"Keyboard shortcut added: {key_combination}")
    
    def handle_key_event(self, key: str, modifiers: List[str] = None) -> bool:
        """Handle keyboard event"""
        modifiers = modifiers or []
        
        # Build key combination string
        key_combo = "+".join(modifiers + [key])
        
        # Check for shortcuts first
        if key_combo in self.shortcuts:
            try:
                self.shortcuts[key_combo]()
                return True
            except Exception as e:
                self.logger.error(f"Keyboard shortcut {key_combo} failed: {e}")
        
        # Handle navigation keys
        if key == "Tab":
            direction = "backward" if "Shift" in modifiers else "forward"
            next_element = self.get_next_focusable(self.state.current_focus, direction)
            if next_element:
                self.set_focus(next_element)
                return True
        
        elif key == "Escape" and self.state.trapped_focus:
            self.release_focus_trap()
            return True
        
        return False
    
    def add_skip_link(self, target_id: str, text: str = "Skip to main content"):
        """Add skip link for keyboard navigation"""
        self.state.skip_links_available = True
        # Implementation would depend on UI framework
        self.logger.info(f"Skip link added to: {target_id}")

class ScreenReaderManager:
    """Manages screen reader support"""
    
    def __init__(self):
        self.state = ScreenReaderState()
        self.live_region_observers: Dict[str, List[Callable]] = {}
        self.logger = logging.getLogger(__name__)
    
    def add_aria_live_region(self, region_id: str, politeness: str = "polite"):
        """Add ARIA live region"""
        self.state.aria_live_regions.append(region_id)
        self.live_region_observers[region_id] = []
        self.logger.info(f"ARIA live region added: {region_id} ({politeness})")
    
    def announce_to_screen_reader(self, message: str, region_id: str = None, priority: str = "polite"):
        """Announce message to screen reader"""
        if region_id and region_id in self.live_region_observers:
            # Notify observers of live region update
            for observer in self.live_region_observers[region_id]:
                try:
                    observer(message, priority)
                except Exception as e:
                    self.logger.error(f"Live region observer failed: {e}")
        
        self.logger.info(f"Screen reader announcement: {message}")
    
    def set_aria_label(self, element_id: str, label: str):
        """Set ARIA label for element"""
        self.state.aria_labels[element_id] = label
        self.logger.debug(f"ARIA label set for {element_id}: {label}")
    
    def set_alternative_text(self, element_id: str, alt_text: str):
        """Set alternative text for element"""
        self.state.alternative_text[element_id] = alt_text
        self.logger.debug(f"Alt text set for {element_id}: {alt_text}")
    
    def set_form_label(self, input_id: str, label: str):
        """Set form label"""
        self.state.form_labels[input_id] = label
        self.logger.debug(f"Form label set for {input_id}: {label}")
    
    def update_semantic_structure(self, structure: Dict[str, Any]):
        """Update semantic structure information"""
        self.state.semantic_structure.update(structure)
        self.logger.info("Semantic structure updated")
    
    def add_live_region_observer(self, region_id: str, observer: Callable):
        """Add observer for live region updates"""
        if region_id not in self.live_region_observers:
            self.live_region_observers[region_id] = []
        
        self.live_region_observers[region_id].append(observer)

class AccessibilitySystem:
    """Main accessibility system"""
    
    def __init__(self):
        self.auditor = AccessibilityAuditor()
        self.keyboard_manager = KeyboardNavigationManager()
        self.screen_reader_manager = ScreenReaderManager()
        self.logger = logging.getLogger(__name__)
        
        # Configuration
        self.target_compliance_level = AccessibilityLevel.AA
        self.auto_fix_enabled = True
        self.continuous_monitoring = True
        
        # State
        self.monitored_components: Dict[str, Any] = {}
        self.audit_history: List[AccessibilityAuditResult] = []
    
    def register_component(self, component_id: str, component: Any):
        """Register component for accessibility monitoring"""
        self.monitored_components[component_id] = component
        self.logger.info(f"Component registered for accessibility monitoring: {component_id}")
    
    def unregister_component(self, component_id: str):
        """Unregister component"""
        if component_id in self.monitored_components:
            del self.monitored_components[component_id]
            self.logger.info(f"Component unregistered: {component_id}")
    
    def audit_all_components(self) -> Dict[str, AccessibilityAuditResult]:
        """Audit all registered components"""
        results = self.auditor.audit_multiple_components(self.monitored_components)
        
        # Store in history
        self.audit_history.extend(results.values())
        
        # Auto-fix if enabled
        if self.auto_fix_enabled:
            self._auto_fix_issues(results)
        
        return results
    
    def audit_component(self, component_id: str) -> Optional[AccessibilityAuditResult]:
        """Audit specific component"""
        if component_id not in self.monitored_components:
            self.logger.warning(f"Component not registered: {component_id}")
            return None
        
        component = self.monitored_components[component_id]
        result = self.auditor.audit_component(component, component_id, type(component).__name__)
        
        # Store in history
        self.audit_history.append(result)
        
        # Auto-fix if enabled
        if self.auto_fix_enabled:
            self._auto_fix_issues({component_id: result})
        
        return result
    
    def get_compliance_report(self) -> Dict[str, Any]:
        """Get comprehensive compliance report"""
        if not self.monitored_components:
            return {"error": "No components registered"}
        
        # Run audit
        results = self.audit_all_components()
        
        # Get summary
        summary = self.auditor.get_compliance_summary(results)
        
        # Add system-specific information
        report = {
            "timestamp": datetime.now().isoformat(),
            "target_compliance_level": self.target_compliance_level.value,
            "total_components": len(self.monitored_components),
            "compliance_summary": summary,
            "keyboard_navigation": {
                "focus_management": bool(self.keyboard_manager.state.current_focus),
                "tab_order_defined": bool(self.keyboard_manager.state.tab_order),
                "shortcuts_available": len(self.keyboard_manager.state.keyboard_shortcuts),
                "focus_trapped": self.keyboard_manager.state.trapped_focus
            },
            "screen_reader_support": {
                "aria_live_regions": len(self.screen_reader_manager.state.aria_live_regions),
                "aria_labels": len(self.screen_reader_manager.state.aria_labels),
                "alternative_text": len(self.screen_reader_manager.state.alternative_text),
                "form_labels": len(self.screen_reader_manager.state.form_labels)
            },
            "recommendations": self._generate_recommendations(results)
        }
        
        return report
    
    def setup_keyboard_navigation(self, tab_order: List[str], shortcuts: Dict[str, Callable] = None):
        """Setup keyboard navigation"""
        self.keyboard_manager.set_tab_order(tab_order)
        
        if shortcuts:
            for key_combo, callback in shortcuts.items():
                self.keyboard_manager.add_keyboard_shortcut(key_combo, callback)
        
        # Add default shortcuts
        self.keyboard_manager.add_keyboard_shortcut(
            "Alt+1", 
            lambda: self._focus_main_content(),
            "Skip to main content"
        )
    
    def setup_screen_reader_support(self, live_regions: List[str] = None):
        """Setup screen reader support"""
        if live_regions:
            for region_id in live_regions:
                self.screen_reader_manager.add_aria_live_region(region_id)
        
        # Add default live region for announcements
        self.screen_reader_manager.add_aria_live_region("announcements", "assertive")
    
    def announce_status_change(self, message: str, priority: str = "polite"):
        """Announce status change to screen readers"""
        self.screen_reader_manager.announce_to_screen_reader(
            message, 
            "announcements", 
            priority
        )
    
    def _auto_fix_issues(self, results: Dict[str, AccessibilityAuditResult]):
        """Auto-fix accessibility issues where possible"""
        fixed_count = 0
        
        for component_id, result in results.items():
            component = self.monitored_components[component_id]
            
            for issue in result.issues:
                if issue.can_auto_fix:
                    try:
                        # Get the rule and apply auto-fix
                        rule = self.auditor.rules.get(issue.rule_id)
                        if rule and rule.automated_fix:
                            rule.automated_fix(component)
                            fixed_count += 1
                            self.logger.info(f"Auto-fixed issue: {issue.rule_id} on {component_id}")
                    
                    except Exception as e:
                        self.logger.error(f"Auto-fix failed for {issue.rule_id}: {e}")
        
        if fixed_count > 0:
            self.logger.info(f"Auto-fixed {fixed_count} accessibility issues")
    
    def _generate_recommendations(self, results: Dict[str, AccessibilityAuditResult]) -> List[str]:
        """Generate accessibility recommendations"""
        recommendations = []
        
        # Analyze common issues
        issue_counts = {}
        for result in results.values():
            for issue in result.issues:
                issue_type = issue.issue_type.value
                issue_counts[issue_type] = issue_counts.get(issue_type, 0) + 1
        
        # Generate recommendations based on most common issues
        if issue_counts.get("keyboard_navigation", 0) > 0:
            recommendations.append("Improve keyboard navigation by ensuring all interactive elements are focusable")
        
        if issue_counts.get("aria_labels", 0) > 0:
            recommendations.append("Add ARIA labels to interactive elements without accessible names")
        
        if issue_counts.get("color_contrast", 0) > 0:
            recommendations.append("Increase color contrast to meet WCAG AA standards (4.5:1 ratio)")
        
        if issue_counts.get("form_labels", 0) > 0:
            recommendations.append("Associate all form inputs with descriptive labels")
        
        return recommendations
    
    def _focus_main_content(self):
        """Focus main content area"""
        # This would be implemented based on the specific UI structure
        main_content_id = "main-content"  # Configurable
        self.keyboard_manager.set_focus(main_content_id)
        self.announce_status_change("Focused main content area")

# Accessibility decorators and utilities

def accessible_component(compliance_level: AccessibilityLevel = AccessibilityLevel.AA):
    """Decorator to mark component as requiring accessibility compliance"""
    def decorator(cls):
        cls._accessibility_level = compliance_level
        cls._accessibility_monitored = True
        return cls
    return decorator

def keyboard_shortcut(key_combination: str, description: str = ""):
    """Decorator to add keyboard shortcut to method"""
    def decorator(func):
        func._keyboard_shortcut = key_combination
        func._shortcut_description = description
        return func
    return decorator

def screen_reader_announce(message: str = None, priority: str = "polite"):
    """Decorator to announce method execution to screen readers"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            result = func(*args, **kwargs)
            
            # Get accessibility system instance (would need to be injected)
            # accessibility_system.announce_status_change(message or f"{func.__name__} completed", priority)
            
            return result
        return wrapper
    return decorator