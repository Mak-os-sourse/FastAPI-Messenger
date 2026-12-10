from app.crud.tools.object import ObjectCrud
from app.models import Reaction

reaction_crud = ObjectCrud[Reaction](Reaction)
