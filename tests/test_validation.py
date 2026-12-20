import unittest
from src.validation import validate_inputs

RANGES = {"Temperature": (25, 38), "Humidity": (50, 72), "Moisture": (25, 65),
          "Nitrogen": (0, 42), "Phosphorus": (0, 42), "Potassium": (0, 19)}
CATS = {"Soil Type": ["Sandy", "Loamy"], "Crop Type": ["Maize", "Wheat"]}
GOOD = {"Temperature": "30", "Humidity": "60", "Moisture": "40", "Nitrogen": "10",
        "Phosphorus": "10", "Potassium": "5", "Soil Type": "sandy", "Crop Type": "Maize"}


class TestValidation(unittest.TestCase):
    def test_valid(self):
        clean, errors = validate_inputs(GOOD, RANGES, CATS)
        self.assertEqual(errors, {})
        self.assertEqual(clean["Soil Type"], "Sandy")  # case-insensitive match
        self.assertEqual(clean["Temperature"], 30.0)

    def test_empty_fields(self):
        _, errors = validate_inputs({}, RANGES, CATS)
        self.assertEqual(len(errors), 8)

    def test_non_numeric_and_nan(self):
        for bad in ("abc", "nan", "inf", "1e999"):
            _, errors = validate_inputs({**GOOD, "Nitrogen": bad}, RANGES, CATS)
            self.assertIn("Nitrogen", errors, bad)

    def test_negative_nutrient(self):
        _, errors = validate_inputs({**GOOD, "Potassium": "-1"}, RANGES, CATS)
        self.assertIn("cannot be negative", errors["Potassium"])

    def test_out_of_dataset_range(self):
        _, errors = validate_inputs({**GOOD, "Temperature": "99"}, RANGES, CATS)
        self.assertIn("outside the range", errors["Temperature"])

    def test_percent_physical_limit(self):
        _, errors = validate_inputs({**GOOD, "Humidity": "150"}, {}, CATS)
        self.assertIn("Humidity", errors)

    def test_unsupported_category(self):
        _, errors = validate_inputs({**GOOD, "Crop Type": "Dragonfruit"}, RANGES, CATS)
        self.assertIn("Crop Type", errors)

    def test_comma_decimal(self):
        clean, errors = validate_inputs({**GOOD, "Temperature": "30,5"}, RANGES, CATS)
        self.assertEqual(errors, {})
        self.assertEqual(clean["Temperature"], 30.5)


if __name__ == "__main__":
    unittest.main()
