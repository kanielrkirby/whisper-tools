"""
Utility functions and decorators.
"""
import functools
import logging


# Custom exceptions for different severity levels
class WhispasteWarning(Exception):
    """Handled failures with fallbacks available (logged as WARNING)"""
    pass


class WhispasteError(Exception):
    """Critical failures that stop the operation (logged as ERROR)"""
    pass


class LogDecorator:
    """
    Decorator for automatic logging based on success/exception type.
    
    Usage:
        @logged("Operation Name")
        def some_operation():
            # Success (returns normally) -> DEBUG
            # raise WhispasteWarning("msg") -> WARNING
            # raise WhispasteError("msg") -> ERROR
            # raise Exception("msg") -> CRITICAL
    """
    
    def __call__(self, label):
        """Create decorator with the given label"""
        def decorator(func):
            @functools.wraps(func)
            def wrapper(*args, **kwargs):
                # Lazy import to avoid circular dependency
                from .system import _get_logger
                
                logger = _get_logger()
                name = label or func.__name__
                
                # Format arguments for logging
                arg_strs = []
                for arg in args[1:]:  # Skip 'self' or 'cls'
                    if isinstance(arg, str) and len(arg) > 50:
                        arg_strs.append(f"<{len(arg)} chars>")
                    else:
                        arg_strs.append(repr(arg))
                for key, val in kwargs.items():
                    if isinstance(val, str) and len(val) > 50:
                        arg_strs.append(f"{key}=<{len(val)} chars>")
                    else:
                        arg_strs.append(f"{key}={val!r}")
                
                args_repr = f" ({', '.join(arg_strs)})" if arg_strs else ""
                
                try:
                    result = func(*args, **kwargs)
                    # Success - log at DEBUG
                    logger.debug(f"{name}{args_repr} -> OK")
                    return result
                    
                except WhispasteWarning as e:
                    # Handled failure with fallback - log at WARNING
                    logger.warning(f"{name}{args_repr} -> {e}")
                    raise
                    
                except WhispasteError as e:
                    # Critical failure - log at ERROR
                    logger.error(f"{name}{args_repr} -> {e}")
                    raise
                    
                except Exception as e:
                    # Unexpected exception - log at CRITICAL
                    logger.critical(f"{name}{args_repr} -> UNEXPECTED: {e}")
                    raise
                    
            return wrapper
        return decorator


# Create singleton instance
logged = LogDecorator()
