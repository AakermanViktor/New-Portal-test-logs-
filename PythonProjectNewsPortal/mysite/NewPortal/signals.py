from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Post
from .tasks import send_notification_after_post_creation


@receiver(post_save, sender=Post)
def notify_subscribers_on_post_creation(sender, instance, created, **kwargs):
    """
    Сигнал: когда создаётся новый пост, запускаем задачу на уведомление
    """
    if created:
        # Запускаем задачу асинхронно
        send_notification_after_post_creation.delay(instance.id)
        print(f" Запущена задача уведомления для: {instance.title}")