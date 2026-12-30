from http import client as http_client

from django.urls import reverse

from oscar.test.factories import create_order
from oscar.test.testcases import WebTestCase


class TestAnAnonymousUser(WebTestCase):
    """
    Access to the status of an order placed as a guest is protected by both
    the signed hash in the URL and the email address used to place the order.
    """

    def setUp(self):
        super().setUp()
        self.order = create_order(guest_email="testuser@example.com")

    def get_order_status_url(self, order_number=None, hash=None):
        if order_number is None:
            order_number = self.order.number
        if hash is None:
            hash = self.order.verification_hash()
        return reverse(
            "customer:anon-order",
            kwargs={"order_number": order_number, "hash": hash},
        )

    def get_order_status_form_url(self, order_number=None, hash=None):
        if order_number is None:
            order_number = self.order.number
        if hash is None:
            hash = self.order.verification_hash()
        return reverse(
            "customer:anon-order-form",
            kwargs={"order_number": order_number, "hash": hash},
        )

    def test_gets_redirected_to_form_when_requesting_an_unknown_order(self):
        path = reverse(
            "customer:anon-order", kwargs={"order_number": 1000, "hash": "1231231232"}
        )
        response = self.app.get(path, status="*")
        # The order number and hash alone are no longer sufficient to access an
        # order, so an unknown order is redirected to the email form.
        self.assertIsRedirect(
            response,
            reverse(
                "customer:anon-order-form",
                kwargs={"order_number": 1000, "hash": "1231231232"},
            ),
        )

    def test_gets_redirected_to_form_when_using_incorrect_hash(self):
        response = self.app.get(self.get_order_status_url(hash="bad"), status="*")
        self.assertIsRedirect(response, self.get_order_status_form_url(hash="bad"))

    def test_can_see_order_status_after_entering_email(self):
        # The order status page redirects to the email form until the email
        # address used for the order has been verified.
        response = self.app.get(self.get_order_status_url(), status="*")
        self.assertIsRedirect(response, self.get_order_status_form_url())

        form_page = self.app.get(self.get_order_status_form_url())
        form = form_page.forms["anon_order_form"]
        form["email"] = self.order.email
        response = form.submit()
        self.assertIsRedirect(response, self.get_order_status_url())

        response = response.follow()
        self.assertEqual(http_client.OK, response.status_code)

    def test_gets_an_error_when_entering_an_incorrect_email(self):
        form_page = self.app.get(self.get_order_status_form_url())
        form = form_page.forms["anon_order_form"]
        form["email"] = "someone-else@example.com"
        response = form.submit()
        self.assertEqual(http_client.OK, response.status_code)
        self.assertIn(b"Order not found", response.body)
