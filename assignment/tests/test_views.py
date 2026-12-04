"""The two pages end to end through Django's test client."""

from unittest import mock

from django.test import SimpleTestCase
from django.urls import reverse

COST = reverse("assignment:cost_estimate")
IMMIGRATION = reverse("assignment:immigration")


class CostPageTests(SimpleTestCase):
    def test_initial_state_has_no_results(self):
        response = self.client.get(COST)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Load mandatory test case")
        self.assertContains(response, "Reset")
        self.assertNotContains(response, "£541,514.42")
        self.assertIsNone(response.context["estimate"])

    def test_load_button_runs_the_mandatory_case(self):
        response = self.client.get(COST, {"action": "load"})
        self.assertEqual(response.status_code, 200)
        for text in ("£280,707.62", "£260,806.80", "£541,514.42", "1.82×", "1.69×", "1.75×",
                     "Home Pay", "Assignment Benefits", "Host Tax and Employer Charges", "Deductions"):
            self.assertContains(response, text)

    def test_load_fills_the_form_with_editable_values(self):
        response = self.client.get(COST, {"action": "load"})
        self.assertContains(response, 'value="150000"')
        self.assertContains(response, 'value="1.10"')

    def test_help_text_is_linked_to_its_input_for_screen_readers(self):
        response = self.client.get(COST)
        self.assertContains(response, 'aria-describedby="id_bonus_chf_helptext"')
        self.assertContains(response, 'id="id_bonus_chf_helptext"')

    def test_every_figure_is_formatted_with_a_currency_symbol(self):
        response = self.client.get(COST, {"action": "load"})
        self.assertContains(response, "−£")  # deductions are shown negative
        self.assertContains(response, "CHF ")

    def test_edited_values_recalculate(self):
        params = {"action": "load"}
        first = self.client.get(COST, params).context["estimate"].employer_cost[2]
        from assignment.services.reference_case import reference_form_data
        data = reference_form_data() | {"action": "calculate", "salary_chf": "160000"}
        second = self.client.get(COST, data).context["estimate"].employer_cost[2]
        self.assertNotEqual(first, second)

    def test_reset_returns_to_the_initial_state(self):
        self.assertContains(self.client.get(COST), 'href="/"')

    def test_invalid_input_shows_messages_and_no_traceback(self):
        from assignment.services.reference_case import reference_form_data
        for bad in ({"salary_chf": "abc"}, {"fx_rate": "0"}, {"bonus_chf": "-5"},
                    {"salary_chf": "1"}, {"children": "3"}, {"start_date": "2020-01-01"}):
            with self.subTest(bad=bad):
                data = reference_form_data() | {"action": "calculate"} | bad
                response = self.client.get(COST, data)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, "need attention")
                self.assertNotContains(response, "Traceback")
                self.assertIsNone(response.context["estimate"])

    def test_empty_calculate_is_handled(self):
        response = self.client.get(COST, {"action": "calculate"})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "need attention")

    def test_domain_errors_are_shown_in_plain_words(self):
        from assignment.services.reference_case import reference_form_data
        data = reference_form_data() | {"action": "calculate"}
        with mock.patch("assignment.views.estimate", side_effect=ValueError("secret internals")):
            with self.assertLogs("assignment.views", level="ERROR"):
                response = self.client.get(COST, data)
        self.assertContains(response, "could not be completed")
        self.assertNotContains(response, "secret internals")

    def test_unexpected_exceptions_never_reach_the_user(self):
        from assignment.services.reference_case import reference_form_data
        data = reference_form_data() | {"action": "calculate"}
        with mock.patch("assignment.views.estimate", side_effect=RuntimeError("boom 12345")):
            with self.assertLogs("assignment.views", level="ERROR"):
                response = self.client.get(COST, data)
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "boom 12345")
        self.assertNotContains(response, "RuntimeError")

    def test_expected_calculation_errors_show_their_own_message(self):
        from assignment.services.gross_up import GrossUpError
        from assignment.services.reference_case import reference_form_data
        data = reference_form_data() | {"action": "calculate"}
        with mock.patch("assignment.views.estimate", side_effect=GrossUpError("did not converge")):
            response = self.client.get(COST, data)
        self.assertContains(response, "did not converge")

    def test_page_carries_the_disclaimer_and_a_skip_link(self):
        response = self.client.get(COST)
        self.assertContains(response, "skip-link")
        self.assertContains(response, "indicative estimate for planning")
        self.assertContains(response, "immigration advice")

    def test_results_list_sources_with_official_links(self):
        response = self.client.get(COST, {"action": "load"})
        self.assertContains(response, "https://www.gov.uk/")
        self.assertContains(response, "https://www.estv.admin.ch/")

    def test_tax_classification_labels_are_visible(self):
        response = self.client.get(COST, {"action": "load"})
        for text in ("Part exempt", "Taxable"):
            self.assertContains(response, text)

    def test_unknown_page_is_404(self):
        self.assertEqual(self.client.get("/nowhere/").status_code, 404)

    def test_no_server_side_state_or_database(self):
        from django.conf import settings
        self.assertEqual(
            {alias: cfg["ENGINE"] for alias, cfg in settings.DATABASES.items()},
            {"default": "django.db.backends.dummy"},
        )
        self.assertNotIn("django.contrib.sessions", settings.INSTALLED_APPS)


class ImmigrationPageTests(SimpleTestCase):
    def test_initial_state(self):
        response = self.client.get(IMMIGRATION)
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.context["assessment"])
        self.assertContains(response, "Load mandatory test case")

    def test_load_runs_the_mandatory_case(self):
        response = self.client.get(IMMIGRATION, {"action": "load"})
        for text in ("£6,054.00", "£3,165.00", "Illustrative", "Looks met"):
            self.assertContains(response, text)

    def test_invalid_input(self):
        from assignment.services.reference_case import reference_form_data
        for bad in ({"nationality": "FR"}, {"salary_chf": "-1"}, {"months_with_employer": "x"}):
            with self.subTest(bad=bad):
                data = reference_form_data() | {"action": "calculate"} | bad
                response = self.client.get(IMMIGRATION, data)
                self.assertEqual(response.status_code, 200)
                self.assertNotContains(response, "Traceback")
                self.assertIsNone(response.context["assessment"])

    def test_unexpected_exceptions_never_reach_the_user(self):
        from assignment.services.reference_case import reference_form_data
        data = reference_form_data() | {"action": "calculate"}
        with mock.patch("assignment.views.assess", side_effect=RuntimeError("kaboom 999")):
            with self.assertLogs("assignment.views", level="ERROR"):
                response = self.client.get(IMMIGRATION, data)
        self.assertNotContains(response, "kaboom 999")

    def test_costs_are_not_labelled_as_part_of_the_cost_table(self):
        response = self.client.get(IMMIGRATION, {"action": "load"})
        self.assertContains(response, "not part of the cost table")

    def test_both_tabs_link_to_each_other(self):
        self.assertContains(self.client.get(COST), IMMIGRATION)
        self.assertContains(self.client.get(IMMIGRATION), COST)
