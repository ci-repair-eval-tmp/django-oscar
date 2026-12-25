from http import client as http_client

from django.urls import reverse

from oscar.test.factories import create_order
from oscar.test.testcases import WebTestCase

GUEST_EMAIL = "guest@example.com"


class TestAnAnonymousUser(WebTestCase):
    def create_guest_order(self):
        return create_order(guest_email=GUEST_EMAIL)

    def order_status_url(self, order):
        return reverse(
            "customer:anon-order",
            kwargs={"order_number": order.number, "hash": order.verification_hash()},
        )

    def order_status_form_url(self, order, hash=None):
        return reverse(
            "customer:anon-order-form",
            kwargs={
                "order_number": order.number,
                "hash": hash or order.verification_hash(),
            },
        )

    def submit_email(self, order, email, hash=None):
        page = self.app.get(self.order_status_form_url(order, hash=hash))
        form = page.forms["anon_order_form"]
        form["email"] = email
        return form.submit()

    def test_gets_a_404_when_requesting_an_unknown_order(self):
        path = reverse(
            "customer:anon-order", kwargs={"order_number": 1000, "hash": "1231231232"}
        )
        response = self.app.get(path, status="*")
        self.assertEqual(http_client.NOT_FOUND, response.status_code)

    def test_gets_404_when_using_incorrect_hash(self):
        order = self.create_guest_order()
        path = reverse(
            "customer:anon-order", kwargs={"order_number": order.number, "hash": "bad"}
        )
        response = self.app.get(path, status="*")
        self.assertEqual(http_client.NOT_FOUND, response.status_code)

    def test_redirects_to_form_when_email_has_not_been_provided(self):
        order = self.create_guest_order()
        response = self.app.get(self.order_status_url(order))
        self.assertEqual(http_client.FOUND, response.status_code)
        self.assertIn("order-status-form", response.location)

    def test_can_see_order_status_after_providing_the_email(self):
        order = self.create_guest_order()
        response = self.submit_email(order, GUEST_EMAIL)
        self.assertEqual(http_client.FOUND, response.status_code)
        response = response.follow()
        self.assertEqual(http_client.OK, response.status_code)

    def test_cannot_see_order_status_with_an_incorrect_email(self):
        order = self.create_guest_order()
        response = self.submit_email(order, "someone-else@example.com")
        self.assertEqual(http_client.OK, response.status_code)
        self.assertIn("Order not found", response)

    def test_cannot_see_order_status_with_an_incorrect_hash(self):
        order = self.create_guest_order()
        response = self.submit_email(order, GUEST_EMAIL, hash="bad")
        self.assertEqual(http_client.OK, response.status_code)
        self.assertIn("Order not found", response)
