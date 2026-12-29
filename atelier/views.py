from django.conf import settings
from django.contrib.auth.views import LoginView
from django.core.cache import cache
from django.core.serializers import serialize
from django.db.models import Model, Q
from django.forms import ModelForm
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404 as find
from django.shortcuts import redirect, render
from django.utils.timezone import localdate
from django.views.decorators.http import require_POST

from .forms import EventForm, ItemForm, LookForm, TripForm, WishForm
from .models import Event, Item, Look, Trip
from .suggestions import suggestions


def private(next_view):
    def middleware(request):
        if request.path != "/entrar/" and not request.user.is_authenticated:
            return redirect("/entrar/")
        response = next_view(request)
        response["Cache-Control"] = "private, no-store"
        response["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' blob:; frame-ancestors 'none'; form-action 'self'"
        )
        return response

    return middleware


class Login(LoginView):
    template_name = "login.html"

    def post(self, request, *args, **kwargs):
        key = "attempts:" + request.META.get("REMOTE_ADDR", "shared")
        cache.add(key, 0, 300)
        if cache.incr(key) > 10:
            return HttpResponse("Aguarde cinco minutos.", status=429)
        response = super().post(request, *args, **kwargs)
        if response.status_code == 302:
            cache.delete(key)
        return response


sections: dict[str, tuple[type[Model], type[ModelForm], str]] = {
    "closet": (Item, ItemForm, "Peça"),
    "wish": (Item, WishForm, "Desejo"),
    "looks": (Look, LookForm, "Look"),
    "trips": (Trip, TripForm, "Viagem"),
}


def inventory(user):
    return Item.objects.filter(owner=user, state="closet").defer("photo")


def home(request, page="home"):
    user = request.user
    items = inventory(user).order_by("-id")
    looks = Look.objects.filter(owner=user).order_by("-id")
    trips = Trip.objects.filter(owner=user).order_by("start")
    wishes = (
        Item.objects.filter(owner=user, state="wish")
        .defer("photo")
        .order_by("-priority", "-id")
    )
    upcoming = Event.objects.filter(trip__owner=user, day__gte=localdate())
    if page == "home":
        trips = trips.filter(Q(end=None) | Q(end__gte=localdate()))
    elif page == "closet":
        q = request.GET.get("q", "")
        items = items.filter(
            Q(name__icontains=q) | Q(brand__icontains=q),
            category__icontains=request.GET.get("category", ""),
            color__icontains=request.GET.get("color", ""),
        )
    elif page not in sections:
        raise Http404
    if page == "looks":
        ideas = suggestions(items, request.GET.get("p"))
    for look in looks:
        look.parts = look.items.filter(state="closet").defer("photo")
    return render(request, "home.html", locals())


def edit(request, page, pk=None, buy=False):
    if page not in sections:
        raise Http404
    model, formtype, title = sections[page]
    obj = find(model, owner=request.user, pk=pk) if pk else model(owner=request.user)
    if model == Item:
        if pk and obj.state != ("wish" if buy else page):
            raise Http404
        obj.state = page
    form = formtype(
        request.POST if request.method == "POST" else None,
        request.FILES or None,
        instance=obj,
    )
    if page == "looks":
        form.fields["items"].queryset = inventory(request.user)
    if page == "wish":
        form.fields["trip"].queryset = Trip.objects.filter(owner=request.user)
    if form.is_valid():
        form.save()
        return redirect("trip", obj.pk) if page == "trips" else redirect("home", page)
    return render(request, "edit.html", locals())


def photo(request, pk):
    item = find(Item, owner=request.user, pk=pk)
    if not item.photo:
        raise Http404
    return HttpResponse(item.photo, content_type="image/jpeg")


@require_POST
def remove(request, pk):
    item = find(Item, owner=request.user, pk=pk)
    page = item.state
    item.photo = None
    item.state = "deleted"
    item.save()
    return redirect("home", page if page in sections else "closet")


def packing(t):
    return inventory(t.owner).filter(look__event__trip=t).distinct()


def trip(request, pk):
    t = find(Trip, owner=request.user, pk=pk)
    form = EventForm(
        request.POST if request.method == "POST" else None, instance=Event(trip=t)
    )
    form.fields["look"].queryset = Look.objects.filter(owner=request.user)
    if form.is_valid():
        form.save()
        return redirect("trip", pk)
    bag = packing(t)
    packed = set(t.packed.values_list("id", flat=True))
    return render(request, "trip.html", locals())


@require_POST
def pack(request, pk, item):
    t = find(Trip, owner=request.user, pk=pk)
    piece = find(packing(t), pk=item)
    if request.POST.get("packed"):
        t.packed.add(piece)
    else:
        t.packed.remove(piece)
    return redirect("trip", pk)


@require_POST
def unschedule(request, pk):
    event = find(Event, pk=pk, trip__owner=request.user)
    event.delete()
    return redirect("trip", event.trip_id)


def export(request):
    records = [
        *Item.objects.filter(owner=request.user)
        .exclude(state="deleted")
        .defer("photo"),
        *Look.objects.filter(owner=request.user),
        *Trip.objects.filter(owner=request.user),
        *Event.objects.filter(trip__owner=request.user),
    ]
    data = serialize(
        "json",
        records,
        fields=[
            "name",
            "category",
            "brand",
            "color",
            "size",
            "state",
            "price",
            "items",
            "favorite",
            "trip",
            "look",
            "day",
            "occasion",
            "start",
            "end",
            "packed",
            "priority",
            "notes",
            "budget",
            "link",
        ],
        indent=2,
    )
    return HttpResponse(
        data,
        content_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="atelier.json"'},
    )


def access(request):
    from django.contrib.auth import login
    from django.contrib.auth.forms import UserCreationForm
    from django.contrib.auth.models import User
    from django.db import transaction

    if settings.HOSTED or User.objects.exists():
        return Login.as_view()(request)
    form = UserCreationForm(request.POST if request.method == "POST" else None)
    if form.is_valid():
        with transaction.atomic():
            if User.objects.exists():
                return redirect("/entrar/")
            account = form.save()
            login(request, account)
        return redirect("/")
    return render(request, "login.html", {"form": form, "first": True})
