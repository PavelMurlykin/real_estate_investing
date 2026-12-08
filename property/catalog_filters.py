def apply_property_numeric_filters(queryset, filters):
    """Apply inclusive bounds, with exact values as a fallback for old links."""
    for field in ('area', 'property_cost'):
        lower = filters.get(f'{field}_from')
        upper = filters.get(f'{field}_to')
        if lower is None and upper is None:
            exact = filters.get(field)
            if exact is not None:
                queryset = queryset.filter(**{field: exact})
        if lower is not None:
            queryset = queryset.filter(**{f'{field}__gte': lower})
        if upper is not None:
            queryset = queryset.filter(**{f'{field}__lte': upper})
    return queryset
