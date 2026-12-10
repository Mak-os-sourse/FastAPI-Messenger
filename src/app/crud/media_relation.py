from app.crud.tools.object import ObjectCrud
from app.models import MediaRelation

media_relation_crud = ObjectCrud[MediaRelation](MediaRelation)
