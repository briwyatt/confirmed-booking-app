from django.urls import path

from . import views

app_name = "bookings"

urlpatterns = [
    path("", views.calendar_view, name="calendar"),
    path("book/", views.book, name="book"),
    path("success/", views.success, name="success"),
    path("<str:day>/", views.day_view, name="day"),
]
