from app.crud.tools.object import ObjectCrud
from app.models import Invitation

invitation_crud = ObjectCrud[Invitation](Invitation)
