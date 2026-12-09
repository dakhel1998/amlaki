from decimal import Decimal

from rest_framework.renderers import JSONRenderer
from rest_framework.utils.encoders import JSONEncoder


class DecimalStringEncoder(JSONEncoder):
    """Money is sent as exact decimal strings, never as binary floats."""

    def default(self, obj):
        if isinstance(obj, Decimal):
            return format(obj, "f")
        return super().default(obj)


class MoneyJSONRenderer(JSONRenderer):
    encoder_class = DecimalStringEncoder
