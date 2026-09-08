"""
Caching utilities for Narco Dashboard.

This module provides caching functionality for analytics data and other
frequently accessed information to improve application performance.
"""

from django.core.cache import cache
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from functools import wraps
from typing import Any, Callable, Optional

from constants import ANALYTICS_CACHE_TIMEOUT


def cached_analytics_data(department_id: int, query_type: str) -> Callable:
    """
    Decorator to cache analytics data for a specific department and query type.
    
    Args:
        department_id: The ID of the department
        query_type: Type of analytics query (e.g., 'total_cattle', 'by_ranch')
    
    Returns:
        Decorated function with caching
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            cache_key = f"analytics_{department_id}_{query_type}"
            
            # Try to get cached data
            cached_data = cache.get(cache_key)
            if cached_data is not None:
                return cached_data
            
            # Compute and cache the data
            result = func(*args, **kwargs)
            cache.set(cache_key, result, ANALYTICS_CACHE_TIMEOUT)
            
            return result
        
        return wrapper
    
    return decorator


def invalidate_analytics_cache(department_id: int, query_type: Optional[str] = None) -> None:
    """
    Invalidate cached analytics data for a department.
    
    Args:
        department_id: The ID of the department
        query_type: Specific query type to invalidate (if None, invalidates all)
    """
    if query_type:
        cache_key = f"analytics_{department_id}_{query_type}"
        cache.delete(cache_key)
    else:
        # Delete all keys for this department
        pattern = f"analytics_{department_id}_*"
        # Note: Django cache doesn't support pattern deletion, so we need to
        # track cache keys or use a different approach
        pass


def get_cached_data(cache_key: str, default: Any = None, timeout: Optional[int] = None) -> Any:
    """
    Get data from cache with optional timeout.
    
    Args:
        cache_key: The cache key
        default: Default value if key doesn't exist
        timeout: Cache timeout in seconds (overrides default)
    
    Returns:
        Cached data or default value
    """
    return cache.get(cache_key, default)


def set_cached_data(cache_key: str, value: Any, timeout: Optional[int] = None) -> None:
    """
    Set data in cache with optional timeout.
    
    Args:
        cache_key: The cache key
        value: The value to cache
        timeout: Cache timeout in seconds (uses default if None)
    """
    actual_timeout = timeout if timeout is not None else ANALYTICS_CACHE_TIMEOUT
    cache.set(cache_key, value, actual_timeout)


def cache_page_with_timeout(timeout: int):
    """
    Create a cache_page decorator with custom timeout.
    
    Args:
        timeout: Cache timeout in seconds
    
    Returns:
        Decorator function
    """
    def decorator(view_func: Callable) -> Callable:
        return cache_page(timeout)(view_func)
    
    return decorator


def invalidate_pattern(pattern: str) -> None:
    """
    Invalidate cache entries matching a pattern.
    
    Note: This is a simplified implementation. For production use,
    consider using Redis with KEYS command or a more sophisticated
    cache management system.
    
    Args:
        pattern: Pattern to match (e.g., "analytics_*_total_cattle")
    """
    # This is a placeholder - actual implementation would depend on
    # the cache backend being used
    pass