from src.models import User, Contact, Deal, Activity, Task, Product
from src.models import UserRole, DealStage, ActivityType

def test_model_enums():
    assert DealStage.lead.value == "lead"
    assert DealStage.closed_win.value == "closed_win"
    assert UserRole.admin.value == "admin"
    assert ActivityType.email.value == "email"

def test_model_imports():
    # Just verify all models are importable and have correct tablenames
    assert User.__tablename__ == "users"
    assert Contact.__tablename__ == "contacts"
    assert Deal.__tablename__ == "deals"
    assert Activity.__tablename__ == "activities"
    assert Task.__tablename__ == "tasks"
    assert Product.__tablename__ == "products"
