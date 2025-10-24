"""
Performance Benchmark Tests for Content Manufacturing Pipeline
Measures system performance, memory usage, and scalability
"""

import pytest
import asyncio
import time
import psutil
import gc
from pathlib import Path
from unittest.mock import Mock, patch
from datetime import datetime, timedelta
import json
import yaml
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import memory_profiler

# Import core systems
import sys
sys.path.append(str(Path(__file__).parent.parent.parent))

from core.brand_manager import EnhancedBrandManager, BrandMetadata
from core.file_validator import FileValidator, YAMLProcessor
from core.gramax_generator import GramaxPipeline
from core.validation_system import RealTimeValidationSystem
from core.accessibility_system import AccessibilitySystem


class PerformanceBenchmarks:
    """Performance benchmarking utilities"""
    
    @staticmethod
    def measure_time(func):
        """Decorator to measure execution time"""
        async def async_wrapper(*args, **kwargs):
            start_time = time.perf_counter()
            result = await func(*args, **kwargs)
            end_time = time.perf_counter()
            execution_time = end_time - start_time
            return result, execution_time
        
        def sync_wrapper(*args, **kwargs):
            start_time = time.perf_counter()
            result = func(*args, **kwargs)
            end_time = time.perf_counter()
            execution_time = end_time - start_time
            return result, execution_time
        
        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    
    @staticmethod
    def measure_memory(func):
        """Decorator to measure memory usage"""
        def wrapper(*args, **kwargs):
            process = psutil.Process()
            memory_before = process.memory_info().rss / 1024 / 1024  # MB
            
            result = func(*args, **kwargs)
            
            memory_after = process.memory_info().rss / 1024 / 1024  # MB
            memory_delta = memory_after - memory_before
            
            return result, memory_delta
        
        return wrapper
    
    @staticmethod
    def get_system_metrics():
        """Get current system performance metrics"""
        return {
            'cpu_percent': psutil.cpu_percent(interval=1),
            'memory_percent': psutil.virtual_memory().percent,
            'disk_usage': psutil.disk_usage('/').percent,
            'available_memory_mb': psutil.virtual_memory().available / 1024 / 1024
        }


