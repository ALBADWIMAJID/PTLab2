from django.test import TestCase


class IndexPageTestCase(TestCase):
    def test_webpage_accessibility(self):
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
