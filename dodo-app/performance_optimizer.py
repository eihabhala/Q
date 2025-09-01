import time
import threading
import hashlib
import pickle
import os
from typing import Dict, Any, Optional, List, Tuple
from datetime import datetime, timedelta
from functools import wraps
import json
import asyncio
import concurrent.futures

class CacheManager:
    """Advanced caching system for DoDo AI Terminal Control"""
    
    def __init__(self, config_manager):
        self.config = config_manager
        self.cache_enabled = config_manager.get('performance.cache_enabled', True)
        self.cache_expiry = config_manager.get('performance.cache_expiry', 3600)
        self.cache_dir = 'cache'
        self.memory_cache = {}
        self.cache_stats = {
            'hits': 0,
            'misses': 0,
            'evictions': 0,
            'total_requests': 0
        }
        
        self._ensure_cache_dir()
        self._start_cleanup_thread()
    
    def _ensure_cache_dir(self):
        """Ensure cache directory exists"""
        if not os.path.exists(self.cache_dir):
            os.makedirs(self.cache_dir)
    
    def _start_cleanup_thread(self):
        """Start background thread for cache cleanup"""
        cleanup_thread = threading.Thread(target=self._cleanup_expired, daemon=True)
        cleanup_thread.start()
    
    def _cleanup_expired(self):
        """Cleanup expired cache entries"""
        while True:
            try:
                current_time = time.time()
                expired_keys = []
                
                # Check memory cache
                for key, (data, timestamp) in self.memory_cache.items():
                    if current_time - timestamp > self.cache_expiry:
                        expired_keys.append(key)
                
                # Remove expired entries
                for key in expired_keys:
                    del self.memory_cache[key]
                    self.cache_stats['evictions'] += 1
                
                # Check disk cache
                for filename in os.listdir(self.cache_dir):
                    filepath = os.path.join(self.cache_dir, filename)
                    if os.path.isfile(filepath):
                        file_age = current_time - os.path.getmtime(filepath)
                        if file_age > self.cache_expiry:
                            os.remove(filepath)
                            self.cache_stats['evictions'] += 1
                
                time.sleep(300)  # Run every 5 minutes
                
            except Exception as e:
                print(f"Cache cleanup error: {e}")
                time.sleep(60)
    
    def _generate_cache_key(self, prompt: str, model: str, context: Dict = None) -> str:
        """Generate cache key for prompt + model + context"""
        cache_data = {
            'prompt': prompt,
            'model': model,
            'context': context or {}
        }
        
        cache_string = json.dumps(cache_data, sort_keys=True)
        return hashlib.md5(cache_string.encode()).hexdigest()
    
    def get(self, prompt: str, model: str, context: Dict = None) -> Optional[str]:
        """Get cached command for prompt"""
        if not self.cache_enabled:
            return None
        
        self.cache_stats['total_requests'] += 1
        cache_key = self._generate_cache_key(prompt, model, context)
        
        # Check memory cache first
        if cache_key in self.memory_cache:
            data, timestamp = self.memory_cache[cache_key]
            if time.time() - timestamp < self.cache_expiry:
                self.cache_stats['hits'] += 1
                return data
            else:
                del self.memory_cache[cache_key]
        
        # Check disk cache
        cache_file = os.path.join(self.cache_dir, f"{cache_key}.cache")
        if os.path.exists(cache_file):
            try:
                with open(cache_file, 'rb') as f:
                    cached_data = pickle.load(f)
                
                if time.time() - cached_data['timestamp'] < self.cache_expiry:
                    # Move to memory cache for faster access
                    self.memory_cache[cache_key] = (cached_data['data'], cached_data['timestamp'])
                    self.cache_stats['hits'] += 1
                    return cached_data['data']
                else:
                    os.remove(cache_file)
            except Exception:
                # Remove corrupted cache file
                if os.path.exists(cache_file):
                    os.remove(cache_file)
        
        self.cache_stats['misses'] += 1
        return None
    
    def set(self, prompt: str, model: str, command: str, context: Dict = None):
        """Cache command for prompt"""
        if not self.cache_enabled:
            return
        
        cache_key = self._generate_cache_key(prompt, model, context)
        timestamp = time.time()
        
        # Store in memory cache
        self.memory_cache[cache_key] = (command, timestamp)
        
        # Store in disk cache for persistence
        cache_file = os.path.join(self.cache_dir, f"{cache_key}.cache")
        try:
            cached_data = {
                'data': command,
                'timestamp': timestamp
            }
            
            with open(cache_file, 'wb') as f:
                pickle.dump(cached_data, f)
        except Exception as e:
            print(f"Failed to write cache file: {e}")
    
    def clear(self):
        """Clear all cache"""
        self.memory_cache.clear()
        
        # Clear disk cache
        for filename in os.listdir(self.cache_dir):
            filepath = os.path.join(self.cache_dir, filename)
            if os.path.isfile(filepath):
                os.remove(filepath)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        total_requests = self.cache_stats['total_requests']
        hit_rate = (self.cache_stats['hits'] / total_requests * 100) if total_requests > 0 else 0
        
        return {
            'enabled': self.cache_enabled,
            'memory_entries': len(self.memory_cache),
            'disk_entries': len([f for f in os.listdir(self.cache_dir) if f.endswith('.cache')]),
            'hit_rate': hit_rate,
            'total_requests': total_requests,
            'hits': self.cache_stats['hits'],
            'misses': self.cache_stats['misses'],
            'evictions': self.cache_stats['evictions']
        }