class TestBrandManagerPerformance:
    """Performance tests for Brand Manager"""
    
    @pytest.fixture
    def temp_workspace(self):
        """Create temporary workspace"""
        import tempfile
        import shutil
        temp_dir = tempfile.mkdtemp()
        yield Path(temp_dir)
        shutil.rmtree(temp_dir)
    
    @pytest.fixture
    def brand_manager(self, temp_workspace):
        """Initialize brand manager"""
        return EnhancedBrandManager(str(temp_workspace))
    
    @pytest.mark.asyncio
    async def test_brand_creation_performance(self, brand_manager):
        """Test brand creation performance under various loads"""
        
        # Single brand creation benchmark
        @PerformanceBenchmarks.measure_time
        async def create_single_brand():
            return await brand_manager.create_brand(
                name="Performance Test Brand",
                description="Testing brand creation performance",
                metadata={
                    "target_demographic": "Performance testers",
                    "main_challenge": "Speed optimization"
                }
            )
        
        result, execution_time = await create_single_brand()
        
        # Performance assertions
        assert execution_time < 2.0  # Should complete within 2 seconds
        assert result.exists()
        
        # Batch creation performance
        batch_sizes = [5, 10, 25, 50]
        performance_results = {}
        
        for batch_size in batch_sizes:
            start_time = time.perf_counter()
            
            tasks = []
            for i in range(batch_size):
                task = brand_manager.create_brand(
                    name=f"Batch Brand {i}",
                    description=f"Batch test brand {i}",
                    metadata={"batch_id": batch_size, "index": i}
                )
                tasks.append(task)
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            end_time = time.perf_counter()
            
            successful_creations = [r for r in results if not isinstance(r, Exception)]
            
            performance_results[batch_size] = {
                'total_time': end_time - start_time,
                'avg_time_per_brand': (end_time - start_time) / batch_size,
                'success_rate': len(successful_creations) / batch_size,
                'throughput': batch_size / (end_time - start_time)  # brands per second
            }
        
        # Performance assertions
        for batch_size, metrics in performance_results.items():
            assert metrics['success_rate'] >= 0.9  # 90% success rate minimum
            assert metrics['avg_time_per_brand'] < 5.0  # Max 5 seconds per brand
            assert metrics['throughput'] > 0.5  # At least 0.5 brands per second
    
    @pytest.mark.asyncio
    async def test_brand_listing_performance(self, brand_manager):
        """Test brand listing performance with large datasets"""
        
        # Create test brands
        num_brands = 100
        for i in range(num_brands):
            await brand_manager.create_brand(
                name=f"List Test Brand {i:03d}",
                description=f"Brand for listing performance test {i}",
                metadata={
                    "category": f"Category {i % 10}",
                    "priority": i % 5,
                    "created_batch": "performance_test"
                }
            )
        
        # Test listing performance
        @PerformanceBenchmarks.measure_time
        async def list_all_brands():
            return await brand_manager.list_brands()
        
        brands, execution_time = await list_all_brands()
        
        # Performance assertions
        assert execution_time < 1.0  # Should complete within 1 second
        assert len(brands) >= num_brands
        
        # Test filtered listing performance
        @PerformanceBenchmarks.measure_time
        async def list_filtered_brands():
            return await brand_manager.list_brands(
                status_filter=[BrandStatus.ACTIVE],
                sort_by="name",
                limit=50
            )
        
        filtered_brands, filter_time = await list_filtered_brands()
        
        assert filter_time < 0.5  # Filtered queries should be faster
        assert len(filtered_brands) <= 50
    
    @pytest.mark.asyncio
    async def test_concurrent_operations_performance(self, brand_manager):
        """Test performance under concurrent operations"""
        
        # Create base brand
        base_brand = await brand_manager.create_brand(
            name="Concurrent Test Brand",
            description="Base brand for concurrent testing",
            metadata={"test_type": "concurrent"}
        )
        
        # Define concurrent operations
        async def read_operation():
            return await brand_manager.get_brand_metadata("Concurrent Test Brand")
        
        async def update_operation(index):
            return await brand_manager.update_brand_metadata(
                "Concurrent Test Brand",
                {"last_update": f"Update {index}", "timestamp": time.time()}
            )
        
        # Execute concurrent operations
        num_operations = 50
        start_time = time.perf_counter()
        
        tasks = []
        for i in range(num_operations):
            if i % 3 == 0:  # 1/3 updates, 2/3 reads
                tasks.append(update_operation(i))
            else:
                tasks.append(read_operation())
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        end_time = time.perf_counter()
        
        # Analyze results
        successful_operations = [r for r in results if not isinstance(r, Exception)]
        failed_operations = [r for r in results if isinstance(r, Exception)]
        
        total_time = end_time - start_time
        throughput = len(successful_operations) / total_time
        
        # Performance assertions
        assert len(successful_operations) >= num_operations * 0.9  # 90% success rate
        assert total_time < 10.0  # Complete within 10 seconds
        assert throughput > 5.0  # At least 5 operations per second


class TestValidationSystemPerformance:
    """Performance tests for Validation System"""
    
    @pytest.fixture
    async def validation_system(self):
        """Initialize validation system"""
        system = RealTimeValidationSystem()
        await system.initialize()
        return system
    
    @pytest.mark.asyncio
    async def test_field_validation_performance(self, validation_system):
        """Test field validation performance"""
        
        # Single field validation
        @PerformanceBenchmarks.measure_time
        async def validate_single_field():
            return await validation_system.validate_field(
                field_id="test_field",
                value="test_value_with_sufficient_length",
                rules=['required', 'min_length:5', 'max_length:100']
            )
        
        result, execution_time = await validate_single_field()
        
        assert execution_time < 0.1  # Should complete within 100ms
        assert result.is_valid
        
        # Batch field validation
        batch_sizes = [10, 50, 100, 500]
        
        for batch_size in batch_sizes:
            start_time = time.perf_counter()
            
            tasks = []
            for i in range(batch_size):
                task = validation_system.validate_field(
                    field_id=f"batch_field_{i}",
                    value=f"batch_value_{i}_with_sufficient_length",
                    rules=['required', 'min_length:5']
                )
                tasks.append(task)
            
            results = await asyncio.gather(*tasks)
            end_time = time.perf_counter()
            
            total_time = end_time - start_time
            avg_time = total_time / batch_size
            throughput = batch_size / total_time
            
            # Performance assertions
            assert avg_time < 0.05  # Max 50ms per validation
            assert throughput > 20  # At least 20 validations per second
            assert all(r.is_valid for r in results)
    
    @pytest.mark.asyncio
    async def test_form_validation_performance(self, validation_system):
        """Test form validation performance"""
        
        # Create complex form data
        form_data = {
            f"field_{i}": f"value_{i}_with_sufficient_length" 
            for i in range(50)
        }
        
        @PerformanceBenchmarks.measure_time
        async def validate_complex_form():
            return await validation_system.validate_form(
                form_id="complex_form",
                data=form_data
            )
        
        result, execution_time = await validate_complex_form()
        
        # Performance assertions
        assert execution_time < 1.0  # Should complete within 1 second
        assert result.is_valid
        assert len(result.field_results) == 50
    
    @pytest.mark.asyncio
    async def test_validation_caching_performance(self, validation_system):
        """Test validation caching effectiveness"""
        
        # First validation (cache miss)
        start_time = time.perf_counter()
        result1 = await validation_system.validate_field(
            field_id="cache_test_field",
            value="cache_test_value",
            rules=['required', 'min_length:5']
        )
        first_validation_time = time.perf_counter() - start_time
        
        # Second validation (cache hit)
        start_time = time.perf_counter()
        result2 = await validation_system.validate_field(
            field_id="cache_test_field",
            value="cache_test_value",
            rules=['required', 'min_length:5']
        )
        second_validation_time = time.perf_counter() - start_time
        
        # Cache should make second validation significantly faster
        assert second_validation_time < first_validation_time * 0.5
        assert result1.is_valid == result2.is_valid


