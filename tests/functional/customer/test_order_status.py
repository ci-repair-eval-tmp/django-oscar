from http import client as http_client

from django.urls import reverse

from oscar.test.factories import create_order
from oscar.test.testcases import WebTestCase


class TestAnAnonymousUser(WebTestCase):
    email = "test@example.com"

    def setUp(self):
        super().setUp()
        self.order = create_order(guest_email=self.email)

    def get_order_status_url(self, order_number=None, order_hash=None):
        return reverse(
            "customer:anon-order",
            kwargs={
                "order_number": order_number or self.order.number,
                "hash": order_hash or self.order.verification_hash(),
            },
        )

    def get_order_status_form_url(self, order_number=None, order_hash=None):
        return reverse(
            "customer:anon-order-form",
            kwargs={
                "order_number": order_number or self.order.number,
                "hash": order_hash or self.order.verification_hash(),
            },
        )

    def submit_email(self, url, email):
        form = self.app.get(url).forms[0]
        form["email"] = email
        return form.submit()

    def test_redirects_to_form_when_requesting_an_unknown_order(self):
        response = self.app.get(
            self.get_order_status_url(order_number=1000, order_hash="1231231232")
        )
        self.assertRedirectsTo(
            response,
            "customer:anon-order-form",
            kwargs={"order_number": 1000, "hash": "1231231232"},
        )

    def test_redirects_to_form_when_using_an_incorrect_hash(self):
        response = self.app.get(self.get_order_status_url(order_hash="bad"))
        self.assertRedirectsTo(
            response,
            "customer:anon-order-form",
            kwargs={"order_number": self.order.number, "hash": "bad"},
        )

    def test_redirects_to_form_when_the_email_has_not_been_verified(self):
        response = self.app.get(self.get_order_status_url())
        self.assertRedirectsTo(
            response,
            "customer:anon-order-form",
            kwargs={
                "order_number": self.order.number,
                "hash": self.order.verification_hash(),
            },
        )

    def test_can_see_order_status_after_verifying_the_email(self):
        response = self.submit_email(
            self.get_order_status_form_url(), self.order.email
        )
        self.assertRedirectsTo(
            response,
            "customer:anon-order",
            kwargs={
                "order_number": self.order.number,
                "hash": self.order.verification_hash(),
            },
        )

        response = response.follow()
        self.assertEqual(http_client.OK, response.status_code)
        self.assertEqual(self.order, response.context["order"])

    def test_cannot_see_order_status_with_an_incorrect_email(self):
        response = self.submit_email(
            self.get_order_status_form_url(), "someone-else@example.com"
        )
        self.assertEqual(http_client.OK, response.status_code)
        self.assertContains(response, "Order not found")

        # The failed attempt must not grant access to the order
        response = self.app.get(self.get_order_status_url())
        self.assertRedirectsTo(
            response,
            "customer:anon-order-form",
            kwargs={
                "order_number": self.order.number,
                "hash": self.order.verification_hash(),
            },
        )
