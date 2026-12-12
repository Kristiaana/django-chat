from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Room(models.Model):
    name = models.CharField(max_length=40)
    slug = models.SlugField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('chat:room', args=[self.slug])

    def last_messages(self):
        msgs = self.messages.order_by('-id')[:settings.CHAT_MAX_MESSAGES]
        return list(reversed(msgs))

    def delete_old_messages(self):
        # atstājam tikai pēdējās N ziņas
        keep = self.messages.order_by('-id').values_list('id', flat=True)[:settings.CHAT_MAX_MESSAGES]
        self.messages.exclude(id__in=list(keep)).delete()


class Message(models.Model):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name='messages')
    username = models.CharField(max_length=30)
    content = models.TextField(max_length=1000)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.username}: {self.content[:30]}'

    def to_json(self):
        return {
            'id': self.id,
            'username': self.username,
            'content': self.content,
            'time': timezone.localtime(self.created_at).strftime('%H:%M'),
        }
