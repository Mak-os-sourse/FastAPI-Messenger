from app.crud.object import ObjectCrud
from app.models.invitation import Invitation

invitation_crud = ObjectCrud[Invitation](Invitation)
