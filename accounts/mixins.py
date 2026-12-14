# Author: Aliya Ali (N01691766)
# Team: Scrumventory | CPAN 359 | Sprint 2
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin


class AdminRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """US-03 / NFR-01: the role is checked on the server, not only hidden in the menu.

    Anonymous users go to the login page. Logged-in Staff get a 403 'access denied' page.
    """

    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.is_shop_admin
