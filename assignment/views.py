from django.http import HttpRequest, HttpResponse
from django.shortcuts import render


def cost_estimate(request: HttpRequest) -> HttpResponse:
    """Landing page for the Assignment Cost Estimate tab."""
    return render(request, "assignment/cost_estimate.html")
