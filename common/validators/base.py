"""
Base validator class.

Validators check *shape and business-rule correctness of input data* before
a service acts on it. They are distinct from DRF serializer field validation
(type/format checks) — a validator here answers questions like "is this date
range valid for this employee's contract?" rather than "is this a valid date?".

Each validator exposes `validate(...)` and raises
`common.exceptions.ValidationFailure` on failure; it returns nothing (or the
cleaned data) on success. Validators are stateless and reusable from both
services and, where useful, serializers.
"""


class BaseValidator:
    @staticmethod
    def require(condition: bool, message: str, **context):
        from common.exceptions import ValidationFailure
        if not condition:
            raise ValidationFailure(message, **context)
