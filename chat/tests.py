from channels.routing import URLRouter
from channels.testing import WebsocketCommunicator
from django.test import TestCase, TransactionTestCase, override_settings

from .models import Message, Room
from .routing import websocket_urlpatterns


class ChatTests(TestCase):

    @override_settings(CHAT_MAX_MESSAGES=3)
    def test_old_messages_deleted(self):
        room = Room.objects.get(slug='visparigi')
        for i in range(5):
            Message.objects.create(room=room, username='a', content=str(i))
        room.delete_old_messages()
        self.assertEqual([m.content for m in room.last_messages()], ['2', '3', '4'])

    def test_index_redirects(self):
        self.assertRedirects(self.client.get('/'), '/room/visparigi/')

    def test_asks_name(self):
        self.assertContains(self.client.get('/room/visparigi/'), 'Kā tevi sauc?')
        self.client.post('/name/', {'username': 'Laura', 'next': '/room/visparigi/'})
        self.assertNotContains(self.client.get('/room/visparigi/'), 'Kā tevi sauc?')

    def test_create_room(self):
        response = self.client.post('/rooms/new/', {'name': '# Kafijas Pauze'})
        self.assertRedirects(response, '/room/kafijas-pauze/')
        # tāds pats nosaukums -> to pašu istabu otrreiz neveido
        self.client.post('/rooms/new/', {'name': 'kafijas pauze'})
        self.assertEqual(Room.objects.filter(slug='kafijas-pauze').count(), 1)


def fake_session(app, username):
    async def wrapper(scope, receive, send):
        scope = dict(scope, session={'username': username})
        return await app(scope, receive, send)
    return wrapper


class WebsocketTests(TransactionTestCase):

    async def test_message_sent_to_others(self):
        await Room.objects.acreate(name='test', slug='test')
        app = URLRouter(websocket_urlpatterns)
        anna = WebsocketCommunicator(fake_session(app, 'Anna'), '/ws/room/test/')
        juris = WebsocketCommunicator(fake_session(app, 'Juris'), '/ws/room/test/')
        await anna.connect()
        await juris.connect()

        await anna.send_json_to({'type': 'message', 'text': 'čau'})

        event = await juris.receive_json_from()
        while event['type'] != 'message':
            event = await juris.receive_json_from()
        self.assertEqual(event['message']['content'], 'čau')
        self.assertEqual(event['message']['username'], 'Anna')

        await anna.disconnect()
        await juris.disconnect()

    async def test_no_name_no_connection(self):
        await Room.objects.acreate(name='test', slug='test')
        app = fake_session(URLRouter(websocket_urlpatterns), None)
        connected, _ = await WebsocketCommunicator(app, '/ws/room/test/').connect()
        self.assertFalse(connected)
