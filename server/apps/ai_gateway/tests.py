from decimal import Decimal
from django.test import SimpleTestCase
from .views import _estimated_cost

class AICostEstimationTests(SimpleTestCase):
    def test_cost_estimate_uses_input_and_output_prices(self):
        class Provider:
            input_cost_per_million = Decimal("2.00")
            output_cost_per_million = Decimal("8.00")
        # 400 chars ~= 100 input tokens; output cap is 100 tokens.
        self.assertEqual(_estimated_cost(Provider(), 400, 100), Decimal("0.00100000"))

    def test_zero_prices_produce_zero_estimate(self):
        class Provider:
            input_cost_per_million = Decimal("0")
            output_cost_per_million = Decimal("0")
        self.assertEqual(_estimated_cost(Provider(), 400, 100), Decimal("0E-8"))
