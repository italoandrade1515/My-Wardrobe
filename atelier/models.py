from django.contrib.auth.models import User
from django.db import models as m


class Owned(m.Model):
    owner = m.ForeignKey(User, on_delete=m.CASCADE)
    name = m.CharField("Nome", max_length=100)
    notes = m.TextField("Observações", max_length=3000, blank=True)

    class Meta:
        abstract = True

    def __str__(self):
        return self.name


class Trip(Owned):
    start = m.DateField("Início", null=True, blank=True)
    end = m.DateField("Fim", null=True, blank=True)
    budget = m.DecimalField(
        "Orçamento (R$)", max_digits=10, decimal_places=2, null=True, blank=True
    )
    packed = m.ManyToManyField("Item", related_name="bags", blank=True)

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.start and self.end and self.end < self.start:
            raise ValidationError("Confira a ordem das datas.")


class Item(Owned):
    category = m.CharField("Categoria", max_length=60)
    color = m.CharField("Cor", max_length=50)
    brand = m.CharField("Marca", max_length=60, blank=True)
    size = m.CharField("Tamanho", max_length=30, blank=True)
    price = m.DecimalField(
        "Preço (R$)", max_digits=10, decimal_places=2, null=True, blank=True
    )
    photo = m.BinaryField(null=True)
    state = m.CharField(max_length=12, default="closet")
    priority = m.BooleanField("Prioridade", default=False)
    link = m.URLField("Link", blank=True)
    trip = m.ForeignKey(
        Trip, verbose_name="Viagem", on_delete=m.SET_NULL, null=True, blank=True
    )


class Look(Owned):
    items = m.ManyToManyField(Item, verbose_name="Peças")
    favorite = m.BooleanField("Favorito", default=False)


class Event(m.Model):
    trip = m.ForeignKey(Trip, on_delete=m.CASCADE)
    look = m.ForeignKey(Look, on_delete=m.CASCADE)
    day = m.DateField("Dia")
    occasion = m.CharField("Ocasião", max_length=80)

    class Meta:
        ordering = ["day", "id"]
