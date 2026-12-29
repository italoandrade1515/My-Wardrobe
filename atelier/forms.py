from io import BytesIO

from django import forms
from PIL import Image, ImageOps
from pillow_heif import register_heif_opener

from .models import Event, Item, Look, Trip

register_heif_opener()
MAX_PIXELS = 50_000_000
Image.MAX_IMAGE_PIXELS = MAX_PIXELS


def optimize(upload):
    if upload.size > 15 * 1024**2:
        raise forms.ValidationError("Limite de 15 MB.")
    try:
        with Image.open(upload, formats=["JPEG", "PNG", "WEBP", "HEIF"]) as img:
            if img.width * img.height > MAX_PIXELS:
                raise ValueError
            img.thumbnail((1600, 1600))
            out = BytesIO()
            clean = ImageOps.exif_transpose(img).convert("RGB")
            clean.info.clear()
            clean.save(out, "JPEG", quality=86)
            return out.getvalue()
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError, EOFError):
        raise forms.ValidationError(
            "Use JPEG, PNG, WebP ou HEIC válido de até 50 MP."
        ) from None


class ItemForm(forms.ModelForm):
    image = forms.FileField(
        label="Fotografia",
        required=False,
        widget=forms.FileInput(attrs={"accept": "image/*,.heic"}),
    )

    class Meta:
        model = Item
        fields = [
            "image",
            "name",
            "category",
            "color",
            "brand",
            "size",
            "price",
            "notes",
        ]
        widgets = {"category": forms.TextInput(attrs={"list": "categories"})}

    def clean_image(self):
        image = self.cleaned_data.get("image")
        if image:
            self.instance.photo = optimize(image)
        if not self.instance.photo and self.instance.state == "closet":
            raise forms.ValidationError("Selecione uma fotografia.")
        return image


class WishForm(ItemForm):
    class Meta(ItemForm.Meta):
        fields = ItemForm.Meta.fields + ["priority", "trip", "link"]


class LookForm(forms.ModelForm):
    class Meta:
        model = Look
        fields = ["name", "items", "favorite", "notes"]
        widgets = {"items": forms.CheckboxSelectMultiple}


def date_input():
    return forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})


class TripForm(forms.ModelForm):
    class Meta:
        model = Trip
        fields = ["name", "start", "end", "budget", "notes"]
        widgets = {"start": date_input(), "end": date_input()}


class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ["day", "occasion", "look"]
        widgets = {"day": date_input()}

    def clean_day(self):
        d = self.cleaned_data["day"]
        t = self.instance.trip
        if (t.start and d < t.start) or (t.end and d > t.end):
            raise forms.ValidationError("Escolha uma data dentro da viagem.")
        return d