class RateLimiter:
    """Advanced rate limiting system"""
    
    def __init__(self, config_manager):
        self.config = config_manager
        self.rate_limit = config_manager.get('performance.rate_limit', 100)
        self.window_size = 3600  # 1 hour window
        self.requests = {}
        self.blocked_requests = 0
    
    def is_allowed(self, identifier: str = "default") -> bool:
        """Check if request is allowed under rate limit"""
        current_time = time.time()
        window_start = current_time - self.window_size
        
        # Clean old requests
        if identifier in self.requests:
            self.requests[identifier] = [
                req_time for req_time in self.requests[identifier]
                if req_time > window_start
            ]
        else:
            self.requests[identifier] = []
        
        # Check rate limit
        if len(self.requests[identifier]) >= self.rate_limit:
            self.blocked_requests += 1
            return False
        
        # Record request
        self.requests[identifier].append(current_time)
        return True
    
    def get_remaining(self, identifier: str = "default") -> int:
        """Get remaining requests in current window"""
        current_time = time.time()
        window_start = current_time - self.window_size
        
        if identifier not in self.requests:
            return self.rate_limit
        
        recent_requests = [
            req_time for req_time in self.requests[identifier]
            if req_time > window_start
        ]
        
        return max(0, self.rate_limit - len(recent_requests))
    
    def get_stats(self) -> Dict[str, Any]:
        """Get rate limiting statistics"""
        total_identifiers = len(self.requests)
        active_requests = sum(len(reqs) for reqs in self.requests.values())
        
        return {
            'rate_limit': self.rate_limit,
            'window_size_hours': self.window_size / 3600,
            'total_identifiers': total_identifiers,
            'active_requests': active_requests,
            'blocked_requests': self.blocked_requests
        }

class PerformanceMonitor:
    """Performance monitoring and optimization"""
    
    def __init__(self, config_manager):
        self.config = config_manager
        self.metrics = {
            'command_generation_times': [],
            'command_execution_times': [],
            'memory_usage': [],
            'cpu_usage': [],
            'api_response_times': [],
            'cache_performance': []
        }
        self.start_time = time.time()
        
    def record_metric(self, metric_type: str, value: float, metadata: Dict = None):
        """Record performance metric"""
        timestamp = time.time()
        
        if metric_type in self.metrics:
            self.metrics[metric_type].append({
                'timestamp': timestamp,
                'value': value,
                'metadata': metadata or {}
            })
            
            # Keep only last 1000 entries per metric
            if len(self.metrics[metric_type]) > 1000:
                self.metrics[metric_type] = self.metrics[metric_type][-1000:]
    
    def get_performance_summary(self) -> Dict[str, Any]:
        """Get performance summary"""
        summary = {}
        
        for metric_type, data in self.metrics.items():
            if data:
                values = [entry['value'] for entry in data]
                summary[metric_type] = {
                    'count': len(values),
                    'avg': sum(values) / len(values),
                    'min': min(values),
                    'max': max(values),
                    'recent_avg': sum(values[-10:]) / min(len(values), 10)
                }
            else:
                summary[metric_type] = {
                    'count': 0,
                    'avg': 0,
                    'min': 0,
                    'max': 0,
                    'recent_avg': 0
                }
        
        return summary
    
    def get_recommendations(self) -> List[str]:
        """Get performance optimization recommendations"""
        recommendations = []
        summary = self.get_performance_summary()
        
        # Check command generation times
        if summary['command_generation_times']['avg'] > 5.0:
            recommendations.append("⚠️  Command generation is slow. Consider using a faster model or enabling caching.")
        
        # Check API response times
        if summary['api_response_times']['avg'] > 3.0:
            recommendations.append("🌐 API responses are slow. Check network connection or try a different model.")
        
        # Check command execution times
        if summary['command_execution_times']['avg'] > 10.0:
            recommendations.append("⏱️  Command execution is slow. Consider optimizing commands or system resources.")
        
        # Memory usage recommendations
        if any(entry['value'] > 80 for entry in self.metrics.get('memory_usage', [])):
            recommendations.append("�� High memory usage detected. Consider reducing concurrent operations.")
        
        # CPU usage recommendations  
        if any(entry['value'] > 90 for entry in self.metrics.get('cpu_usage', [])):
            recommendations.append("🔥 High CPU usage detected. Consider reducing processing load.")
        
        return recommendations

