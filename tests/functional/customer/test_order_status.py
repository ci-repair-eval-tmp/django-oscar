from http import client as http_client

from django.urls import reverse

from oscar.test.factories import create_order
from oscar.test.testcases import WebTestCase


class TestAnAnonymousUser(WebTestCase):
    def get_order_status_url(self, order_number, verification_hash):
        return reverse(
            "customer:anon-order",
            kwargs={"order_number": order_number, "hash": verification_hash},
        )

    def test_is_redirected_to_the_form_when_requesting_an_unknown_order(self):
        path = self.get_order_status_url(1000, "1231231232")
        response = self.client.get(path)

        self.assertRedirectsTo(
            response,
            "customer:anon-order-form",
            kwargs={"order_number": 1000, "hash": "1231231232"},
        )

    def test_can_see_order_status(self):
        order = create_order(guest_email="guest@example.com")
        session = self.client.session
        session["anon_order_email"] = order.email
        session.save()
        path = self.get_order_status_url(order.number, order.verification_hash())

        response = self.client.get(path)

        self.assertEqual(http_client.OK, response.status_code)

    def test_is_redirected_to_the_form_when_no_email_is_stored_in_the_session(self):
        order = create_order(guest_email="guest@example.com")
        path = self.get_order_status_url(order.number, order.verification_hash())

        response = self.client.get(path)

        self.assertRedirectsTo(
            response,
            "customer:anon-order-form",
            kwargs={
                "order_number": order.number,
                "hash": order.verification_hash(),
            },
        )

    def test_is_redirected_to_the_form_when_the_stored_email_does_not_match(self):
        order = create_order(guest_email="guest@example.com")
        session = self.client.session
        session["anon_order_email"] = "someone-else@example.com"
        session.save()
        path = self.get_order_status_url(order.number, order.verification_hash())

        response = self.client.get(path)

        self.assertRedirectsTo(
            response,
            "customer:anon-order-form",
            kwargs={
                "order_number": order.number,
                "hash": order.verification_hash(),
            },
        )

    def test_is_redirected_to_the_form_when_using_incorrect_hash(self):
        order = create_order(guest_email="guest@example.com")
        path = self.get_order_status_url(order.number, "bad")

        response = self.client.get(path)

        self.assertRedirectsTo(
            response,
            "customer:anon-order-form",
            kwargs={"order_number": order.number, "hash": "bad"},
        )
