# API Documentation

## Overview

This document provides comprehensive API documentation for the Verdant Aurelius Content Manufacturing Pipeline. All APIs are designed to be async-first with comprehensive error handling and performance optimization.

## Table of Contents

- [Brand Manager API](#brand-manager-api)
- [Validation System API](#validation-system-api)
- [Gramax Generator API](#gramax-generator-api)
- [Performance Optimizer API](#performance-optimizer-api)
- [Accessibility System API](#accessibility-system-api)
- [File Validator API](#file-validator-api)
- [Error Processor API](#error-processor-api)

---

## Brand Manager API

### `EnhancedBrandManager`

The main class for managing brand hierarchies, metadata, and folder structures.

#### Constructor

```python
EnhancedBrandManager(workspace_path: str, config: Optional[Dict[str, Any]] = None)
```

**Parameters:**
- `workspace_path` (str): Path to the workspace directory
- `config` (Optional[Dict[str, Any]]): Configuration dictionary

**Example:**
```python
brand_manager = EnhancedBrandManager("/path/to/workspace")
```

#### Methods

##### `create_brand()`

```python
async def create_brand(
    name: str,
    description: str,
    metadata: Optional[Dict[str, Any]] = None,
    template: Optional[str] = None
) -> Path
```

Creates a new brand with hierarchical folder structure.

**Parameters:**
- `name` (str): Brand name (will be sanitized for filesystem)
- `description` (str): Brand description
- `metadata` (Optional[Dict[str, Any]]): Additional brand metadata
- `template` (Optional[str]): Template to use for brand creation

**Returns:**
- `Path`: Path to the created brand directory

**Raises:**
- `BrandExistsError`: If brand already exists
- `ValidationError`: If brand data is invalid
- `FileSystemError`: If directory creation fails

**Example:**
```python
brand_path = await brand_manager.create_brand(
    name="Awesome Product",
    description="Revolutionary product for modern consumers",
    metadata={
        "target_demographic": "Tech-savvy millennials",
        "main_challenge": "Time management",
        "budget_range": "$50k-$100k"
    }
)
```

##### `list_brands()`

```python
async def list_brands(
    status_filter: Optional[List[BrandStatus]] = None,
    category_filter: Optional[List[str]] = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    limit: Optional[int] = None,
    offset: int = 0
) -> List[BrandMetadata]
```

Lists brands with filtering and sorting options.

**Parameters:**
- `status_filter` (Optional[List[BrandStatus]]): Filter by brand status
- `category_filter` (Optional[List[str]]): Filter by categories
- `sort_by` (str): Sort field ("name", "created_at", "updated_at", "completion_percentage")
- `sort_order` (str): Sort order ("asc" or "desc")
- `limit` (Optional[int]): Maximum number of results
- `offset` (int): Number of results to skip

**Returns:**
- `List[BrandMetadata]`: List of brand metadata objects

**Example:**
```python
# Get active brands sorted by name
active_brands = await brand_manager.list_brands(
    status_filter=[BrandStatus.ACTIVE],
    sort_by="name",
    limit=10
)

# Get all brands in development
dev_brands = await brand_manager.list_brands(
    status_filter=[BrandStatus.IN_DEVELOPMENT]
)
```

##### `get_brand_metadata()`

```python
async def get_brand_metadata(
    brand_name: str,
    use_cache: bool = True
) -> Optional[BrandMetadata]
```

Retrieves brand metadata with caching support.

**Parameters:**
- `brand_name` (str): Name of the brand
- `use_cache` (bool): Whether to use cached data

**Returns:**
- `Optional[BrandMetadata]`: Brand metadata or None if not found

**Example:**
```python
metadata = await brand_manager.get_brand_metadata("Awesome Product")
if metadata:
    print(f"Brand status: {metadata.status}")
    print(f"Completion: {metadata.completion_percentage}%")
```

##### `update_brand_metadata()`

```python
async def update_brand_metadata(
    brand_name: str,
    updates: Dict[str, Any],
    validate: bool = True
) -> bool
```

Updates brand metadata with validation.

**Parameters:**
- `brand_name` (str): Name of the brand
- `updates` (Dict[str, Any]): Metadata updates
- `validate` (bool): Whether to validate updates

**Returns:**
- `bool`: True if update successful

**Example:**
```python
success = await brand_manager.update_brand_metadata(
    "Awesome Product",
    {
        "status": BrandStatus.IN_REVIEW,
        "completion_percentage": 75,
        "last_review_date": datetime.now().isoformat()
    }
)
```

##### `delete_brand()`

```python
async def delete_brand(
    brand_name: str,
    archive: bool = True,
    force: bool = False
) -> bool
```

Deletes or archives a brand.

**Parameters:**
- `brand_name` (str): Name of the brand
- `archive` (bool): Whether to archive instead of delete
- `force` (bool): Force deletion without confirmation

**Returns:**
- `bool`: True if deletion/archival successful

**Example:**
```python
# Archive brand (recommended)
await brand_manager.delete_brand("Old Product", archive=True)

# Force delete (use with caution)
await brand_manager.delete_brand("Test Brand", archive=False, force=True)
```

##### `validate_brand()`

```python
async def validate_brand(
    brand_name: str,
    validation_level: ValidationLevel = ValidationLevel.STANDARD
) -> ValidationResult
```

Validates brand structure and content.

**Parameters:**
- `brand_name` (str): Name of the brand
- `validation_level` (ValidationLevel): Validation strictness level

**Returns:**
- `ValidationResult`: Validation results with issues and recommendations

**Example:**
```python
result = await brand_manager.validate_brand(
    "Awesome Product",
    validation_level=ValidationLevel.STRICT
)

if not result.is_valid:
    for issue in result.issues:
        print(f"Issue: {issue.message}")
```

---

## Validation System API

### `RealTimeValidationSystem`

Provides real-time validation capabilities with caching and observer patterns.

#### Constructor

```python
RealTimeValidationSystem(config: Optional[Dict[str, Any]] = None)
```

**Parameters:**
- `config` (Optional[Dict[str, Any]]): Validation configuration

#### Methods

##### `initialize()`

```python
async def initialize() -> None
```

Initializes the validation system and loads rules.

**Example:**
```python
validator = RealTimeValidationSystem()
await validator.initialize()
```

##### `validate_field()`

```python
async def validate_field(
    field_id: str,
    value: Any,
    rules: List[str],
    context: Optional[Dict[str, Any]] = None
) -> FieldValidationResult
```

Validates a single field value against rules.

**Parameters:**
- `field_id` (str): Unique field identifier
- `value` (Any): Value to validate
- `rules` (List[str]): List of validation rules
- `context` (Optional[Dict[str, Any]]): Additional validation context

**Returns:**
- `FieldValidationResult`: Validation result with errors and suggestions

**Available Rules:**
- `required`: Field must have a value
- `min_length:N`: Minimum string length
- `max_length:N`: Maximum string length
- `email`: Valid email format
- `url`: Valid URL format
- `numeric`: Numeric value
- `positive`: Positive number
- `regex:PATTERN`: Custom regex pattern

**Example:**
```python
result = await validator.validate_field(
    field_id="product_name",
    value="My Awesome Product",
    rules=['required', 'min_length:3', 'max_length:50']
)

if result.is_valid:
    print("Field is valid!")
else:
    for error in result.errors:
        print(f"Error: {error.message}")
```

##### `validate_form()`

```python
async def validate_form(
    form_id: str,
    data: Dict[str, Any],
    schema: Optional[Dict[str, Any]] = None
) -> FormValidationResult
```

Validates an entire form with cross-field validation.

**Parameters:**
- `form_id` (str): Unique form identifier
- `data` (Dict[str, Any]): Form data to validate
- `schema` (Optional[Dict[str, Any]]): Form schema definition

**Returns:**
- `FormValidationResult`: Comprehensive form validation result

**Example:**
```python
form_data = {
    "product_name": "Awesome Product",
    "description": "A revolutionary product",
    "price": "99.99",
    "email": "contact@example.com"
}

result = await validator.validate_form(
    form_id="product_form",
    data=form_data
)

print(f"Form valid: {result.is_valid}")
print(f"Field results: {len(result.field_results)}")
```

##### `validate_stage()`

```python
async def validate_stage(
    stage_id: str,
    data: Dict[str, Any],
    dependencies: Optional[List[str]] = None
) -> StageValidationResult
```

Validates a pipeline stage with dependency checking.

**Parameters:**
- `stage_id` (str): Stage identifier
- `data` (Dict[str, Any]): Stage data
- `dependencies` (Optional[List[str]]): Required dependencies

**Returns:**
- `StageValidationResult`: Stage validation result

**Example:**
```python
stage_data = {
    "personas": [...],
    "market_research": {...},
    "competitor_analysis": [...]
}

result = await validator.validate_stage(
    stage_id="01-market-understanding",
    data=stage_data,
    dependencies=["00-foundation"]
)
```

##### `add_observer()`

```python
def add_observer(
    field_id: str,
    callback: Callable[[FieldValidationResult], None]
) -> None
```

Adds real-time validation observer for a field.

**Parameters:**
- `field_id` (str): Field to observe
- `callback` (Callable): Callback function for validation results

**Example:**
```python
def on_validation_change(result: FieldValidationResult):
    if result.is_valid:
        print(f"Field {result.field_id} is now valid")
    else:
        print(f"Field {result.field_id} has errors: {result.errors}")

validator.add_observer("product_name", on_validation_change)
```

---

## Gramax Generator API

### `GramaxPipeline`

Handles documentation generation and Git synchronization for Gramax.

#### Constructor

```python
GramaxPipeline(
    workspace_path: str,
    output_path: str,
    git_config: Optional[Dict[str, Any]] = None
)
```

**Parameters:**
- `workspace_path` (str): Source workspace path
- `output_path` (str): Output documentation path
- `git_config` (Optional[Dict[str, Any]]): Git configuration

#### Methods

##### `generate_documentation()`

```python
async def generate_documentation(
    brand_name: str,
    template_name: str = "default",
    include_assets: bool = True,
    auto_commit: bool = True
) -> DocumentationResult
```

Generates complete documentation for a brand.

**Parameters:**
- `brand_name` (str): Brand to generate documentation for
- `template_name` (str): Documentation template to use
- `include_assets` (bool): Whether to include asset files
- `auto_commit` (bool): Whether to auto-commit to Git

**Returns:**
- `DocumentationResult`: Generation result with paths and status

**Example:**
```python
pipeline = GramaxPipeline(
    workspace_path="/path/to/workspace",
    output_path="/path/to/docs"
)

result = await pipeline.generate_documentation(
    brand_name="Awesome Product",
    template_name="crowdfunding_campaign",
    include_assets=True
)

if result.success:
    print(f"Documentation generated at: {result.output_path}")
```

##### `sync_to_git()`

```python
async def sync_to_git(
    commit_message: str,
    branch_name: Optional[str] = None,
    create_pr: bool = False
) -> GitSyncResult
```

Synchronizes documentation to Git repository.

**Parameters:**
- `commit_message` (str): Commit message
- `branch_name` (Optional[str]): Target branch (creates if not exists)
- `create_pr` (bool): Whether to create pull request

**Returns:**
- `GitSyncResult`: Sync result with commit hash and status

**Example:**
```python
sync_result = await pipeline.sync_to_git(
    commit_message="Update product documentation",
    branch_name="feature/product-docs",
    create_pr=True
)

print(f"Committed: {sync_result.commit_hash}")
```

### `MarkdownTransformer`

Transforms brand data into structured Markdown documents.

#### Methods

##### `transform_brand_data()`

```python
async def transform_brand_data(
    brand_data: Dict[str, Any],
    template_path: str,
    output_format: str = "gramax"
) -> List[DocumentSection]
```

Transforms brand data using templates.

**Parameters:**
- `brand_data` (Dict[str, Any]): Brand data to transform
- `template_path` (str): Path to Jinja2 template
- `output_format` (str): Output format ("gramax", "markdown", "html")

**Returns:**
- `List[DocumentSection]`: Generated document sections

**Example:**
```python
transformer = MarkdownTransformer()

sections = await transformer.transform_brand_data(
    brand_data=brand_metadata.to_dict(),
    template_path="templates/brand_overview.md.j2"
)

for section in sections:
    print(f"Section: {section.title}")
    print(f"Content length: {len(section.content)}")
```

---

## Performance Optimizer API

### `PerformanceOptimizer`

Main performance optimization system with caching, task management, and resource monitoring.

#### Constructor

```python
PerformanceOptimizer(profile: Optional[PerformanceProfile] = None)
```

**Parameters:**
- `profile` (Optional[PerformanceProfile]): Performance profile configuration

#### Methods

##### `cached()`

```python
def cached(
    ttl: Optional[int] = None,
    key_func: Optional[Callable] = None
) -> Callable
```

Decorator for caching function results.

**Parameters:**
- `ttl` (Optional[int]): Time-to-live in seconds
- `key_func` (Optional[Callable]): Custom key generation function

**Returns:**
- `Callable`: Decorated function with caching

**Example:**
```python
optimizer = PerformanceOptimizer()

@optimizer.cached(ttl=300)  # Cache for 5 minutes
async def expensive_operation(data: str) -> str:
    # Simulate expensive operation
    await asyncio.sleep(2)
    return f"Processed: {data}"

# First call - executes function
result1 = await expensive_operation("test")

# Second call - returns cached result
result2 = await expensive_operation("test")
```

##### `execute_optimized()`

```python
async def execute_optimized(
    task_id: str,
    coro: Callable,
    *args,
    **kwargs
) -> Any
```

Executes task with optimization and concurrency control.

**Parameters:**
- `task_id` (str): Unique task identifier
- `coro` (Callable): Coroutine to execute
- `*args`: Positional arguments
- `**kwargs`: Keyword arguments

**Returns:**
- `Any`: Task result

**Example:**
```python
result = await optimizer.execute_optimized(
    task_id="brand_validation",
    coro=validator.validate_brand,
    brand_name="Awesome Product"
)
```

##### `execute_in_thread()`

```python
async def execute_in_thread(
    func: Callable,
    *args,
    **kwargs
) -> Any
```

Executes CPU-bound function in thread pool.

**Parameters:**
- `func` (Callable): Function to execute
- `*args`: Positional arguments
- `**kwargs`: Keyword arguments

**Returns:**
- `Any`: Function result

**Example:**
```python
# CPU-intensive operation
def process_large_file(file_path: str) -> Dict[str, Any]:
    # Heavy processing
    return processed_data

result = await optimizer.execute_in_thread(
    process_large_file,
    "/path/to/large/file.json"
)
```

##### `get_performance_stats()`

```python
def get_performance_stats() -> Dict[str, Any]
```

Gets comprehensive performance statistics.

**Returns:**
- `Dict[str, Any]`: Performance statistics including cache, tasks, and resources

**Example:**
```python
stats = optimizer.get_performance_stats()

print(f"Cache hit rate: {stats['cache']['hit_rate']:.2%}")
print(f"Active tasks: {stats['tasks']['active_tasks']}")
print(f"Memory usage: {stats['resources']['memory_percent']:.1f}%")
print(f"CPU usage: {stats['resources']['cpu_percent']:.1f}%")
```

### `IntelligentCache`

Advanced caching system with multiple eviction strategies.

#### Methods

##### `get()`

```python
def get(key: str) -> Optional[Any]
```

Retrieves value from cache.

##### `put()`

```python
def put(key: str, value: Any, ttl: Optional[int] = None) -> bool
```

Stores value in cache with optional TTL.

##### `invalidate()`

```python
def invalidate(key: str) -> bool
```

Removes specific entry from cache.

##### `clear()`

```python
def clear() -> None
```

Clears all cache entries.

---

## Accessibility System API

### `AccessibilitySystem`

Comprehensive accessibility system ensuring WCAG AA compliance.

#### Constructor

```python
AccessibilitySystem(config: Optional[Dict[str, Any]] = None)
```

#### Methods

##### `initialize()`

```python
async def initialize() -> None
```

Initializes accessibility system and loads configuration.

##### `audit_component()`

```python
async def audit_component(
    component_id: str,
    audit_level: AccessibilityLevel = AccessibilityLevel.AA
) -> AccessibilityAuditResult
```

Audits component for accessibility compliance.

**Parameters:**
- `component_id` (str): Component to audit
- `audit_level` (AccessibilityLevel): Audit strictness level

**Returns:**
- `AccessibilityAuditResult`: Audit results with issues and recommendations

**Example:**
```python
accessibility = AccessibilitySystem()
await accessibility.initialize()

audit_result = await accessibility.audit_component(
    component_id="main_form",
    audit_level=AccessibilityLevel.AA
)

for issue in audit_result.issues:
    print(f"Issue: {issue.description}")
    print(f"Severity: {issue.severity}")
    print(f"Recommendation: {issue.recommendation}")
```

##### `enable_keyboard_navigation()`

```python
async def enable_keyboard_navigation(
    component_id: str,
    navigation_config: Optional[Dict[str, Any]] = None
) -> bool
```

Enables keyboard navigation for component.

**Example:**
```python
success = await accessibility.enable_keyboard_navigation(
    component_id="product_form",
    navigation_config={
        "tab_order": ["name", "description", "price", "submit"],
        "escape_action": "cancel",
        "enter_action": "submit"
    }
)
```

##### `configure_screen_reader()`

```python
async def configure_screen_reader(
    component_id: str,
    aria_config: Dict[str, Any]
) -> bool
```

Configures screen reader support for component.

**Example:**
```python
success = await accessibility.configure_screen_reader(
    component_id="validation_messages",
    aria_config={
        "live": "polite",
        "atomic": True,
        "relevant": "additions text"
    }
)
```

---

## File Validator API

### `FileValidator`

Validates files and provides content analysis.

#### Methods

##### `validate_file()`

```python
async def validate_file(
    file_path: Path,
    validation_rules: Optional[List[str]] = None
) -> Dict[str, Any]
```

Validates file content and structure.

**Parameters:**
- `file_path` (Path): Path to file to validate
- `validation_rules` (Optional[List[str]]): Custom validation rules

**Returns:**
- `Dict[str, Any]`: Validation result with status and details

**Example:**
```python
validator = FileValidator()

result = await validator.validate_file(
    file_path=Path("config/brand_config.yaml"),
    validation_rules=['yaml_syntax', 'required_fields']
)

if result['valid']:
    print("File is valid!")
else:
    for error in result['errors']:
        print(f"Error: {error}")
```

### `YAMLProcessor`

Specialized YAML file processing and validation.

#### Methods

##### `validate_file()`

```python
async def validate_file(
    file_path: Path,
    schema: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]
```

Validates YAML file against schema.

##### `load_with_validation()`

```python
async def load_with_validation(
    file_path: Path,
    schema: Optional[Dict[str, Any]] = None
) -> Tuple[Dict[str, Any], List[str]]
```

Loads YAML file with validation and returns data and errors.

---

## Error Processor API

### `ErrorProcessor`

Comprehensive error handling with graceful degradation.

#### Methods

##### `process_error()`

```python
async def process_error(
    error: Exception,
    context: ErrorContext,
    recovery_strategy: Optional[RecoveryStrategy] = None
) -> ProcessingResult
```

Processes error with context and recovery strategy.

##### `create_save_point()`

```python
async def create_save_point(
    operation_id: str,
    data: Dict[str, Any]
) -> str
```

Creates save point for long operations.

##### `restore_from_save_point()`

```python
async def restore_from_save_point(
    save_point_id: str
) -> Optional[Dict[str, Any]]
```

Restores data from save point.

---

## Global Functions

### Utility Functions

```python
# Get global performance optimizer
def get_optimizer() -> PerformanceOptimizer

# Global caching decorator
def cached(ttl: Optional[int] = None, key_func: Optional[Callable] = None) -> Callable

# Execute with global optimizer
async def execute_optimized(task_id: str, coro: Callable, *args, **kwargs) -> Any
```

### Configuration Functions

```python
# Load system configuration
async def load_config(config_path: str) -> Dict[str, Any]

# Validate configuration
async def validate_config(config: Dict[str, Any]) -> ValidationResult

# Initialize system with config
async def initialize_system(config: Dict[str, Any]) -> bool
```

---

## Error Handling

All APIs use consistent error handling patterns:

### Common Exceptions

- `ValidationError`: Data validation failures
- `BrandExistsError`: Brand already exists
- `FileSystemError`: File system operation failures
- `ConfigurationError`: Configuration issues
- `PerformanceError`: Performance optimization failures
- `AccessibilityError`: Accessibility compliance issues

### Error Response Format

```python
{
    "error": {
        "type": "ValidationError",
        "message": "Field validation failed",
        "details": {
            "field": "product_name",
            "rule": "min_length",
            "expected": 3,
            "actual": 1
        },
        "context": {
            "operation": "validate_field",
            "timestamp": "2024-01-15T10:30:00Z"
        }
    }
}
```

---

## Rate Limiting

APIs implement rate limiting to prevent abuse:

- **Brand Operations**: 100 requests per minute
- **Validation Operations**: 1000 requests per minute
- **File Operations**: 50 requests per minute
- **Documentation Generation**: 10 requests per minute

Rate limit headers are included in responses:
- `X-RateLimit-Limit`: Request limit per window
- `X-RateLimit-Remaining`: Remaining requests in window
- `X-RateLimit-Reset`: Window reset time

---

## Authentication

For production deployments, APIs support multiple authentication methods:

### API Key Authentication

```python
headers = {
    "Authorization": "Bearer your-api-key-here",
    "Content-Type": "application/json"
}
```

### JWT Authentication

```python
headers = {
    "Authorization": "JWT your-jwt-token-here",
    "Content-Type": "application/json"
}
```

---

## Versioning

APIs follow semantic versioning (SemVer):

- **Major Version**: Breaking changes
- **Minor Version**: New features (backward compatible)
- **Patch Version**: Bug fixes (backward compatible)

Current API version: `v1.0.0`

Version is specified in headers:
```python
headers = {
    "API-Version": "v1.0.0"
}
```

---

## Examples

### Complete Workflow Example

```python
import asyncio
from core.brand_manager import EnhancedBrandManager
from core.validation_system import RealTimeValidationSystem
from core.gramax_generator import GramaxPipeline
from core.performance_optimizer import PerformanceOptimizer

async def complete_workflow():
    # Initialize systems
    optimizer = PerformanceOptimizer()
    await optimizer.start_monitoring()
    
    brand_manager = EnhancedBrandManager("/workspace")
    validator = RealTimeValidationSystem()
    await validator.initialize()
    
    pipeline = GramaxPipeline("/workspace", "/docs")
    
    try:
        # Create brand
        brand_path = await brand_manager.create_brand(
            name="Revolutionary Product",
            description="A game-changing innovation",
            metadata={
                "target_demographic": "Tech enthusiasts",
                "budget": "$100k"
            }
        )
        
        # Validate brand data
        validation_result = await validator.validate_form(
            form_id="brand_form",
            data={
                "name": "Revolutionary Product",
                "description": "A game-changing innovation",
                "target_demographic": "Tech enthusiasts"
            }
        )
        
        if validation_result.is_valid:
            # Generate documentation
            doc_result = await pipeline.generate_documentation(
                brand_name="Revolutionary Product",
                template_name="crowdfunding_campaign"
            )
            
            if doc_result.success:
                print(f"Workflow completed successfully!")
                print(f"Brand created at: {brand_path}")
                print(f"Documentation at: {doc_result.output_path}")
        
        # Get performance stats
        stats = optimizer.get_performance_stats()
        print(f"Performance stats: {stats}")
        
    finally:
        await optimizer.cleanup()

# Run workflow
asyncio.run(complete_workflow())
```

This completes the comprehensive API documentation for the Verdant Aurelius Content Manufacturing Pipeline.