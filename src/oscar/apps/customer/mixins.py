import logging

from django.conf import settings
from django.contrib.auth import authenticate
from django.contrib.auth import login as auth_login

from oscar.apps.customer.signals import user_registered
from oscar.core.compat import get_user_model
from oscar.core.loading import get_class, get_model

User = get_user_model()
CommunicationEventType = get_model("communication", "CommunicationEventType")
Order = get_model("order", "Order")
CustomerDispatcher = get_class("customer.utils", "CustomerDispatcher")

logger = logging.getLogger("oscar.customer")


class PageTitleMixin(object):
    """
    Passes page_title and active_tab into context, which makes it quite useful
    for the accounts views.

    Dynamic page titles are possible by overriding get_page_title.
    """

    page_title = None
    active_tab = None

    # Use a method that can be overridden and customised
    def get_page_title(self):
        return self.page_title

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.setdefault("page_title", self.get_page_title())
        ctx.setdefault("active_tab", self.active_tab)
        return ctx


class RegisterUserMixin(object):
    def register_user(self, form):
        """
        Create a user instance and send a new registration email (if configured
        to).
        """
        user = form.save()

        # Raise signal robustly (we don't want exceptions to crash the request
        # handling).
        user_registered.send_robust(sender=self, request=self.request, user=user)

        if getattr(settings, "OSCAR_SEND_REGISTRATION_EMAIL", True):
            self.send_registration_email(user)

        # We have to authenticate before login
        try:
            user = authenticate(
                username=user.email, password=form.cleaned_data["password1"]
            )
        except User.MultipleObjectsReturned:
            # Handle race condition where the registration request is made
            # multiple times in quick succession.  This leads to both requests
            # passing the uniqueness check and creating users (as the first one
            # hasn't committed when the second one runs the check).  We retain
            # the first one and deactivate the dupes.
            logger.warning(
                "Multiple users with identical email address and password"
                "were found. Marking all but one as not active."
            )
            # As this section explicitly deals with the form being submitted
            # twice, this is about the only place in Oscar where we don't
            # ignore capitalisation when looking up an email address.
            # We might otherwise accidentally mark unrelated users as inactive
            users = User.objects.filter(email=user.email)
            user = users[0]
            user.backend = "oscar.apps.customer.auth_backends.EmailBackend"
            for u in users[1:]:
                u.is_active = False
                u.save()

        auth_login(self.request, user)

        return user

    def send_registration_email(self, user):
        extra_context = {"user": user, "request": self.request}
        CustomerDispatcher().send_registration_email_for_user(user, extra_context)


class AnonymousOrderMixin:
    @property
    def email(self):
        return self.request.session.get("anon_order_email")

    @property
    def order_number(self):
        return self.kwargs.get("order_number")

    @property
    def hash(self):
        return self.kwargs.get("hash")

    def get_order(self):
        """
        Return the anonymous order identified by the order number and hash.

        ``None`` is returned when no matching order exists or when the
        verification hash is invalid.
        """
        try:
            order = Order.objects.get(user=None, number=self.order_number)
        except (AttributeError, Order.DoesNotExist):
            return None
        if not order.check_verification_hash(self.hash):
            return None
        return order

    def is_email_verified(self, order):
        """
        Return whether the visitor has verified the email address used for the
        order. The email is stored in the session by the order status form.

        Orders without an email address cannot be verified, so the verification
        hash in the URL is the only protection available for them.
        """
        return not order.email or order.email == self.email

    def get_object(self):
        order = self.get_order()
        if order is None or not self.is_email_verified(order):
            return None
        return order
