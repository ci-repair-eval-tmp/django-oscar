from http import client as http_client

from django.urls import reverse

from oscar.test.factories import create_order
from oscar.test.testcases import WebTestCase


class TestAnAnonymousUser(WebTestCase):
    email = "guest@example.com"

    def setUp(self):
        super().setUp()
        self.order = create_order(guest_email=self.email)

    def order_status_path(self, order_number=None, verification_hash=None):
        return reverse(
            "customer:anon-order",
            kwargs={
                "order_number": order_number or self.order.number,
                "hash": verification_hash or self.order.verification_hash(),
            },
        )

    def order_status_form_path(self):
        return reverse(
            "customer:anon-order-form",
            kwargs={
                "order_number": self.order.number,
                "hash": self.order.verification_hash(),
            },
        )

    def test_redirects_to_form_when_requesting_an_unknown_order(self):
        path = self.order_status_path(order_number=1000, verification_hash="1231231232")
        response = self.app.get(path, status="*")
        self.assertRedirectsTo(
            response,
            "customer:anon-order-form",
            kwargs={"order_number": 1000, "hash": "1231231232"},
        )

    def test_redirects_to_form_when_email_is_not_set(self):
        response = self.app.get(self.order_status_path(), status="*")
        self.assertRedirectsTo(
            response,
            "customer:anon-order-form",
            kwargs={
                "order_number": self.order.number,
                "hash": self.order.verification_hash(),
            },
        )

    def test_shows_the_email_form(self):
        response = self.app.get(self.order_status_form_path())
        self.assertEqual(http_client.OK, response.status_code)

    def test_can_see_order_status_after_providing_the_email(self):
        response = self.app.post(
            self.order_status_form_path(), params={"email": self.email}, status="*"
        )
        self.assertRedirectsTo(
            response,
            "customer:anon-order",
            kwargs={
                "order_number": self.order.number,
                "hash": self.order.verification_hash(),
            },
        )

        response = self.app.get(self.order_status_path())
        self.assertEqual(http_client.OK, response.status_code)

    def test_shows_an_error_when_the_email_does_not_match(self):
        response = self.app.post(
            self.order_status_form_path(),
            params={"email": "someone-else@example.com"},
        )
        self.assertEqual(http_client.OK, response.status_code)
        self.assertIn("Order not found", response.content.decode("utf8"))

    def test_redirects_to_form_when_using_an_incorrect_hash(self):
        response = self.app.get(
            self.order_status_path(verification_hash="bad"), status="*"
        )
        self.assertRedirectsTo(
            response,
            "customer:anon-order-form",
            kwargs={"order_number": self.order.number, "hash": "bad"},
        )
