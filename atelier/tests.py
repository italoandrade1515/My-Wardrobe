from io import BytesIO

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from PIL import Image

from .forms import optimize
from .models import Item, Look, Trip
from .views import packing


def photo():
    buf = BytesIO()
    Image.new("RGB", (100, 50)).save(buf, "JPEG", exif=b"Exif\0\0")
    return SimpleUploadedFile("test.jpg", buf.getvalue())


class Workflow(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("owner")
        self.client.force_login(self.user)
        self.fields = dict(name="Polo", color="Azul", category="Polos")

    def test_validation(self):
        for data in [b"invalid", b"0" * (15 * 1024**2 + 1)]:
            with self.assertRaises(ValidationError):
                optimize(SimpleUploadedFile("test.jpg", data))
        self.assertNotIn(b"Exif", optimize(photo()))

    def test_privacy(self):
        other = User.objects.create_user("other")
        item = Item.objects.create(owner=other, **self.fields)
        path = f"/photo/{item.pk}/"
        self.assertEqual(self.client.get(path).status_code, 404)
        self.client.post("/looks/new/", {"name": "X", "items": [item.id]})
        self.assertFalse(Look.objects.exists())
        self.client.logout()
        for url in [path, "/", "/export/", "/closet/new/"]:
            self.assertRedirects(self.client.get(url), "/entrar/")

    def test_purchase(self):
        self.client.post("/wish/new/", self.fields)
        item = Item.objects.get()
        self.assertEqual(item.state, "wish")
        self.client.post(f"/buy/{item.pk}/", dict(self.fields, image=photo()))
        item.refresh_from_db()
        self.assertEqual(item.state, "closet")
        self.client.post(f"/remove/{item.pk}/")
        item.refresh_from_db()
        self.assertIsNone(item.photo)
        self.assertNotContains(self.client.get("/closet/"), "Polo</h3>")

    def test_trip(self):
        self.client.post("/closet/new/", dict(self.fields, image=photo()))
        item = Item.objects.get()
        self.client.post(f"/closet/{item.pk}/", dict(self.fields, name="Básica"))
        self.assertContains(
            self.client.get("/closet/?category=polos&color=azul"), "Básica"
        )
        self.assertNotContains(self.client.get("/closet/?color=verde"), "Básica")
        self.client.post("/looks/new/", dict(items=[item.id], name="Dia"))
        look = Look.objects.get()
        self.client.post("/trips/new/", dict(name="Serra", start="2027-01-01"))
        trip = Trip.objects.get()
        for day in ["2026-01-01", "2027-01-02", "2027-01-03"]:
            self.client.post(
                f"/trip/{trip.pk}/", dict(look=look.pk, day=day, occasion="Jantar")
            )
        self.assertEqual(trip.event_set.count(), 2)
        self.assertEqual(list(packing(trip)), [item])
        self.client.post(f"/pack/{trip.pk}/{item.pk}/", dict(packed="on"))
        self.assertTrue(trip.packed.filter(pk=item.pk).exists())
        data = self.client.get("/export/").json()
        self.assertEqual(len(data), 5)
        self.assertNotIn("photo", data[0]["fields"])

    def test_ai_boundary(self):
        from .ai import Recommendation

        suggestion = Recommendation("stylist", "v1", "test", (1, 2), "Cores", 0.9)
        suggestion.validate({1, 2})
        with self.assertRaises(ValueError):
            suggestion.validate({1})

    def test_heic(self):
        buf = BytesIO()
        Image.new("RGB", (128, 128)).save(buf, "HEIF")
        data = optimize(SimpleUploadedFile("sample.heic", buf.getvalue()))
        self.assertEqual(Image.open(BytesIO(data)).format, "JPEG")

    def test_suggestions(self):
        other = User.objects.create_user("another")
        for category in ["Camisa Polo", "Calça social", "Tênis"]:
            Item.objects.create(
                owner=self.user, category=category, name=category, color="Preto"
            )
        Item.objects.create(owner=other, **self.fields)
        Item.objects.create(owner=self.user, state="wish", **self.fields)
        Item.objects.create(owner=self.user, state="deleted", **self.fields)
        self.assertEqual(
            self.client.get("/looks/").context["ideas"]["pagination"].paginator.count, 1
        )
        for _ in range(6):
            Item.objects.create(owner=self.user, **self.fields)
        page = self.client.get("/looks/?p=2").context["ideas"]
        self.assertEqual(page["pagination"].paginator.count, 7)
        self.assertEqual(len(page["options"]), 1)
        self.assertTrue(
            all(
                i.owner == self.user and i.state == "closet" for i in page["options"][0]
            )
        )


class HostedAccess(TestCase):
    def test_no_public_signup(self):
        with self.settings(HOSTED=True):
            self.assertContains(self.client.get("/entrar/"), "Entrar no Atelier")
            self.client.post(
                "/entrar/",
                {
                    "username": "visitor",
                    "password1": "RandomAccess_999",
                    "password2": "RandomAccess_999",
                },
            )
            self.assertFalse(User.objects.exists())
