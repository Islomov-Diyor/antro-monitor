import pytest
from apps.accounts.models import User, UserRole
from apps.geography.models import Region

@pytest.mark.django_db
def test_rbac_pii_access_rule():
    """Child PII is strictly restricted to Super Admin role."""
    admin_user = User(username="admin_test", role=UserRole.SUPER_ADMIN)
    supervisor = User(username="super_test", role=UserRole.SCIENTIFIC_SUPERVISOR)
    researcher = User(username="res_test", role=UserRole.RESEARCHER)
    operator = User(username="op_test", role=UserRole.REGIONAL_OPERATOR)
    statistician = User(username="stat_test", role=UserRole.STATISTICIAN)

    assert admin_user.can_view_pii is True
    assert supervisor.can_view_pii is False
    assert researcher.can_view_pii is False
    assert operator.can_view_pii is False
    assert statistician.can_view_pii is False

@pytest.mark.django_db
def test_regional_operator_isolation():
    """Regional operator is scoped only to their assigned region."""
    region_tashkent = Region.objects.create(code="UZ-TO", name_uz="Toshkent")
    region_samarkand = Region.objects.create(code="UZ-SA", name_uz="Samarqand")

    operator = User(
        username="op_tashkent",
        role=UserRole.REGIONAL_OPERATOR,
        assigned_region=region_tashkent
    )
    supervisor = User(username="super_user", role=UserRole.SCIENTIFIC_SUPERVISOR)

    assert operator.can_access_region(region_tashkent) is True
    assert operator.can_access_region(region_samarkand) is False

    # Supervisor has cross-regional access
    assert supervisor.can_access_region(region_tashkent) is True
    assert supervisor.can_access_region(region_samarkand) is True

