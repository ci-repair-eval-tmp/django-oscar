from http import client as http_client

from django.urls import reverse

from oscar.test.factories import create_order
from oscar.test.testcases import WebTestCase


class TestAnAnonymousUser(WebTestCase):
    is_anonymous = True
    csrf_checks = False

    def setUp(self):
        super().setUp()
        self.order = create_order(guest_email="guest@example.com")
        self.order_kwargs = {
            "order_number": self.order.number,
            "hash": self.order.verification_hash(),
        }

    def test_redirects_to_form_when_requesting_an_unknown_order(self):
        kwargs = {"order_number": 1000, "hash": "1231231232"}
        response = self.app.get(
            reverse("customer:anon-order", kwargs=kwargs), status="*"
        )
        self.assertRedirectsTo(response, "customer:anon-order-form", kwargs=kwargs)

    def test_redirects_to_form_when_email_is_not_provided(self):
        response = self.app.get(
            reverse("customer:anon-order", kwargs=self.order_kwargs), status="*"
        )
        self.assertRedirectsTo(
            response, "customer:anon-order-form", kwargs=self.order_kwargs
        )

    def test_can_see_order_status(self):
        response = self.post(
            reverse("customer:anon-order-form", kwargs=self.order_kwargs),
            params={"email": self.order.email},
        )
        self.assertRedirectsTo(
            response, "customer:anon-order", kwargs=self.order_kwargs
        )
        order_status = response.follow()
        self.assertEqual(http_client.OK, order_status.status_code)
        self.assertEqual(self.order, order_status.context["order"])

    def test_cannot_see_order_status_with_an_incorrect_email(self):
        response = self.post(
            reverse("customer:anon-order-form", kwargs=self.order_kwargs),
            params={"email": "someone-else@example.com"},
        )
        self.assertEqual(http_client.OK, response.status_code)
        self.assertContains(response, "Order not found")

    def test_redirects_to_form_when_using_incorrect_hash(self):
        kwargs = {"order_number": self.order.number, "hash": "bad"}
        response = self.app.get(
            reverse("customer:anon-order", kwargs=kwargs), status="*"
        )
        self.assertRedirectsTo(response, "customer:anon-order-form", kwargs=kwargs)
