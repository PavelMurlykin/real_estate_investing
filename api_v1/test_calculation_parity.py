"""Preserve the API schedules verified against the Django calculators before cutover."""

import hashlib
import json
from pathlib import Path

import pytest


BASE_PARAMETERS = {
    'propertyCost': '5000000.00',
    'priceAdjustmentType': 'discount',
    'priceAdjustmentUnit': 'percent',
    'priceAdjustmentValue': '0',
    'initialPaymentUnit': 'percent',
    'initialPaymentValue': '20',
    'initialPaymentDate': '2026-10-01',
    'mortgageTermMonths': 360,
    'annualRate': '15.00',
    'hasGracePeriod': False,
}

MARKET_CASES = [
    pytest.param({}, id='standard'),
    pytest.param({'priceAdjustmentValue': '3.37'}, id='discount-percent'),
    pytest.param({
        'priceAdjustmentType': 'markup', 'priceAdjustmentUnit': 'rubles',
        'priceAdjustmentValue': '123456.78',
    }, id='markup-rubles'),
    pytest.param({
        'initialPaymentUnit': 'rubles', 'initialPaymentValue': '1234567.89',
    }, id='down-payment-rubles'),
    pytest.param({
        'hasGracePeriod': True, 'gracePeriodTermMonths': 12,
        'gracePeriodRate': '6.00',
    }, id='grace'),
    pytest.param({
        'mortgageTermMonths': 13, 'initialPaymentDate': '2028-01-31',
    }, id='leap-year-end-of-month'),
    pytest.param({'initialPaymentValue': '0'}, id='zero-down-payment'),
    pytest.param({'initialPaymentValue': '100'}, id='full-down-payment'),
    pytest.param({'mortgageTermMonths': 600}, id='maximum-term'),
    pytest.param({'annualRate': '0'}, id='zero-interest'),
    pytest.param({
        'annualRate': '100', 'mortgageTermMonths': 600,
    }, id='maximum-rate-and-term'),
    pytest.param({
        'propertyCost': '9999999999999.99', 'annualRate': '0.01',
    }, id='maximum-price-and-low-rate'),
    pytest.param({
        'propertyCost': '9999999999999.99', 'annualRate': '100',
        'mortgageTermMonths': 600,
    }, id='maximum-price-rate-and-term'),
    pytest.param({
        'hasGracePeriod': True, 'gracePeriodTermMonths': 12,
        'gracePeriodRate': '0',
    }, id='zero-grace-interest'),
]

TRENCH_CASES = [
    pytest.param([
        {'date': '2026-10-01', 'amountUnit': 'percent',
         'amountValue': None, 'annualRate': '15'},
    ], id='single'),
    pytest.param([
        {'date': '2026-10-01', 'amountUnit': 'percent',
         'amountValue': '30', 'annualRate': '1'},
        {'date': '2027-10-01', 'amountUnit': 'percent',
         'amountValue': None, 'annualRate': '15'},
    ], id='two'),
    pytest.param([
        {'date': '2026-10-01', 'amountUnit': 'rubles',
         'amountValue': '123456.78', 'annualRate': '1'},
        {'date': '2027-04-01', 'amountUnit': 'rubles',
         'amountValue': None, 'annualRate': '15'},
    ], id='rubles'),
    pytest.param([
        {'date': f'{2026 + index}-10-01', 'amountUnit': 'percent',
         'amountValue': '15' if index < 4 else None,
         'annualRate': str(index + 1)}
        for index in range(5)
    ], id='five'),
    pytest.param([
        {'date': '2026-10-01', 'amountUnit': 'percent',
         'amountValue': '90', 'annualRate': '30'},
        {'date': '2027-10-01', 'amountUnit': 'percent',
         'amountValue': None, 'annualRate': '1'},
    ], id='decreasing-rate'),
    pytest.param([
        {'date': '2026-10-01', 'amountUnit': 'percent',
         'amountValue': '30', 'annualRate': '0'},
        {'date': '2027-10-01', 'amountUnit': 'percent',
         'amountValue': None, 'annualRate': '0'},
    ], id='zero-interest'),
]


# Captured from the API only after verifying every summary field and payment
# against the legacy result. The digest covers all dates and amounts, in order.
REFERENCE_RESULTS = json.loads(
    Path(__file__).with_name('calculation_parity_reference.json').read_text(encoding='utf-8')
)
PAYMENT_FIELDS = (
    'paymentNumber', 'paymentDate', 'paymentAmount', 'interestAmount',
    'principalAmount', 'remainingDebt',
)


def assert_reference_calculation(client, parameters, calculation_type, case):
    """Match the summary and every payment for a fixed calculation."""
    prefix = '/api/v1/mortgage/trench/' if calculation_type == 'trench' else '/api/v1/mortgage/'
    response = client.post(prefix + 'calculate/', parameters, content_type='application/json')
    assert response.status_code == 200, response.content
    payload = response.json()
    expected = REFERENCE_RESULTS[f'{calculation_type}:{case}']
    assert {field: payload['summary'][field] for field in expected['summary']} == expected['summary']
    schedule = [[row[field] for field in PAYMENT_FIELDS] for row in payload['schedule']]
    assert len(schedule) == expected['rows']
    assert hashlib.sha256(
        json.dumps(schedule, separators=(',', ':')).encode(),
    ).hexdigest() == expected['schedule']


@pytest.mark.django_db
@pytest.mark.parametrize('overrides', MARKET_CASES)
def test_market_schedule_matches_reference(client, overrides, request):
    """Preserve discounts, grace periods, date boundaries and precision."""
    assert_reference_calculation(client, BASE_PARAMETERS | overrides, 'market', request.node.callspec.id)


@pytest.mark.django_db
@pytest.mark.parametrize('trenches', TRENCH_CASES)
def test_trench_schedule_matches_reference(client, trenches, request):
    """Preserve the schedule for up to five tranches, including zero interest."""
    assert_reference_calculation(
        client, BASE_PARAMETERS | {'trenches': trenches}, 'trench', request.node.callspec.id,
    )
