from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from .models import Category, Post
from celery import shared_task
from celery import shared_task
from django.core.mail import send_mail
from django.conf import settings
from .models import Post
from datetime import timedelta
from django.utils import timezone


def send_weekly_newsletter():
    one_week_ago = timezone.now() - timedelta(days=7)
    categories = Category.objects.all()

    for category in categories:
        new_posts = category.posts.filter(
            date_posted__gte=one_week_ago,
            post_type='article'
        ).order_by('-date_posted')

        if not new_posts.exists():
            continue

        subscribers = category.subscribers.all()

        for subscriber in subscribers:
            # Персонализированное письмо для каждого подписчика
            html_message = render_to_string('email/weekly_newsletter.html', {
                'username': subscriber.username,
                'category': category,
                'posts': new_posts,
                'week_start': one_week_ago,
                'week_end': timezone.now(),
            })

            plain_message = strip_tags(html_message)

            try:
                send_mail(
                    subject=f'Еженепдельная рассылка: новые статьи в разделе "{category.name_category}"',
                    message=plain_message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[subscriber.email],
                    html_message=html_message,
                    fail_silently=False,
                )
                print(f"Рассылка отправлена {subscriber.email} для категории {category.name_category}")
            except Exception as e:
                print(f"Ошибка отправки {subscriber.email}: {e}")


def delete_old_job_executions():

    #Удаляет старые записи о выполненных задачах (чтобы база не разрасталась)

    from django_apscheduler.models import DjangoJobExecution
    DjangoJobExecution.objects.delete_old_job_executions(max_age=604800)


@shared_task
def send_notification_after_post_creation(post_id):
    """
    Задача: отправить уведомления подписчикам после создания новости
    """
    try:
        post = Post.objects.get(id=post_id)

        # Пока просто выводим в консоль (потом заменим на реальную рассылку)
        print(f" НОВАЯ НОВОСТЬ: {post.title}")
        print(f"   Ссылка: http://127.0.0.1:8000/news/{post.id}")

        # Здесь будет код отправки писем подписчикам
        # (пока закомментируем, чтобы не было ошибок)

        return f"Уведомление о новости {post.title} обработано"

    except Post.DoesNotExist:
        return f"Пост с id {post_id} не найден"


@shared_task
def send_weekly_newsletter():
    """
    Задача: еженедельная рассылка с последними новостями
    """
    # Получаем новости за последние 7 дней
    last_week = timezone.now() - timedelta(days=7)
    recent_posts = Post.objects.filter(date_posted__gte=last_week)

    if not recent_posts:
        return "Нет новых новостей за последнюю неделю"

    print(f" ЕЖЕНЕДЕЛЬНАЯ РАССЫЛКА: {recent_posts.count()} новостей за неделю")

    for post in recent_posts:
        print(f"   - {post.title}")

    return f"Рассылка отправлена, новостей: {recent_posts.count()}"