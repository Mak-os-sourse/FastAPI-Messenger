from factory.faker import Faker

from app.models import User
from tests.factories.base import BaseFactory


class UserFactory(BaseFactory[User]):
    class Meta:
        model = User

    username = Faker("name")
    name = Faker("name")
    password = Faker("password")
    email = Faker("email")
    description = Faker("text", max_nb_chars=50)
    secret_key = None
    image = None
    type_auth = "email"
