"""
Verdant Aurelius - Content Manufacturing Pipeline
Main Application Entry Point

This is the primary entry point for the Verdant Aurelius application,
integrating all components for brand pipeline creation and management.
"""

import sys
import asyncio
import logging
from pathlib import Path
from typing import Optional

# Import core components
from core.brand_manager import BrandManager
from core.error_processor import ErrorProcessor
from ui.workflows.brand_workflow import BrandWorkflowManager
from ui.styles.design_system import ThemeManager
from utils.file_validator import FileValidator
from utils.yaml_processor import YAMLProcessor

# Import UI components
try:
    import toga
    from toga.style import Pack
    from toga.style.pack import COLUMN, ROW
    TOGA_AVAILABLE = True
except ImportError:
    TOGA_AVAILABLE = False
    print("Warning: Toga not available. Running in CLI mode.")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('verdant_aurelius.log'),
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


class VerdantAureliusApp:
    """
    Main application class for Verdant Aurelius
    Coordinates all components and manages application lifecycle
    """
    
    def __init__(self):
        """Initialize the application"""
        self.app_name = "Verdant Aurelius"
        self.version = "1.0.0"
        
        # Initialize core components
        self.brand_manager = None
        self.error_processor = None
        self.workflow_manager = None
        self.theme_manager = None
        self.file_validator = None
        self.yaml_processor = None
        
        # UI components
        self.main_window = None
        self.current_view = None
        
        # Application state
        self.is_initialized = False
        self.current_brand = None
        
        logger.info(f"Initializing {self.app_name} v{self.version}")
    
    async def initialize(self):
        """Initialize all application components"""
        try:
            logger.info("Initializing application components...")
            
            # Initialize core components
            self.brand_manager = BrandManager()
            self.error_processor = ErrorProcessor()
            self.file_validator = FileValidator()
            self.yaml_processor = YAMLProcessor()
            self.theme_manager = ThemeManager()
            
            # Initialize workflow manager
            self.workflow_manager = BrandWorkflowManager(
                brand_manager=self.brand_manager,
                error_processor=self.error_processor
            )
            
            # Set up application directories
            await self._setup_directories()
            
            # Load configuration
            await self._load_configuration()
            
            self.is_initialized = True
            logger.info("Application initialization completed successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize application: {e}")
            self.error_processor.process_error(e, {"context": "application_initialization"})
            raise
    
    async def _setup_directories(self):
        """Set up required application directories"""
        directories = [
            Path("brands"),
            Path("config"),
            Path("templates"),
            Path("outputs"),
            Path("logs"),
            Path("backups")
        ]
        
        for directory in directories:
            directory.mkdir(exist_ok=True)
            logger.debug(f"Ensured directory exists: {directory}")
    
    async def _load_configuration(self):
        """Load application configuration"""
        config_files = [
            Path("config/variable-mapping.yaml"),
            Path("config/agent-execution-manifest.yaml"),
            Path("config/guardrails.yaml")
        ]
        
        for config_file in config_files:
            if config_file.exists():
                try:
                    config_data = self.yaml_processor.load_yaml(config_file)
                    logger.info(f"Loaded configuration: {config_file}")
                except Exception as e:
                    logger.warning(f"Failed to load configuration {config_file}: {e}")
            else:
                logger.warning(f"Configuration file not found: {config_file}")
    
    def run_gui(self):
        """Run the GUI application"""
        if not TOGA_AVAILABLE:
            logger.error("Toga not available. Cannot run GUI mode.")
            return self.run_cli()
        
        try:
            app = VerdantAureliusGUI(self)
            app.main_loop()
        except Exception as e:
            logger.error(f"GUI application failed: {e}")
            self.error_processor.process_error(e, {"context": "gui_application"})
            return 1
    
    def run_cli(self):
        """Run the CLI application"""
        try:
            cli = VerdantAureliusCLI(self)
            return asyncio.run(cli.run())
        except Exception as e:
            logger.error(f"CLI application failed: {e}")
            self.error_processor.process_error(e, {"context": "cli_application"})
            return 1
    
    async def create_brand(self, brand_name: str, **kwargs):
        """Create a new brand"""
        if not self.is_initialized:
            await self.initialize()
        
        try:
            brand = await self.brand_manager.create_brand(brand_name, **kwargs)
            self.current_brand = brand
            logger.info(f"Created brand: {brand_name}")
            return brand
        except Exception as e:
            logger.error(f"Failed to create brand {brand_name}: {e}")
            self.error_processor.process_error(e, {"context": "brand_creation", "brand_name": brand_name})
            raise
    
    async def load_brand(self, brand_name: str):
        """Load an existing brand"""
        if not self.is_initialized:
            await self.initialize()
        
        try:
            brand = await self.brand_manager.get_brand(brand_name)
            self.current_brand = brand
            logger.info(f"Loaded brand: {brand_name}")
            return brand
        except Exception as e:
            logger.error(f"Failed to load brand {brand_name}: {e}")
            self.error_processor.process_error(e, {"context": "brand_loading", "brand_name": brand_name})
            raise
    
    async def run_pipeline_stage(self, stage_number: int, **kwargs):
        """Run a specific pipeline stage"""
        if not self.current_brand:
            raise ValueError("No brand selected. Please create or load a brand first.")
        
        try:
            result = await self.workflow_manager.execute_stage(stage_number, **kwargs)
            logger.info(f"Completed pipeline stage {stage_number}")
            return result
        except Exception as e:
            logger.error(f"Failed to run pipeline stage {stage_number}: {e}")
            self.error_processor.process_error(e, {
                "context": "pipeline_execution",
                "stage": stage_number,
                "brand": self.current_brand.name if self.current_brand else None
            })
            raise
    
    def get_application_status(self):
        """Get current application status"""
        return {
            "initialized": self.is_initialized,
            "current_brand": self.current_brand.name if self.current_brand else None,
            "version": self.version,
            "components": {
                "brand_manager": self.brand_manager is not None,
                "workflow_manager": self.workflow_manager is not None,
                "error_processor": self.error_processor is not None,
                "file_validator": self.file_validator is not None,
                "yaml_processor": self.yaml_processor is not None
            }
        }


