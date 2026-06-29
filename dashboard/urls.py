from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard_index, name="dashboard"),
    path("api/metrics/", views.dashboard_metrics_api, name="dashboard-metrics-api"),
    path("api/timeline/", views.dashboard_timeline_api, name="dashboard-timeline-api"),
    path("api/recent/", views.dashboard_recent_api, name="dashboard-recent-api"),
]
