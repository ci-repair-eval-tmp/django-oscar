from http import client as http_client

from django.urls import reverse

from oscar.test.factories import create_order
from oscar.test.testcases import WebTestCase


class TestAnAnonymousUser(WebTestCase):
    def test_gets_a_404_when_requesting_an_unknown_order(self):
        path = reverse(
            "customer:anon-order", kwargs={"order_number": 1000, "hash": "1231231232"}
        )
        response = self.app.get(path, status="*")
        self.assertEqual(http_client.NOT_FOUND, response.status_code)

    def test_can_see_order_status(self):
        order = create_order(guest_email="test@example.com")
        path = reverse(
            "customer:anon-order",
            kwargs={"order_number": order.number, "hash": order.verification_hash()},
        )
        session = self.client.session
        session["anon_order_email"] = order.email
        session.save()
        response = self.client.get(path)
        self.assertEqual(http_client.OK, response.status_code)

    def test_redirects_to_form_when_email_is_not_in_session(self):
        order = create_order(guest_email="test@example.com")
        path = reverse(
            "customer:anon-order",
            kwargs={"order_number": order.number, "hash": order.verification_hash()},
        )
        response = self.client.get(path)
        self.assertRedirects(
            response,
            reverse(
                "customer:anon-order-form",
                kwargs={
                    "order_number": order.number,
                    "hash": order.verification_hash(),
                },
            ),
        )

    def test_gets_404_when_using_incorrect_hash(self):
        order = create_order()
        path = reverse(
            "customer:anon-order", kwargs={"order_number": order.number, "hash": "bad"}
        )
        response = self.app.get(path, status="*")
        self.assertEqual(http_client.NOT_FOUND, response.status_code)