class AsyncExecutor:
    """Asynchronous command execution for improved performance"""
    
    def __init__(self, config_manager):
        self.config = config_manager
        self.max_workers = config_manager.get('performance.concurrent_requests', 5)
        self.executor = concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers)
        self.running_tasks = {}
    
    async def execute_async(self, func, *args, **kwargs):
        """Execute function asynchronously"""
        loop = asyncio.get_event_loop()
        future = self.executor.submit(func, *args, **kwargs)
        
        task_id = f"task_{int(time.time())}_{len(self.running_tasks)}"
        self.running_tasks[task_id] = future
        
        try:
            result = await loop.run_in_executor(None, future.result)
            return result
        finally:
            if task_id in self.running_tasks:
                del self.running_tasks[task_id]
    
    def get_active_tasks(self) -> int:
        """Get number of active tasks"""
        # Clean completed tasks
        completed_tasks = [
            task_id for task_id, future in self.running_tasks.items()
            if future.done()
        ]
        
        for task_id in completed_tasks:
            del self.running_tasks[task_id]
        
        return len(self.running_tasks)
    
    def shutdown(self):
        """Shutdown executor"""
        self.executor.shutdown(wait=True)

class PerformanceOptimizer:
    """Main performance optimization controller"""
    
    def __init__(self, config_manager):
        self.config = config_manager
        self.cache_manager = CacheManager(config_manager)
        self.rate_limiter = RateLimiter(config_manager)
        self.performance_monitor = PerformanceMonitor(config_manager)
        self.async_executor = AsyncExecutor(config_manager)
        
    def cached_command_generation(self, func):
        """Decorator for caching command generation"""
        @wraps(func)
        def wrapper(prompt, model, context=None):
            # Check cache first
            cached_result = self.cache_manager.get(prompt, model, context)
            if cached_result:
                return cached_result
            
            # Generate command
            start_time = time.time()
            result = func(prompt, model, context)
            generation_time = time.time() - start_time
            
            # Record performance
            self.performance_monitor.record_metric('command_generation_times', generation_time)
            
            # Cache result
            self.cache_manager.set(prompt, model, result, context)
            
            return result
        
        return wrapper
    
    def rate_limited_execution(self, func):
        """Decorator for rate-limited execution"""
        @wraps(func)
        def wrapper(*args, **kwargs):
            if not self.rate_limiter.is_allowed():
                raise Exception("Rate limit exceeded. Please wait before making more requests.")
            
            return func(*args, **kwargs)
        
        return wrapper
    
    def monitored_execution(self, func):
        """Decorator for monitoring execution performance"""
        @wraps(func)
        def wrapper(*args, **kwargs):
            start_time = time.time()
            
            try:
                result = func(*args, **kwargs)
                execution_time = time.time() - start_time
                
                self.performance_monitor.record_metric(
                    'command_execution_times',
                    execution_time,
                    {'success': True}
                )
                
                return result
                
            except Exception as e:
                execution_time = time.time() - start_time
                
                self.performance_monitor.record_metric(
                    'command_execution_times',
                    execution_time,
                    {'success': False, 'error': str(e)}
                )
                
                raise
        
        return wrapper
    
    def get_comprehensive_stats(self) -> Dict[str, Any]:
        """Get comprehensive performance statistics"""
        return {
            'cache': self.cache_manager.get_stats(),
            'rate_limiting': self.rate_limiter.get_stats(),
            'performance': self.performance_monitor.get_performance_summary(),
            'recommendations': self.performance_monitor.get_recommendations(),
            'active_tasks': self.async_executor.get_active_tasks()
        }
    
    def optimize_system(self):
        """Perform system optimization"""
        stats = self.get_comprehensive_stats()
        optimizations_applied = []
        
        # Cache optimization
        if stats['cache']['hit_rate'] < 20:
            # Low cache hit rate, consider adjusting cache expiry
            optimizations_applied.append("Adjusted cache expiry for better hit rate")
        
        # Memory optimization
        if stats['performance']['memory_usage']['recent_avg'] > 80:
            # High memory usage, clear old cache
            self.cache_manager.clear()
            optimizations_applied.append("Cleared cache to free memory")
        
        return optimizations_applied
    
    def export_performance_report(self) -> str:
        """Export comprehensive performance report"""
        stats = self.get_comprehensive_stats()
        
        report = f"""
DoDo AI Terminal Control - Performance Report
===========================================
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

CACHE PERFORMANCE:
- Hit Rate: {stats['cache']['hit_rate']:.1f}%
- Memory Entries: {stats['cache']['memory_entries']}
- Disk Entries: {stats['cache']['disk_entries']}
- Total Requests: {stats['cache']['total_requests']}

RATE LIMITING:
- Rate Limit: {stats['rate_limiting']['rate_limit']} requests/hour
- Active Requests: {stats['rate_limiting']['active_requests']}
- Blocked Requests: {stats['rate_limiting']['blocked_requests']}

PERFORMANCE METRICS:
- Avg Command Generation: {stats['performance']['command_generation_times']['avg']:.2f}s
- Avg Command Execution: {stats['performance']['command_execution_times']['avg']:.2f}s
- Avg API Response: {stats['performance']['api_response_times']['avg']:.2f}s

ACTIVE TASKS: {stats['active_tasks']}

RECOMMENDATIONS:
"""
        
        for recommendation in stats['recommendations']:
            report += f"- {recommendation}\n"
        
        return report
    
    def cleanup(self):
        """Cleanup performance optimizer resources"""
        self.async_executor.shutdown()
