import re
from marshmallow import Schema, fields, validate, pre_load, ValidationError, EXCLUDE
from models.user import ALL_ROLES

USERNAME_RE = re.compile(r"^[a-z0-9_.]{3,30}$")

#Reuseable fields

class Username(fields.String):
    """Trims, lowercases, and checks the allowed characters."""
    def _deserialize(self, value, attr, data, **kwargs):
        value = super()._deserialize(value, attr, data, **kwargs).strip().lower()
        if not USERNAME_RE.match(value):
            raise ValidationError("Must be 3-30 characters: letters, numbers, _ or .")
        return value


class Name(fields.String):
    def _deserialize(self, value, attr, data, **kwargs):
        value = super()._deserialize(value, attr, data, **kwargs).strip()
        if not 1 <= len(value) <= 120:
            raise ValidationError("Must be 1-120 characters")
        return value


class Password(fields.String):
    def _deserialize(self, value, attr, data, **kwargs):
        value = super()._deserialize(value, attr, data, **kwargs)
        if len(value) < 8:
            raise ValidationError("Must be at least 8 characters")
        if len(value.encode("utf-8")) > 72:
            raise ValidationError("Must be at most 72 bytes (bcrypt limit)")
        return value


class LoginSchema(Schema):
    email = fields.Email(required=True)
    password = fields.String(required=True)

class ChangePasswordSchema(Schema):
    old_password = fields.String(required=True)
    new_password = Password(required=True)
    confirm_password = fields.String(required=True)


class ChangeUsernameSchema(Schema):
    username = Username(required=True)
    password = fields.String(required=True)


class VerifyRecoveryCodeSchema(Schema):
    username = Username(required=True)
    recovery_code = fields.String(required=True)


class SetNewPasswordSchema(Schema):
    reset_token = fields.String(required=True)
    new_password = Password(required=True)
    confirm_password = fields.String(required=True)

#  input schemas: account management (GM only)

class RegisterEmployeeSchema(Schema):
    name = Name(required=True)
    username = Username(required=True)
    role = fields.String(required=True, validate=validate.OneOf(ALL_ROLES))
    email = fields.Email(allow_none=True)
    password = Password()          # optional: a temporary one is generated if missing


class ChangeDetailsSchema(Schema):
    name = Name()
    username = Username()
    email = fields.Email(allow_none=True)
    role = fields.String(validate=validate.OneOf(ALL_ROLES))


#  output schema

class UserSchema(Schema):
    """Output only. password_hash and recovery fields are never listed, so they can't leak."""
    id = fields.Int(dump_only=True)
    branch_name = fields.String(dump_only=True)
    name = fields.String(dump_only=True)
    username = fields.String(dump_only=True)
    email = fields.String(dump_only=True, allow_none=True)
    role = fields.String(dump_only=True)
    is_active = fields.Boolean(dump_only=True)
    must_change_password = fields.Boolean(dump_only=True)
    created_at = fields.DateTime(dump_only=True)

user_schema = UserSchema()
users_schema = UserSchema(many=True)