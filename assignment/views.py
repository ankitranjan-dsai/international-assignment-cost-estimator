"""Views for the two tabs.

Both pages use GET, so a result can be bookmarked or shared and there is no
state kept on the server. The action parameter decides what happens:
no action shows the empty form, `calculate` runs the form, `load` fills it with
the mandatory test case and runs it. Reset is a link back to the bare page.
"""

import logging

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

from .forms import AssignmentForm, ImmigrationForm
from .services import social_security as ss
from .services.cost_estimator import EstimateError, estimate
from .services.currency import CurrencyError
from .services.gross_up import GrossUpError
from .services.immigration import ImmigrationError, assess
from .services.reference_case import reference_form_data
from .services.swiss_tax import SwissTaxError

logger = logging.getLogger(__name__)

EXPECTED_ERRORS = (EstimateError, SwissTaxError, GrossUpError, CurrencyError, ImmigrationError)
GENERIC_ERROR = (
    "The calculation could not be completed. Check the values and try again, "
    "or press Reset to start again."
)


def _bound_form(request: HttpRequest, form_class):
    action = request.GET.get("action")
    if action == "load":
        return form_class(reference_form_data()), "load"
    if action == "calculate":
        return form_class(request.GET), "calculate"
    return form_class(), None


def cost_estimate(request: HttpRequest) -> HttpResponse:
    form, action = _bound_form(request, AssignmentForm)
    context = {"form": form, "active_tab": "cost", "action": action, "estimate": None,
              "error": None, "justification": None}
    if action and form.is_valid():
        try:
            result = estimate(form.to_inputs())
        except EXPECTED_ERRORS as exc:
            context["error"] = str(exc)
        except Exception:  # noqa: BLE001 - never show a raw exception to the user
            logger.exception("Unexpected error while estimating")
            context["error"] = GENERIC_ERROR
        else:
            context["estimate"] = result
            context["justification"] = ss.JUSTIFICATION[result.inputs.scenario]
    elif action:
        context["error"] = "Some values need attention. See the messages beside each field."
    return render(request, "assignment/cost_estimate.html", context)


def immigration(request: HttpRequest) -> HttpResponse:
    form, action = _bound_form(request, ImmigrationForm)
    context = {"form": form, "active_tab": "immigration", "action": action, "assessment": None,
              "error": None}
    if action and form.is_valid():
        try:
            result = assess(form.to_inputs())
        except EXPECTED_ERRORS as exc:
            context["error"] = str(exc)
        except Exception:  # noqa: BLE001
            logger.exception("Unexpected error while assessing")
            context["error"] = GENERIC_ERROR
        else:
            context["assessment"] = result
    elif action:
        context["error"] = "Some values need attention. See the messages beside each field."
    return render(request, "assignment/immigration.html", context)
