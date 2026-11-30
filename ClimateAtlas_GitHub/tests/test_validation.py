import unittest

from server.validation import validate_request
from server.errors import ServiceError


class TestValidation(unittest.TestCase):

    def setUp(self):

        self.request = {
            "year": 2023,
            "lat": 39.63,
            "lon": 22.42
        }

    def check_error(self, request, code):

        with self.assertRaises(ServiceError) as error:
            validate_request(request)

        self.assertEqual(error.exception.code, code)

    def test_valid_request(self):

        result = validate_request(self.request)

        self.assertEqual(result, (2023, 39.63, 22.42))

    def test_invalid_year(self):

        self.request["year"] = 1800

        self.check_error(self.request, "INVALID_YEAR")

    def test_invalid_latitude(self):

        self.request["lat"] = 91

        self.check_error(
            self.request,
            "INVALID_COORDINATES"
        )

    def test_invalid_longitude(self):

        self.request["lon"] = 181

        self.check_error(
            self.request,
            "INVALID_COORDINATES"
        )

    def test_missing_parameter(self):

        del self.request["lon"]

        self.check_error(self.request, "INVALID_REQUEST")

    def test_invalid_type(self):

        self.request["year"] = "2023"

        self.check_error(self.request, "INVALID_REQUEST")

    def test_boolean(self):

        self.request["lat"] = True

        self.check_error(self.request, "INVALID_REQUEST")

    def test_invalid_object(self):

        self.check_error([], "INVALID_REQUEST")


if __name__ == "__main__":

    unittest.main()