class TestFileValidatorPerformance:
    """Performance tests for File Validator"""
    
    @pytest.fixture
    def file_validator(self):
        """Initialize file validator"""
        return FileValidator()
    
    @pytest.fixture
    def yaml_processor(self):
        """Initialize YAML processor"""
        return YAMLProcessor()
    
    @pytest.fixture
    def temp_files(self):
        """Create temporary test files"""
        import tempfile
        import shutil
        
        temp_dir = Path(tempfile.mkdtemp())
        
        # Create various file types and sizes
        files = {}
        
        # Small YAML file
        small_yaml = temp_dir / "small.yaml"
        small_yaml.write_text(yaml.dump({'test': 'data', 'number': 42}))
        files['small_yaml'] = small_yaml
        
        # Large YAML file
        large_data = {'items': [{'id': i, 'name': f'Item {i}'} for i in range(1000)]}
        large_yaml = temp_dir / "large.yaml"
        large_yaml.write_text(yaml.dump(large_data))
        files['large_yaml'] = large_yaml
        
        # Text file
        text_file = temp_dir / "test.txt"
        text_file.write_text("This is a test text file with some content.")
        files['text'] = text_file
        
        # Large text file
        large_text = temp_dir / "large.txt"
        large_text.write_text("Large content\n" * 10000)
        files['large_text'] = large_text
        
        yield files
        shutil.rmtree(temp_dir)
    
    @pytest.mark.asyncio
    async def test_file_validation_performance(self, file_validator, temp_files):
        """Test file validation performance across different file types and sizes"""
        
        performance_results = {}
        
        for file_type, file_path in temp_files.items():
            @PerformanceBenchmarks.measure_time
            async def validate_file():
                return await file_validator.validate_file(file_path)
            
            result, execution_time = await validate_file()
            
            file_size_mb = file_path.stat().st_size / 1024 / 1024
            
            performance_results[file_type] = {
                'execution_time': execution_time,
                'file_size_mb': file_size_mb,
                'throughput_mb_per_sec': file_size_mb / execution_time if execution_time > 0 else 0,
                'valid': result.get('valid', True)
            }
            
            # Performance assertions based on file size
            if file_size_mb < 1:  # Small files
                assert execution_time < 0.5
            else:  # Large files
                assert execution_time < 5.0
        
        # Verify all files were processed successfully
        assert all(metrics['valid'] for metrics in performance_results.values())
    
    @pytest.mark.asyncio
    async def test_yaml_processing_performance(self, yaml_processor, temp_files):
        """Test YAML processing performance"""
        
        yaml_files = {k: v for k, v in temp_files.items() if 'yaml' in k}
        
        for file_type, file_path in yaml_files.items():
            @PerformanceBenchmarks.measure_time
            async def process_yaml():
                return await yaml_processor.validate_file(file_path)
            
            result, execution_time = await process_yaml()
            
            # Performance assertions
            assert execution_time < 2.0  # Max 2 seconds for YAML processing
            assert result['valid']
            assert 'data' in result
    
    @pytest.mark.asyncio
    async def test_concurrent_file_validation(self, file_validator, temp_files):
        """Test concurrent file validation performance"""
        
        # Create multiple validation tasks
        tasks = []
        for _ in range(10):  # Process each file 10 times concurrently
            for file_path in temp_files.values():
                task = file_validator.validate_file(file_path)
                tasks.append(task)
        
        start_time = time.perf_counter()
        results = await asyncio.gather(*tasks, return_exceptions=True)
        end_time = time.perf_counter()
        
        total_time = end_time - start_time
        successful_validations = [r for r in results if not isinstance(r, Exception)]
        
        # Performance assertions
        assert len(successful_validations) >= len(tasks) * 0.9  # 90% success rate
        assert total_time < 30.0  # Complete within 30 seconds
        
        throughput = len(successful_validations) / total_time
        assert throughput > 2.0  # At least 2 validations per second


