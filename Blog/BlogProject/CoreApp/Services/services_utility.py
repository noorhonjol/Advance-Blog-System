import hashlib
from dataclasses import dataclass
from enum import Enum
from functools import wraps
from typing import Optional, Any
from django.core.cache import cache
from django.db import OperationalError
from rest_framework.exceptions import APIException, PermissionDenied, ValidationError, NotFound


class ResponseMessage(Enum):
    UnknownError = 'Unknown Error Please Try Again'
    WarningUser = 'you have a warning'
    DuplicatedPost = 'This post already exists'
    GetSuccessfully = 'Get Successfully'
    DeleteSuccessfully = 'Delete Successfully'
    CreatedSuccessfully = 'Object Created Successfully'
    PermissionDenied = 'Permission Denied'
    UserNotLoggedIn = 'You Are Not Logged In'
    UserNotAuthorized = 'User Not Authorized'
    BadRequest = 'Bad Request'
    NotFound = 'Not Found'
    BlockedUser = 'You are blocked'
    ReachPostLimit = 'You are reaching posting limit today'
    ReachPostViewLimit = 'You are reaching the limit on viewing posts for today'
    Successful = 'Successful'


@dataclass
class ServiceResponse:
    success: bool
    message: ResponseMessage
    data: Optional[Any] = None


def handle_service_errors(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except OperationalError as e:
            print(f"Operational error: {e}")  # Log the error for debugging
            return ServiceResponse(False, data=None, message=ResponseMessage.WarningUser)
        except Exception as e:
            print(f"Unhandled exception: {e}")  # Log the exception for debugging
            return ServiceResponse(False, data=None, message=ResponseMessage.WarningUser)

    return wrapper


def get_or_set_cache(key, fn, timeout):
    cached_data = cache.get(key)
    if cached_data:
        return cached_data
    data = fn()
    cache.set(key, data, timeout)
    return data


def map_response_to_exception(response_message):
    if response_message == ResponseMessage.UnknownError:
        return APIException(detail=response_message.value)

    elif response_message == ResponseMessage.WarningUser:
        return ValidationError(detail=response_message.value)

    elif response_message == ResponseMessage.DuplicatedPost:
        return ValidationError(detail=response_message.value)

    elif response_message == ResponseMessage.PermissionDenied:
        return PermissionDenied(detail=response_message.value)

    elif response_message == ResponseMessage.UserNotLoggedIn:
        return PermissionDenied(detail=response_message.value)

    elif response_message == ResponseMessage.UserNotAuthorized:
        return PermissionDenied(detail=response_message.value)

    elif response_message == ResponseMessage.BadRequest:
        return ValidationError(detail=response_message.value)

    elif response_message == ResponseMessage.NotFound:
        return NotFound(detail=response_message.value)

    elif response_message == ResponseMessage.BlockedUser:
        return PermissionDenied(detail=response_message.value)

    elif response_message == ResponseMessage.ReachPostLimit:
        return ValidationError(detail=response_message.value)

    elif response_message == ResponseMessage.ReachPostViewLimit:
        return ValidationError(detail=response_message.value)

    else:
        return APIException(detail="An unexpected error occurred.")
