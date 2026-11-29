"""Schema for validating login requests."""
from marshmallow import Schema, fields, validate


class LoginSchema(Schema):
    """Schema for validating the credentials sent to POST /auth/login."""

    username = fields.Str(
        required=True,
        validate=validate.Length(min=1, error="Username is required"),
        error_messages={'required': 'Username is required'}
    )
    password = fields.Str(
        required=True,
        load_only=True,
        validate=validate.Length(min=1, error="Password is required"),
        error_messages={'required': 'Password is required'}
    )