class TestMemoryUsagePerformance:
    """Test memory usage and garbage collection"""
    
    @pytest.mark.asyncio
    async def test_memory_leak_detection(self):
        """Test for memory leaks during extended operations"""
        
        # Get initial memory usage
        process = psutil.Process()
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # Perform many operations
        validation_system = RealTimeValidationSystem()
        await validation_system.initialize()
        
        for i in range(1000):
            await validation_system.validate_field(
                field_id=f"memory_test_{i}",
                value=f"test_value_{i}",
                rules=['required', 'min_length:5']
            )
            
            # Force garbage collection every 100 operations
            if i % 100 == 0:
                gc.collect()
        
        # Get final memory usage
        final_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_increase = final_memory - initial_memory
        
        # Memory increase should be reasonable (less than 100MB for 1000 operations)
        assert memory_increase < 100, f"Memory increased by {memory_increase}MB"
    
    @pytest.mark.asyncio
    async def test_cache_memory_management(self):
        """Test cache memory management"""
        
        validation_system = RealTimeValidationSystem()
        await validation_system.initialize()
        
        # Fill cache with many entries
        for i in range(10000):
            await validation_system.validate_field(
                field_id=f"cache_test_{i}",
                value=f"value_{i}",
                rules=['required']
            )
        
        # Check cache size before cleanup
        cache_size_before = len(validation_system._validation_cache)
        
        # Trigger cache cleanup
        await validation_system.cleanup_cache()
        
        # Check cache size after cleanup
        cache_size_after = len(validation_system._validation_cache)
        
        # Cache should be significantly reduced
        assert cache_size_after < cache_size_before * 0.5


class TestScalabilityBenchmarks:
    """Test system scalability under increasing loads"""
    
    @pytest.mark.asyncio
    async def test_linear_scalability(self):
        """Test if system scales linearly with increased load"""
        
        validation_system = RealTimeValidationSystem()
        await validation_system.initialize()
        
        load_levels = [10, 50, 100, 500]
        performance_metrics = {}
        
        for load_level in load_levels:
            start_time = time.perf_counter()
            
            tasks = []
            for i in range(load_level):
                task = validation_system.validate_field(
                    field_id=f"scale_test_{i}",
                    value=f"scale_value_{i}",
                    rules=['required', 'min_length:5']
                )
                tasks.append(task)
            
            results = await asyncio.gather(*tasks)
            end_time = time.perf_counter()
            
            total_time = end_time - start_time
            throughput = load_level / total_time
            
            performance_metrics[load_level] = {
                'total_time': total_time,
                'throughput': throughput,
                'avg_time_per_operation': total_time / load_level
            }
        
        # Check for reasonable scalability
        # Throughput shouldn't degrade too much with increased load
        base_throughput = performance_metrics[10]['throughput']
        max_throughput = performance_metrics[500]['throughput']
        
        # Throughput at max load should be at least 50% of base throughput
        assert max_throughput >= base_throughput * 0.5
    
    @pytest.mark.asyncio
    async def test_resource_utilization_efficiency(self):
        """Test efficient resource utilization"""
        
        # Monitor system resources during operations
        system_metrics_before = PerformanceBenchmarks.get_system_metrics()
        
        # Perform intensive operations
        validation_system = RealTimeValidationSystem()
        await validation_system.initialize()
        
        # Create high load
        tasks = []
        for i in range(1000):
            task = validation_system.validate_field(
                field_id=f"resource_test_{i}",
                value=f"resource_value_{i}",
                rules=['required', 'min_length:5', 'max_length:100']
            )
            tasks.append(task)
        
        await asyncio.gather(*tasks)
        
        system_metrics_after = PerformanceBenchmarks.get_system_metrics()
        
        # Resource utilization should be reasonable
        cpu_increase = system_metrics_after['cpu_percent'] - system_metrics_before['cpu_percent']
        memory_increase = system_metrics_after['memory_percent'] - system_metrics_before['memory_percent']
        
        # Should not consume excessive resources
        assert cpu_increase < 80  # Less than 80% CPU increase
        assert memory_increase < 20  # Less than 20% memory increase


if __name__ == "__main__":
    # Run performance benchmarks
    pytest.main([__file__, "-v", "--asyncio-mode=auto", "-s"])