from http import client as http_client

from django.urls import reverse

from oscar.test.factories import create_order
from oscar.test.testcases import WebTestCase


class TestAnAnonymousUser(WebTestCase):
    def detail_url(self, order_number, hash):
        return reverse(
            "customer:anon-order",
            kwargs={"order_number": order_number, "hash": hash},
        )

    def form_url(self, order_number, hash):
        return reverse(
            "customer:anon-order-form",
            kwargs={"order_number": order_number, "hash": hash},
        )

    def test_redirects_to_the_form_when_requesting_an_unknown_order(self):
        path = self.detail_url(1000, "1231231232")
        response = self.app.get(path, status="*")
        self.assertEqual(http_client.FOUND, response.status_code)
        self.assertEqual(self.form_url(1000, "1231231232"), response.location)

    def test_redirects_to_the_form_when_using_incorrect_hash(self):
        order = create_order()
        path = self.detail_url(order.number, "bad")
        response = self.app.get(path, status="*")
        self.assertEqual(http_client.FOUND, response.status_code)
        self.assertEqual(self.form_url(order.number, "bad"), response.location)

    def test_can_see_order_status_after_entering_the_order_email(self):
        order = create_order(guest_email="guest@example.com")
        hash = order.verification_hash()
        path = self.detail_url(order.number, hash)

        # The order status is not accessible without the email address.
        response = self.app.get(path, status="*")
        self.assertEqual(http_client.FOUND, response.status_code)

        form = self.app.get(self.form_url(order.number, hash)).forms[0]
        form["email"] = order.email
        response = form.submit()
        self.assertEqual(http_client.OK, response.status_code)
        self.assertEqual(path, response.request.path)

    def test_cannot_see_order_status_with_an_incorrect_email(self):
        order = create_order(guest_email="guest@example.com")
        hash = order.verification_hash()

        form = self.app.get(self.form_url(order.number, hash)).forms[0]
        form["email"] = "someone-else@example.com"
        response = form.submit()
        self.assertEqual(http_client.OK, response.status_code)
        self.assertContains(response, "Order not found")

        # A failed attempt does not grant access to the order status page.
        response = self.app.get(self.detail_url(order.number, hash), status="*")
        self.assertEqual(http_client.FOUND, response.status_code)
