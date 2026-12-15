from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("users/", include("users.urls")),
    path("", include("homepage.urls")),
    path("students/", include("students.urls")),
    path("achievements/", include("achievements_web.urls")),
]

handler404 = "homepage.views.page_not_found"

from django.conf import settings  # noqa: E402

if settings.DEBUG:
    import debug_toolbar
    urlpatterns += [path("__debug__/", include(debug_toolbar.urls))]

if settings.DEBUG:
    from django.conf.urls.static import static
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
