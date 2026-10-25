from app.crud.tools.object import ObjectCrud
from app.models.invitation import Invitation

invitation_crud = ObjectCrud[Invitation](Invitation)
