from django.urls import reverse

from oscar.test.factories import create_order
from oscar.test.testcases import WebTestCase


class TestAnAnonymousUser(WebTestCase):
    def setUp(self):
        super().setUp()
        self.order = create_order(guest_email="test@example.com")
        self.order_kwargs = {
            "order_number": self.order.number,
            "hash": self.order.verification_hash(),
        }
        self.order_url = reverse("customer:anon-order", kwargs=self.order_kwargs)
        self.form_url = reverse("customer:anon-order-form", kwargs=self.order_kwargs)

    def test_redirects_to_form_when_email_is_not_in_session(self):
        response = self.app.get(self.order_url)
        self.assertRedirectsTo(
            response, "customer:anon-order-form", kwargs=self.order_kwargs
        )

    def test_redirects_to_form_for_unknown_order(self):
        kwargs = {"order_number": 1000, "hash": "1231231232"}
        path = reverse("customer:anon-order", kwargs=kwargs)
        response = self.app.get(path)
        self.assertRedirectsTo(response, "customer:anon-order-form", kwargs=kwargs)

    def test_redirects_to_form_when_using_incorrect_hash(self):
        kwargs = {"order_number": self.order.number, "hash": "bad"}
        path = reverse("customer:anon-order", kwargs=kwargs)
        response = self.app.get(path)
        self.assertRedirectsTo(response, "customer:anon-order-form", kwargs=kwargs)

    def test_can_see_order_status_after_entering_email(self):
        response = self.app.get(self.form_url)
        self.assertIsOk(response)
        form = response.forms["anon_order_form"]
        form["email"] = "test@example.com"
        response = form.submit()
        self.assertRedirectsTo(
            response, "customer:anon-order", kwargs=self.order_kwargs
        )
        response = response.follow()
        self.assertIsOk(response)

    def test_cannot_see_order_status_with_incorrect_email(self):
        response = self.app.get(self.form_url)
        form = response.forms["anon_order_form"]
        form["email"] = "wrong@example.com"
        response = form.submit()
        self.assertIsOk(response)
        self.assertContains(response, "Order not found")