class VerdantAureliusGUI:
    """GUI application using Toga"""
    
    def __init__(self, app_core: VerdantAureliusApp):
        self.app_core = app_core
        self.theme_manager = app_core.theme_manager
        
        if TOGA_AVAILABLE:
            self.app = toga.App(
                "Verdant Aurelius",
                "com.verdant.aurelius",
                description="Content Manufacturing Pipeline"
            )
            self.main_window = None
    
    def startup(self):
        """Initialize the GUI"""
        if not TOGA_AVAILABLE:
            return
        
        # Create main window
        self.main_window = toga.MainWindow(title="Verdant Aurelius")
        
        # Create main container
        main_container = toga.Box(style=Pack(direction=COLUMN, padding=20))
        
        # Header
        header = toga.Label(
            "Verdant Aurelius",
            style=Pack(
                text_align="center",
                font_size=24,
                font_weight="bold",
                padding_bottom=20
            )
        )
        
        # Status display
        self.status_label = toga.Label(
            "Initializing...",
            style=Pack(padding_bottom=10)
        )
        
        # Action buttons
        button_container = toga.Box(style=Pack(direction=ROW, padding=10))
        
        self.create_brand_button = toga.Button(
            "Create Brand",
            on_press=self.create_brand_dialog,
            style=Pack(flex=1, padding=5)
        )
        
        self.load_brand_button = toga.Button(
            "Load Brand",
            on_press=self.load_brand_dialog,
            style=Pack(flex=1, padding=5)
        )
        
        self.run_pipeline_button = toga.Button(
            "Run Pipeline",
            on_press=self.run_pipeline_dialog,
            style=Pack(flex=1, padding=5),
            enabled=False
        )
        
        button_container.add(self.create_brand_button)
        button_container.add(self.load_brand_button)
        button_container.add(self.run_pipeline_button)
        
        # Brand list
        self.brand_list = toga.DetailedList(
            style=Pack(flex=1, padding_top=20)
        )
        
        # Add components to main container
        main_container.add(header)
        main_container.add(self.status_label)
        main_container.add(button_container)
        main_container.add(self.brand_list)
        
        # Set main window content
        self.main_window.content = main_container
        
        # Initialize application
        asyncio.create_task(self.initialize_app())
        
        return self.main_window
    
    async def initialize_app(self):
        """Initialize the application core"""
        try:
            await self.app_core.initialize()
            self.status_label.text = "Ready"
            await self.refresh_brand_list()
        except Exception as e:
            self.status_label.text = f"Initialization failed: {e}"
            logger.error(f"GUI initialization failed: {e}")
    
    async def refresh_brand_list(self):
        """Refresh the brand list display"""
        if not self.app_core.brand_manager:
            return
        
        try:
            brands = await self.app_core.brand_manager.list_brands()
            
            # Clear existing items
            self.brand_list.data.clear()
            
            # Add brand items
            for brand in brands:
                self.brand_list.data.append({
                    "title": brand.name,
                    "subtitle": f"Status: {brand.status.value}",
                    "icon": None
                })
        except Exception as e:
            logger.error(f"Failed to refresh brand list: {e}")
    
    async def create_brand_dialog(self, widget):
        """Show create brand dialog"""
        # This would show a dialog for brand creation
        # For now, create a simple brand
        try:
            brand_name = f"Brand_{len(await self.app_core.brand_manager.list_brands()) + 1}"
            await self.app_core.create_brand(brand_name)
            self.status_label.text = f"Created brand: {brand_name}"
            self.run_pipeline_button.enabled = True
            await self.refresh_brand_list()
        except Exception as e:
            self.status_label.text = f"Failed to create brand: {e}"
    
    async def load_brand_dialog(self, widget):
        """Show load brand dialog"""
        # This would show a dialog for brand selection
        # For now, load the first available brand
        try:
            brands = await self.app_core.brand_manager.list_brands()
            if brands:
                await self.app_core.load_brand(brands[0].name)
                self.status_label.text = f"Loaded brand: {brands[0].name}"
                self.run_pipeline_button.enabled = True
            else:
                self.status_label.text = "No brands available to load"
        except Exception as e:
            self.status_label.text = f"Failed to load brand: {e}"
    
    async def run_pipeline_dialog(self, widget):
        """Show run pipeline dialog"""
        if not self.app_core.current_brand:
            self.status_label.text = "No brand selected"
            return
        
        try:
            # Run stage 1 as example
            result = await self.app_core.run_pipeline_stage(1)
            self.status_label.text = "Pipeline stage completed"
        except Exception as e:
            self.status_label.text = f"Pipeline failed: {e}"
    
    def main_loop(self):
        """Start the GUI main loop"""
        if TOGA_AVAILABLE:
            self.app.startup = self.startup
            self.app.main_loop()


