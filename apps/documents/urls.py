from rest_framework.routers import DefaultRouter
from .views import EmployeeDocumentViewSet

router = DefaultRouter()
router.register(r"", EmployeeDocumentViewSet, basename="documents")

urlpatterns = router.urls
