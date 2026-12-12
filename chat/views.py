from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.conf import settings
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.text import slugify
from django.views.decorators.http import require_POST

from .consumers import LOBBY
from .models import Room


def go_back(request):
    next_url = request.POST.get('next', '')
    if next_url.startswith('/') and not next_url.startswith('//'):
        return redirect(next_url)
    return redirect('chat:index')


def index(request):
    room = Room.objects.first()
    if not room:
        room = Room.objects.create(name='vispārīgi', slug='visparigi')
    return redirect(room)


def room(request, slug):
    room = get_object_or_404(Room, slug=slug)
    username = request.session.get('username')
    return render(request, 'chat/room.html', {
        'room': room,
        'rooms': Room.objects.all(),
        'username': username,
        'chat_data': {
            'slug': room.slug,
            'username': username,
            'maxMessages': settings.CHAT_MAX_MESSAGES,
            'messages': [m.to_json() for m in room.last_messages()],
        },
    })


@require_POST
def set_name(request):
    name = request.POST.get('username', '').strip()[:30]
    if name:
        request.session['username'] = name
    return go_back(request)


@require_POST
def create_room(request):
    # "# Mācības" -> nosaukums "mācības", slug "macibas"
    name = request.POST.get('name', '').strip().lstrip('#').strip().lower()
    name = '-'.join(name.split())[:40]
    slug = slugify(name)
    if not slug:
        messages.error(request, 'Istabas nosaukumā jābūt vismaz vienam burtam vai ciparam.')
        return go_back(request)

    room, created = Room.objects.get_or_create(slug=slug, defaults={'name': name})
    if created:
        # lai jaunā istaba uzreiz parādās citiem sānjoslā
        async_to_sync(get_channel_layer().group_send)(LOBBY, {
            'type': 'room.created',
            'room': {'name': room.name, 'slug': room.slug, 'url': room.get_absolute_url()},
        })
    return redirect(room)
