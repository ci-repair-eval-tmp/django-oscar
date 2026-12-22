from http import client as http_client

from django.urls import reverse

from oscar.test.factories import create_order
from oscar.test.testcases import WebTestCase


class TestAnAnonymousUser(WebTestCase):
    def test_redirects_to_the_form_when_requesting_an_unknown_order(self):
        kwargs = {"order_number": 1000, "hash": "1231231232"}
        path = reverse("customer:anon-order", kwargs=kwargs)
        response = self.app.get(path, status="*")
        self.assertRedirectsTo(response, "customer:anon-order-form", kwargs=kwargs)

    def test_redirects_to_the_form_when_the_email_is_not_verified(self):
        order = create_order(guest_email="test@example.com")
        kwargs = {
            "order_number": order.number,
            "hash": order.verification_hash(),
        }
        path = reverse("customer:anon-order", kwargs=kwargs)
        response = self.app.get(path, status="*")
        self.assertRedirectsTo(response, "customer:anon-order-form", kwargs=kwargs)

    def test_can_see_order_status(self):
        order = create_order(guest_email="test@example.com")
        kwargs = {
            "order_number": order.number,
            "hash": order.verification_hash(),
        }
        form_path = reverse("customer:anon-order-form", kwargs=kwargs)

        page = self.app.get(form_path)
        form = page.forms["anon_order_form"]
        form["email"] = "test@example.com"
        response = form.submit()
        self.assertRedirectsTo(response, "customer:anon-order", kwargs=kwargs)

        detail_response = response.follow()
        self.assertEqual(http_client.OK, detail_response.status_code)

    def test_redirects_when_using_incorrect_hash(self):
        order = create_order()
        kwargs = {"order_number": order.number, "hash": "bad"}
        path = reverse("customer:anon-order", kwargs=kwargs)
        response = self.app.get(path, status="*")
        self.assertRedirectsTo(response, "customer:anon-order-form", kwargs=kwargs)