class VerdantAureliusCLI:
    """Command-line interface for Verdant Aurelius"""
    
    def __init__(self, app_core: VerdantAureliusApp):
        self.app_core = app_core
    
    async def run(self):
        """Run the CLI application"""
        print(f"Welcome to {self.app_core.app_name} v{self.app_core.version}")
        print("Content Manufacturing Pipeline - CLI Mode")
        print("-" * 50)
        
        # Initialize application
        try:
            await self.app_core.initialize()
            print("✓ Application initialized successfully")
        except Exception as e:
            print(f"✗ Initialization failed: {e}")
            return 1
        
        # Main CLI loop
        while True:
            try:
                await self.show_main_menu()
                choice = input("\nEnter your choice: ").strip()
                
                if choice == "1":
                    await self.create_brand_flow()
                elif choice == "2":
                    await self.load_brand_flow()
                elif choice == "3":
                    await self.run_pipeline_flow()
                elif choice == "4":
                    await self.list_brands()
                elif choice == "5":
                    await self.show_status()
                elif choice == "0":
                    print("Goodbye!")
                    break
                else:
                    print("Invalid choice. Please try again.")
                
            except KeyboardInterrupt:
                print("\nGoodbye!")
                break
            except Exception as e:
                print(f"Error: {e}")
                logger.error(f"CLI error: {e}")
        
        return 0
    
    async def show_main_menu(self):
        """Display the main menu"""
        print("\n" + "=" * 50)
        print("VERDANT AURELIUS - MAIN MENU")
        print("=" * 50)
        print("1. Create New Brand")
        print("2. Load Existing Brand")
        print("3. Run Pipeline Stage")
        print("4. List All Brands")
        print("5. Show Application Status")
        print("0. Exit")
        print("-" * 50)
        
        if self.app_core.current_brand:
            print(f"Current Brand: {self.app_core.current_brand.name}")
        else:
            print("No brand selected")
    
    async def create_brand_flow(self):
        """Handle brand creation flow"""
        print("\n--- Create New Brand ---")
        brand_name = input("Enter brand name: ").strip()
        
        if not brand_name:
            print("Brand name cannot be empty.")
            return
        
        try:
            brand = await self.app_core.create_brand(brand_name)
            print(f"✓ Brand '{brand_name}' created successfully")
            print(f"  Status: {brand.status.value}")
            print(f"  Created: {brand.metadata.created_at}")
        except Exception as e:
            print(f"✗ Failed to create brand: {e}")
    
    async def load_brand_flow(self):
        """Handle brand loading flow"""
        print("\n--- Load Existing Brand ---")
        
        # Show available brands
        brands = await self.app_core.brand_manager.list_brands()
        if not brands:
            print("No brands available.")
            return
        
        print("Available brands:")
        for i, brand in enumerate(brands, 1):
            print(f"  {i}. {brand.name} ({brand.status.value})")
        
        try:
            choice = int(input("Select brand number: ").strip())
            if 1 <= choice <= len(brands):
                selected_brand = brands[choice - 1]
                await self.app_core.load_brand(selected_brand.name)
                print(f"✓ Loaded brand: {selected_brand.name}")
            else:
                print("Invalid selection.")
        except ValueError:
            print("Please enter a valid number.")
        except Exception as e:
            print(f"✗ Failed to load brand: {e}")
    
    async def run_pipeline_flow(self):
        """Handle pipeline execution flow"""
        if not self.app_core.current_brand:
            print("No brand selected. Please create or load a brand first.")
            return
        
        print(f"\n--- Run Pipeline for '{self.app_core.current_brand.name}' ---")
        print("Available stages:")
        print("  1. Foundation")
        print("  2. Market Understanding")
        print("  3. Product Detailing")
        print("  4. Compelling Copy")
        print("  5. Email Strategy")
        print("  6. Campaign Messaging")
        print("  7. Continual Interest")
        
        try:
            stage = int(input("Select stage number (1-7): ").strip())
            if 1 <= stage <= 7:
                print(f"Running stage {stage}...")
                result = await self.app_core.run_pipeline_stage(stage)
                print(f"✓ Stage {stage} completed successfully")
            else:
                print("Invalid stage number.")
        except ValueError:
            print("Please enter a valid number.")
        except Exception as e:
            print(f"✗ Pipeline stage failed: {e}")
    
    async def list_brands(self):
        """List all brands"""
        print("\n--- All Brands ---")
        brands = await self.app_core.brand_manager.list_brands()
        
        if not brands:
            print("No brands found.")
            return
        
        for brand in brands:
            print(f"• {brand.name}")
            print(f"  Status: {brand.status.value}")
            print(f"  Created: {brand.metadata.created_at}")
            print(f"  Modified: {brand.metadata.last_modified}")
            print()
    
    async def show_status(self):
        """Show application status"""
        print("\n--- Application Status ---")
        status = self.app_core.get_application_status()
        
        print(f"Version: {status['version']}")
        print(f"Initialized: {'✓' if status['initialized'] else '✗'}")
        print(f"Current Brand: {status['current_brand'] or 'None'}")
        print("\nComponents:")
        for component, loaded in status['components'].items():
            print(f"  {component}: {'✓' if loaded else '✗'}")


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Verdant Aurelius Content Manufacturing Pipeline")
    parser.add_argument("--mode", choices=["gui", "cli"], default="gui", 
                       help="Application mode (default: gui)")
    parser.add_argument("--debug", action="store_true", 
                       help="Enable debug logging")
    
    args = parser.parse_args()
    
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Create application instance
    app = VerdantAureliusApp()
    
    # Run in selected mode
    if args.mode == "gui" and TOGA_AVAILABLE:
        return app.run_gui()
    else:
        if args.mode == "gui" and not TOGA_AVAILABLE:
            print("GUI mode requested but Toga not available. Falling back to CLI mode.")
        return app.run_cli()


if __name__ == "__main__":
    sys.exit(main())