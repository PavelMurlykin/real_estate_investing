from decimal import Decimal, InvalidOperation
from django.db.models import DecimalField, ExpressionWrapper, F, Value


def _prefixed(field, prefix):
    if field == 'table_initial_payment_amount':
        return field
    return f'{prefix}{field}' if prefix else field


def annotate_calculation_table_values(queryset, prefix=''):
    return queryset.annotate(
        table_initial_payment_amount=ExpressionWrapper(
            F(_prefixed('final_property_cost', prefix))
            * F(_prefixed('initial_payment_percent', prefix))
            / Value(Decimal('100')),
            output_field=DecimalField(max_digits=15, decimal_places=2),
        )
    )


def format_currency(value):
    """
    Форматирует число как валюту с разделителями разрядов и двумя
    десятичными знаками.
    """
    if value is None:
        return ''

    try:
        numeric_value = value if isinstance(value, Decimal) else float(value)
        return f'{numeric_value:,.2f}'.replace(',', ' ').replace('.', ',')
    except (ValueError, TypeError):
        return str(value)


def format_compact_decimal(value):
    """Форматирует десятичное число без незначащих нулей."""
    if value is None:
        return ''

    try:
        decimal_value = Decimal(str(value))
    except (InvalidOperation, ValueError):
        return str(value)

    normalized_value = decimal_value.normalize()
    if normalized_value == normalized_value.to_integral():
        return str(normalized_value.quantize(Decimal('1')))
    return format(normalized_value, 'f').replace('.', ',')


def format_years_label(value):
    try:
        years = int(value)
    except (TypeError, ValueError):
        return ''

    remainder_100 = years % 100
    remainder_10 = years % 10
    if 11 <= remainder_100 <= 14:
        label = 'лет'
    elif remainder_10 == 1:
        label = 'год'
    elif 2 <= remainder_10 <= 4:
        label = 'года'
    else:
        label = 'лет'

    return f'{years} {label}'
