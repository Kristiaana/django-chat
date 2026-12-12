from channels.db import database_sync_to_async
from channels.generic.websocket import AsyncJsonWebsocketConsumer

from .models import Message, Room

# visi pieslēgtie lietotāji, šeit sūtam sānjoslas izmaiņas
LOBBY = 'lobby'

# kas ir kurā istabā: {slug: {channel_name: vārds}}
online = {}


class ChatConsumer(AsyncJsonWebsocketConsumer):

    async def connect(self):
        self.slug = self.scope['url_route']['kwargs']['slug']
        self.group = 'chat_' + self.slug
        self.username = self.scope['session'].get('username')

        if not self.username or not await self.room_exists():
            await self.close()
            return

        await self.channel_layer.group_add(self.group, self.channel_name)
        await self.channel_layer.group_add(LOBBY, self.channel_name)
        await self.accept()

        online.setdefault(self.slug, {})[self.channel_name] = self.username
        await self.send_users()

    async def disconnect(self, code):
        users = online.get(getattr(self, 'slug', None), {})
        if self.channel_name not in users:
            return
        del users[self.channel_name]
        await self.channel_layer.group_discard(self.group, self.channel_name)
        await self.channel_layer.group_discard(LOBBY, self.channel_name)
        await self.send_users()

    async def receive_json(self, data):
        if data.get('type') == 'message':
            text = str(data.get('text', '')).strip()[:1000]
            if not text:
                return
            msg = await self.save_message(text)
            await self.channel_layer.group_send(self.group, {
                'type': 'chat.message',
                'message': msg,
                'client_id': data.get('client_id'),
            })
            await self.channel_layer.group_send(LOBBY, {
                'type': 'room.activity',
                'slug': self.slug,
            })

        elif data.get('type') == 'typing':
            await self.channel_layer.group_send(self.group, {
                'type': 'chat.typing',
                'username': self.username,
                'typing': bool(data.get('typing')),
            })

    # handleri group_send notikumiem ("chat.message" -> chat_message)

    async def chat_message(self, event):
        await self.send_json({
            'type': 'message',
            'message': event['message'],
            'client_id': event['client_id'],
        })

    async def chat_typing(self, event):
        if event['username'] != self.username:
            await self.send_json({
                'type': 'typing',
                'username': event['username'],
                'typing': event['typing'],
            })

    async def chat_users(self, event):
        await self.send_json({'type': 'users', 'users': event['users']})

    async def room_activity(self, event):
        await self.send_json({'type': 'room_activity', 'slug': event['slug']})

    async def room_created(self, event):
        await self.send_json({'type': 'room_created', 'room': event['room']})

    async def send_users(self):
        users = sorted(set(online[self.slug].values()))
        await self.channel_layer.group_send(self.group, {'type': 'chat.users', 'users': users})

    @database_sync_to_async
    def room_exists(self):
        return Room.objects.filter(slug=self.slug).exists()

    @database_sync_to_async
    def save_message(self, text):
        room = Room.objects.get(slug=self.slug)
        msg = Message.objects.create(room=room, username=self.username, content=text)
        room.delete_old_messages()
        return msg.to_json()
